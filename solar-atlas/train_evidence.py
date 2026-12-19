"""Train a fresh Surya adapter and compare its output with the same NF4 base."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

from evaluate_model import QUESTIONS, SCENARIO
from server import evidence_messages, reply, supported


def benchmark_prompts():
    with patch.dict(os.environ, SOLAR_LLM_URL=''):
        for question in QUESTIONS:
            evidence = reply(question, SCENARIO, '')['sources']
            if not evidence:
                raise ValueError(f'No evidence for {question}')
            yield evidence_messages(question, [item['passage'] for item in evidence])


def encode_chat(tokenizer, messages):
    prompt = tokenizer.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True)
    full = tokenizer.apply_chat_template(messages, tokenize=False)
    if not full.startswith(prompt):
        raise ValueError('Chat template changed the prompt before the answer')
    prefix = tokenizer.encode(prompt, add_special_tokens=False)
    target = tokenizer.encode(full[len(prompt):], add_special_tokens=False)
    if tokenizer.decode(target, skip_special_tokens=True).strip() != messages[-1]['content'].strip():
        raise ValueError('Assistant target did not round-trip')
    if len(prefix) + len(target) > 768 or tokenizer.eos_token_id not in target:
        raise ValueError('Assistant target exceeds the context or has no end token')
    return dict(input_ids=prefix + target, completion_mask=[0] * len(prefix) + [1] * len(target))


def compare(model, tokenizer, prompts, path, batch_size=4):
    import torch

    accepted = 0
    model.eval()
    with path.open('w', encoding='utf-8') as output, torch.inference_mode():
        for start in range(0, len(prompts), batch_size):
            batch = prompts[start:start + batch_size]
            texts = [tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
            ) for messages in batch]
            inputs = tokenizer(texts, padding=True, add_special_tokens=False, return_tensors='pt').to(model.device)
            tokens = model.generate(**inputs, max_new_tokens=230, do_sample=False,
                                    pad_token_id=tokenizer.pad_token_id, use_cache=True)
            for messages, result in zip(batch, tokens[:, inputs.input_ids.shape[1]:], strict=True):
                answer = tokenizer.decode(result, skip_special_tokens=True).strip()
                request = json.loads(messages[1]['content'])
                sources = [('', '', passage) for passage in request['evidence']]
                complete = tokenizer.eos_token_id in result.tolist()
                passed = (complete and '<think>' not in answer.lower() and '</think>' not in answer.lower()
                          and supported(answer, sources))
                accepted += int(passed)
                row = dict(**request, candidate=answer, passed=passed)
                output.write(json.dumps(row, ensure_ascii=False) + '\n')
            output.flush()
    return dict(passed=accepted, total=len(prompts), rate=accepted / len(prompts))


def main():
    import torch
    from datasets import Dataset
    from peft import LoraConfig, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed
    from trl import SFTConfig, SFTTrainer

    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, default=Path('train_data'))
    parser.add_argument('--output', type=Path, default=Path('surya-evidence-v2'))
    parser.add_argument('--base', default='Qwen/Qwen3-4B-Instruct-2507')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError('Select a CUDA GPU runtime for QLoRA.')
    set_seed(42)
    args.output.mkdir(exist_ok=True, parents=True)
    tokenizer = AutoTokenizer.from_pretrained(args.base)
    tokenizer.padding_side = 'right'
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    def read(split):
        with (args.data / f'{split}.jsonl').open(encoding='utf-8') as rows:
            return [json.loads(line)['messages'] for line in rows]

    def training_rows(split):
        # Only the final assistant turn is a completion. TRL masks the entire prompt.
        return Dataset.from_list([encode_chat(tokenizer, m) for m in (read(split) + (read('supplement') if split == 'train' else []))])

    train, val = training_rows('train'), training_rows('val')
    bf16 = torch.cuda.is_bf16_supported()
    dtype = torch.bfloat16 if bf16 else torch.float16
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                               bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype)
    model = AutoModelForCausalLM.from_pretrained(
        args.base, device_map={'': 0}, torch_dtype=dtype, quantization_config=quant)
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, gradient_checkpointing_kwargs={'use_reentrant': False})
    adapter = LoraConfig(task_type='CAUSAL_LM', r=16, lora_alpha=32, lora_dropout=.05,
                         target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj'])
    config = SFTConfig(
        output_dir=str(args.output / 'checkpoints'), max_length=768,
        dataset_kwargs={'skip_prepare_dataset': True}, completion_only_loss=True,
        num_train_epochs=1, learning_rate=1e-4,
        per_device_train_batch_size=1, per_device_eval_batch_size=1, gradient_accumulation_steps=8,
        gradient_checkpointing=True, gradient_checkpointing_kwargs={'use_reentrant': False},
        bf16=bf16, fp16=not bf16, optim='adamw_8bit', logging_steps=10,
        eval_strategy='epoch', save_strategy='epoch', save_total_limit=2,
        load_best_model_at_end=True, metric_for_best_model='eval_loss', greater_is_better=False,
        prediction_loss_only=True, report_to='none', seed=42)
    trainer = SFTTrainer(model=model, processing_class=tokenizer, train_dataset=train,
                         eval_dataset=val, peft_config=adapter, args=config)
    for dataset in (trainer.train_dataset, trainer.eval_dataset):
        for row in dataset:
            mask = row['completion_mask']
            if len(mask) > config.max_length or not any(mask) or mask[0] or not mask[-1]:
                raise ValueError('Incomplete assistant target or invalid loss mask')
    from transformers import TrainerCallback

    class RecoveryCheckpoint(TrainerCallback):
        def on_step_end(self, args, state, control, **kwargs):
            if state.global_step % 10 == 0 and state.global_step < state.max_steps:
                control.should_save = True
            return control

    trainer.add_callback(RecoveryCheckpoint())
    trainer.train(resume_from_checkpoint=args.resume)
    if trainer.state.best_model_checkpoint is None:
        raise RuntimeError('No validation checkpoint selected')
    destination = args.output / 'best-adapter'
    trainer.save_model(str(destination))
    tokenizer.save_pretrained(destination)
    with (args.output / 'training-history.jsonl').open('w', encoding='utf-8') as history:
        for entry in trainer.state.log_history:
            history.write(json.dumps(entry) + '\n')
    model = trainer.model
    model.gradient_checkpointing_disable()
    model.config.use_cache = True
    tokenizer.padding_side = 'left'
    results = dict(best_checkpoint=trainer.state.best_model_checkpoint,
                   validation_loss=trainer.state.best_metric)
    tests = {'test': [m[:-1] for m in read('test')], 'benchmark': list(benchmark_prompts())}
    for label, prompts in tests.items():
        with model.disable_adapter():
            base = compare(model, tokenizer, prompts, args.output / f'{label}-base.jsonl')
        tuned = compare(model, tokenizer, prompts, args.output / f'{label}-tuned.jsonl')
        results[label] = dict(base=base, tuned=tuned)
        print(label, results[label], flush=True)
        (args.output / 'scores.json').write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
