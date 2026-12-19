---
base_model: Qwen/Qwen3-4B-Instruct-2507
library_name: peft
pipeline_tag: text-generation
datasets:
- maddyy2222/surya-evidence
tags:
- lora
- qlora
- solar
---

# Surya Evidence • checkpoint 781

A rank-16 LoRA adapter for short cited answers about solar screening in India. Load the PEFT files with [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) (Apache 2.0), or use the separate F16 GGUF adapter with the unmodified Q4_K_M base via llama.cpp. Do not combine this with the previous merged Surya model.

```sh
llama-server -m qwen3-4b-Q4_K_M.gguf --lora surya-evidence-r16.gguf -c 4096 --port 8091
```

Use the base tokenizer and chat template. The system prompt asks for evidence-only responses with exact numbers and citations. The user message is a JSON string with a question and an ordered evidence array. Citations start at [1]. Treat outputs as drafts for human checking. The adapter cannot calculate yield or determine project viability independently.

## Training

The application generated 3,124 training examples from synthetic financial assumptions, city coordinates, NASA POWER weather and retrieved documentation. Validation used 398 examples and the original test used 393. NF4 QLoRA trained attention projections q, k, v and o for two epochs with rank 16, alpha 32, dropout 0.05, initial learning rate 0.0001 and completion-only loss. Validation loss reached 0.00589336 at step 781. The later training supplement was excluded.

## Deployed evaluation

| Test | Result |
| --- | --- |
| Application guard with retrieval | 30/30 |
| Original fixed evidence | 393/393 guard, 377/393 exact |
| New fixed evidence | 50/50 guard, 0/50 exact, 39/50 accepted on assistant review |
| New answerable questions | 33/40 accepted |
| New insufficient evidence cases | 6/10 explicit refusals |

The guard checks numbers and citation indices. It missed incomplete comparisons, ambiguous references and indirect refusals. Original test wording appeared in training for 385 of 393 rows. The 50 new questions and their review were AI-authored. These results do not establish human-verified accuracy or improvement over the base model. See [reproduction and failures](https://github.com/sauravkushwaha2244/solar_atlas/tree/main/solar-atlas/evaluation).
