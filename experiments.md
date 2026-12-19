# Evidence experiments

Dates refer to the local benchmark or start of training. Keep the name of the evaluator with every score.

| Date | Data | LoRA rank | Epochs | Validation loss | Original test | New cases |
| --- | --- | ---: | ---: | --- | --- | --- |
| 2026-12-19 | Original 3,124 training rows | 16 | 2 | 0.00589582 at step 390, 0.00589336 at step 781 | 393/393 guard, 377/393 verbatim | 39/50 assistant review |
| 2026-12-19 | Original plus 140 comparisons and 80 refusals | 16 | 1 | Pending | Pending | Private review pending |

The first row uses a separate GGUF adapter over Q4_K_M. The second run starts from the unmodified base with NF4 training. Its public 50-case set informed the new example patterns and can only serve as regression coverage. A comparison between rows mixes a change in data with a change in duration.

See [training history](solar-atlas/evaluation/loss.csv) and the [evaluation protocol](solar-atlas/evaluation/README.md).
