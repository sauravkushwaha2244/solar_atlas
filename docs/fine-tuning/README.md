# Surya Evidence | From Colab fine-tuning to Surya Atlas

[Open Colab](https://colab.research.google.com/github/sauravkushwaha2244/solar_atlas/blob/main/Surya-Evidence-QLoRA.ipynb) · [Published weights](https://huggingface.co/maddyy2222/surya-evidence-r16) · [Dataset](https://huggingface.co/datasets/maddyy2222/surya-evidence) · [Results](../../solar-atlas/evaluation/) · [Live app](https://surya-atlas.onrender.com/app)

**The published model trained 11,796,480 adapter parameters on 3,124 examples over two epochs.** The underlying Qwen3 model kept its 4,022,468,096 parameters frozen. The adapter learned to turn retrieved evidence into short answers with numbered citations and to decline questions when a value is missing.

Surya Atlas calculates solar generation, P50/P90, NPV, IRR, LCOE and debt metrics in Python. The model receives selected results and study passages. It writes the explanation. The public Render deployment returns cited extracts with generation disabled. To use the fine-tuned model, follow [local integration](#6-local-integration).

## 1. Which version am I running?

| Version | Training data | Configuration | Outcome |
| --- | --- | --- | --- |
| Earlier merged Surya 4B | 200 sampled weather examples, 40 validation examples | Rank 8, alpha 16, one epoch | Both the merged model and its untuned baseline passed 29/30 app checks |
| **Published Surya Evidence, checkpoint 781** | 3,124 training, 398 validation, 393 test | Rank 16, alpha 32, two epochs | Separate PEFT and GGUF adapters. This is the release measured below |
| Current Colab and local trainer, v2 | 3,344 training, same validation and test | Fresh rank 16, alpha 32, one epoch, 418 planned updates | Experimental. No completed validation or final test scores yet |

The [current notebook](../../Surya-Evidence-QLoRA.ipynb) trains v2. Running it will not recreate checkpoint 781. Download the published weights to reproduce the release evaluation. The original run's elapsed GPU time and hardware are unverified. The RTX 2050 timings below describe inference.

The first local v2 attempt stopped after step 407/418 before saving. The retry saved step 10 and logged step 11 before stopping. Only saved state can be resumed. These attempts cannot be added together and counted as a finished epoch. The [experiment log](../../experiments.md) separates the runs.

## 2. What changed inside the model?

The base is [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507). Its 36 transformer blocks use a hidden width of 2,560, 32 query heads and 8 key/value heads, each 128 dimensions wide. The input embedding and output vocabulary weights are tied.

QLoRA loads the frozen base in 4-bit NF4 for training. For each selected linear layer with weight W, LoRA learns a small pair of matrices A and B. At inference, the effective update is **W + (32 / 16) × BA**. Each pair requires rank × (input width + output width) trainable values.

| Projection | Input → output | Per block at rank 16 | Across 36 blocks |
| --- | --- | ---: | ---: |
| Query, q_proj | 2,560 → 4,096 | 106,496 | 3,833,856 |
| Key, k_proj | 2,560 → 1,024 | 57,344 | 2,064,384 |
| Value, v_proj | 2,560 → 1,024 | 57,344 | 2,064,384 |
| Output, o_proj | 4,096 → 2,560 | 106,496 | 3,833,856 |
| **Total** | **4 projections** | **327,680** | **11,796,480** |

That is **0.2924%** of 4,034,264,576 combined parameters. The feed-forward layers, embeddings, normalization weights and original attention weights stay frozen. The published adapter contains 36 × 4 × 2 = **288 tensors**. Its FP32 PEFT file is 47,224,624 bytes. The F16 GGUF adapter is 23,613,312 bytes. Neither file contains the base model.

To verify the count in a Colab cell after installing the dependencies, run the following. This downloads only the adapter weights.

```python
from math import prod
from huggingface_hub import hf_hub_download
from safetensors import safe_open

path = hf_hub_download("maddyy2222/surya-evidence-r16", "adapter_model.safetensors")
with safe_open(path, framework="pt", device="cpu") as weights:
    names = list(weights.keys())
    count = sum(prod(weights.get_slice(k).get_shape()) for k in names)
assert (len(names), count) == (288, 11_796_480)
print(count, 100 * count / (4_022_468_096 + count))
```

## 3. How the training examples were built

[make_training_data.py](../../solar-atlas/make_training_data.py) samples sites and financial assumptions, runs the assessment engine and retrieves evidence. It uses question templates, documentation and out-of-scope requests. The default generator uses seed 7, 300 scenarios and 14 sampled site questions per scenario, plus two documentation questions and one refusal candidate. It assigns whole scenarios to splits, filters misses and removes duplicate prompts. The saved [JSONL files](../../solar-atlas/train_data/) are the source for the counts below.

| Split | Answers | Refusals | Rows | Full chat tokens | Supervised tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original training | 2,920 | 204 | 3,124 | 724,819 | 81,332 |
| Validation | 370 | 28 | 398 | 92,734 | 10,214 |
| Original test | 370 | 23 | 393 | 90,041 | 9,935 |
| Added training supplement | 140 | 80 | 220 | 25,640 | 4,740 |
| **V2 training only** | **3,060** | **284** | **3,344** | **750,459** | **86,072** |

The original **3,915** rows include validation and test. Two complete passes over the original training split correspond to 6,248 example presentations, about 1.45 million chat tokens and 162,664 target tokens. These are reconstructed dataset counts using the local Qwen chat template and the current trainer's prompt/completion boundary, excluding batch padding. They are not measured historical GPU throughput. The longest original training sequence was 327 tokens.

Each JSONL record stores a system instruction, a user message containing a JSON string and the target assistant response. Here is a decoded example from the supplement.

> **Question** — Cluster A — Which circuit exported more? Give both readings.
>
> **[1]** Blue exported 209 MWh.
>
> **[2]** Gold exported 227 MWh.
>
> **Target** — Gold exported more. Blue exported 209 MWh and Gold exported 227 MWh. [1] [2]

A refusal example asks for maximum gust speed when the record says no wind instrument was fitted. Its target is “This value is not available in the supplied evidence. [1]”

**Why add 220 rows?** Seven of the 11 reviewed failures omitted a fact or supporting citation. Four answered indirectly when evidence was missing. [augment.py](../../solar-atlas/augment.py) creates 140 multi-passage answers and 80 explicit refusals across 11 patterns. Only training receives these rows. The public 50 cases now serve as regression checks because their failures shaped the supplement.

## 4. Train in Google Colab

Use a fresh GPU runtime with at least 15 GB of VRAM as recommended in the notebook. Run the six cells in order. The notebook embeds the data, so no Drive mount or private review files are needed.

| Cell | Action | What to check |
| --- | --- | --- |
| 1 | Read the run description | Confirm you want v2 and one epoch |
| 2 | Install the pinned training packages | Transformers 4.55.4, TRL 0.21.0, PEFT 0.17.1, Datasets 3.6.0, Accelerate 1.10.1, bitsandbytes 0.51.0 |
| 3 | Verify and unpack the embedded archive | Check GPU availability, the splits, supplement and 30 benchmark prompts |
| 4 | Write train.py | Inspect the embedded trainer, guards and prompt formatting |
| 5 | Run train.py | Watch training loss, validation, adapter saving and both evaluations |
| 6 | Print scores and download surya-evidence-results.zip | Save the archive before disconnecting |

### Training settings in the current notebook

| Setting | Value |
| --- | --- |
| Method | Supervised fine-tuning with completion-only cross-entropy |
| Quantization | 4-bit NF4, double quantization, BF16 compute where supported, otherwise FP16 |
| Adapter | Rank 16, alpha 32, dropout 0.05, four attention projections |
| Optimization | 8-bit AdamW, initial learning rate 0.0001, seed 42 |
| Batch | 1 example per GPU on Colab, 8 accumulation steps, effective batch 8 |
| Length | 768 tokens maximum, gradient checkpointing enabled, KV cache disabled during training |
| Updates | 3,344 / 8 = 418 in one epoch, metrics logged every 10 steps |
| Recovery | Save every 10 updates, retain up to two checkpoints, validate and save at epoch end |
| Evaluation | Batch 1 for validation loss, generation batches of 4, greedy decoding, up to 230 new tokens |

The trainer applies the base chat template, checks the prompt prefix and verifies that the assistant response round-trips through the tokenizer. It rejects missing end tokens and overlong inputs. A completion mask sets the system and question positions to zero and the assistant target to one. Only the target positions contribute to the supervised loss.

The notebook evaluates with the adapter disabled and enabled on the same NF4 base. The export contains `best-adapter/`, `training-history.jsonl`, `scores.json` and base/tuned generation files for the test and benchmark. The download excludes optimizer checkpoints. Save the whole `surya-evidence-v2/checkpoints/` directory separately to persistent storage if you need to resume after a runtime reset.

For an interrupted Colab run, restore that directory, rerun the setup and script-writing cells, then replace the normal training cell with `%run train.py --resume`. Keep the base, dataset, package versions and output path unchanged. For local training, use [train_evidence.py](../../solar-atlas/train_evidence.py) from the solar-atlas directory with the same packages and CUDA-enabled PyTorch.

```sh
python train_evidence.py --output surya-evidence-v2
# Only after an interruption with a saved checkpoint
python train_evidence.py --output surya-evidence-v2 --resume
```

For the existing Windows recovery checkpoint on this machine, use the original environment and paths from `surya-release/solar-atlas`. Run only if the previous process has stopped. The generic output directory above is different.

```powershell
& "$HOME/.unsloth/studio/unsloth_studio/Scripts/python.exe" train_evidence.py --base "$env:LOCALAPPDATA/surya-atlas-model/base" --output "../../surya-evidence-v2" --resume
```

The [Kaggle variant](../../Surya-Atlas-Kaggle-T4x2.ipynb) supports two T4s with distributed training and four accumulation steps per worker. It validates every 50 updates and at the end. [build_kaggle.py](../../build_kaggle.py) regenerates that notebook from Colab.

## 5. What the published adapter achieved

![Training and validation loss for checkpoint 781](../../solar-atlas/evaluation/loss.svg)

| Logged step | Training loss | Validation loss |
| ---: | ---: | ---: |
| 10 | 0.8695 | — |
| 390 | 0.0031 | 0.00589582 |
| 780 | 0.0027 | — |
| 781 | — | 0.00589336 |

The [saved loss history](../../solar-atlas/evaluation/loss.csv) shows a validation decrease of about 0.00000246, or 0.042%, between checks. That small change motivated a one-epoch experiment. V2 also changes the data, so a score difference cannot isolate the effect of training length.

| Checkpoint 781 test | Result | Interpretation |
| --- | --- | --- |
| [App benchmark](../../solar-atlas/evaluation/public.jsonl) | 30/30 accepted, zero errors and fallbacks | Includes retrieval. Median 0.75 seconds on an RTX 2050 with 4 GB VRAM |
| [Original test](../../solar-atlas/evaluation/test.jsonl) | 393/393 guard passes, 377/393 exact (95.9%) | 370/370 answer targets and 7/23 refusal targets matched exactly |
| [Separate 50 cases](../../solar-atlas/evaluation/novel-results.jsonl) | 50/50 guard passes, 0/50 exact | A paraphrase can fail exact match. A valid number can still answer the wrong question |
| [Assistant review](../../solar-atlas/evaluation/README.md) | 39/50 accepted (78%) | 33/40 answerable, 6/10 explicit refusals. The 95% Wilson interval is approximately 65–87% |

**Limits on these claims.** The original data contains only 135 unique question strings. Training wording repeats in 396/398 validation and 385/393 test rows. Related documentation facts also repeat. The 50 additional cases were written and judged by an AI assistant. These results measure template reproduction and specific failure modes. They do not prove an improvement over the base model.

The private 100-question set contains 40 single-fact questions, 25 comparisons, 25 unanswerable questions and 10 tricky phrasings. It stays outside Git, Hugging Face and training. Two human reviews are pending. [The scorer](../../solar-atlas/evaluation/review_private.py) reports acceptance, Wilson intervals and Cohen’s kappa once both sheets are complete.

## 6. Local integration

### A. Use the published release

Install Python 3.10+ and a llama.cpp build with Qwen3 and LoRA support. The [repository](https://github.com/sauravkushwaha2244/solar_atlas) includes the adapter. The full model ZIP also includes the base. For a Git clone, place an unmodified Qwen3-4B-Instruct-2507 Q4_K_M GGUF at the path below. Check both hashes against the [evaluation manifest](../../solar-atlas/evaluation/README.md).

```text
solar-atlas/
  models/
    qwen3-4b-Q4_K_M.gguf       frozen base
    surya-evidence-r16.gguf    published F16 LoRA
  start_evidence.py
  server.py
```

From the repository root, run these commands on Windows, Linux or macOS. Use python3 if that is your interpreter name.

```sh
cd solar-atlas
python -m pip install -r requirements.txt
python start_evidence.py
```

Open [the local workspace](http://127.0.0.1:3000/app). Select a city and ask “What is the P90 annual generation in MWh?” Compare the cited number with the P90 result. The [launcher](../../solar-atlas/start_evidence.py) accepts `--server`, `--base` and `--gpu-layers`. Try `--gpu-layers 0` for CPU inference. Windows can use the Ollama-bundled executable. The cross-platform path uses llama-server on PATH.

### B. Convert a new Colab adapter for testing

Skip this section for the published pair. Unzip the Colab results, obtain the original Hugging Face base weights and tokenizer, and install the conversion dependencies from your llama.cpp checkout. Replace the example paths with local directories. Run from solar-atlas.

```sh
python /path/to/llama.cpp/convert_lora_to_gguf.py \
  --base /path/to/Qwen3-4B-Instruct-2507 \
  --outtype f16 --outfile models/surya-evidence-v2.gguf \
  /path/to/results/best-adapter
```

This converts the PEFT adapter only. The converter needs the original base directory for configuration. Inference uses a separate Q4_K_M base. Keep the published adapter intact while testing the candidate. Never stack the adapter on the earlier merged Surya model.

### C. Start the two processes manually

This alternative lets you choose which adapter to evaluate. Run from solar-atlas in two terminals. For a completed v2 export, change only the filename after `--lora` and record the new hash.

```sh
llama-server -m models/qwen3-4b-Q4_K_M.gguf \
  --lora models/surya-evidence-r16.gguf \
  --host 127.0.0.1 --port 8091 -c 4096 -np 1 --alias surya-evidence
```

In the second terminal on Linux or macOS run

```sh
export SOLAR_MODEL=surya-evidence
export SOLAR_LLM_URL=http://127.0.0.1:8091/v1/chat/completions
python3 server.py
```

In PowerShell use

```powershell
$env:SOLAR_MODEL = 'surya-evidence'
$env:SOLAR_LLM_URL = 'http://127.0.0.1:8091/v1/chat/completions'
python server.py
```

The web service listens on port 3000. The model listens on loopback port 8091 with a 4,096-token context and one inference slot. Check [web health](http://127.0.0.1:3000/health) and [model health](http://127.0.0.1:8091/health) separately. A healthy web server can still be serving extracts.

## 7. What happens when a user asks a question?

```mermaid
flowchart TD
  A[Site and assumptions] --> B[Python yield and finance models]
  B --> C[Site facts]
  C --> D[TF-IDF retrieval]
  E[Question and study excerpts] --> D
  D --> F[Ranked passages]
  F --> G[Qwen3 with LoRA]
  G --> H{Output checks pass?}
  H -->|Yes| I[Generated answer with citations]
  H -->|No| J[Cited extracts]
  F -->|Generation disabled| J
```

1. [server.py](../../solar-atlas/server.py) calls [engine.py](../../solar-atlas/engine.py) to calculate the scenario. It combines facts, relevant historical weather, documentation and optional user passages.
2. The retriever expands common terms and ranks titles and text with TF-IDF unigrams and bigrams. Normally it keeps up to three passages with scores above 0.055. Some annual lookups return directly. No matching evidence produces an explicit message.
3. The model receives a system instruction and a JSON question with ordered evidence. Generation uses temperature 0, a 230-token limit, thinking disabled in the request and a 90-second timeout. Only configure a trusted endpoint because the request can contain study text.
4. The app checks for visible reasoning, truncation, citation indices and unsupported numbers. An error or rejected answer leaves the cited extracts in place. These checks cannot establish that each claim follows from its citation.

## 8. Reproduce the evaluation

From solar-atlas, inspect the archived results without loading a model.

```sh
python evaluation/summarize.py
```

For a fresh run, leave the model server running. Use a new directory for each adapter. The evaluation scripts default to the local port 8091. Set SOLAR_MODEL to surya-evidence in the evaluation terminal as shown above. Use a UTF-8 shell for the JSONL output.

```sh
mkdir rerun
python evaluate_model.py > rerun/public.jsonl
python evaluate_heldout.py train_data/test.jsonl > rerun/test.jsonl
python evaluate_heldout.py evaluation/novel.jsonl > rerun/novel-results.jsonl
python evaluation/summarize.py rerun
```

[evaluate_model.py](../../solar-atlas/evaluate_model.py) exercises the application path. [evaluate_heldout.py](../../solar-atlas/evaluate_heldout.py) bypasses retrieval and fallback to test the raw output on fixed evidence. The summary recomputes guard and exact-match counts. The published 39/50 judgment applies only to the saved responses. New outputs require a new review.

Before changing the default adapter, compare both candidates on identical inputs and runtime settings. Inspect missing citations, incomplete comparisons and unavailable values, then record the result in [experiments.md](../../experiments.md). Keep the original release available for rollback.

## Files and licenses

[Original project code](../../LICENSE) and the [Qwen base](../../solar-atlas/LICENSE-Qwen3) have Apache 2.0 licenses. See the [model card](../model-card.md), [dataset card](../dataset-card.md) and [data credits](../../README.md#sources-and-credits) for scope and provenance.
