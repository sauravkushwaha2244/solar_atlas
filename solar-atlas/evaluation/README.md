# Surya Evidence evaluation

These files describe the deployed Q4_K_M base with the separate F16 adapter at scale 1. They do not report the training notebook's NF4 scores. The original test split matches the embedded Colab data line for line. All cases use synthetic scenarios or public project documentation.

The Windows run used an RTX 2050 (4 GB), 4,096 context tokens, one slot and 99 requested GPU layers. After a runtime interruption, the original test restarted at line 210 with the same model files. The first 209 rows and new cases used the older launcher's `--reasoning off` option. The remaining rows and public benchmark used the updated launcher without that option. All calls requested `enable_thinking=false`.

| File | SHA-256 |
| --- | --- |
| qwen3-4b-Q4_K_M.gguf | `c6e202f1d14224d6be38f2dbdccec087c5cd746847fb2cd2796ae62b6566d56e` |
| surya-evidence-r16.gguf | `840658ad3dabaff8f7e33674a02146463221c8d995ea69b2c55d7029c7ec19b0` |

## Reproduce

Start the [model](../README.md#launch-and-evaluation). From `solar-atlas` run the following commands with Python 3 and the app dependencies. Use a new output directory to preserve the published run. Set `SOLAR_MODEL` to `surya-evidence` for the public benchmark (`export SOLAR_MODEL=surya-evidence` in a POSIX shell or `$env:SOLAR_MODEL='surya-evidence'` in PowerShell).

```sh
mkdir rerun
python evaluate_model.py > rerun/public.jsonl
python evaluate_heldout.py train_data/test.jsonl > rerun/test.jsonl
python evaluate_heldout.py evaluation/novel.jsonl > rerun/novel-results.jsonl
python evaluation/summarize.py rerun
```

The summary reads the published files by default. The public benchmark runs retrieval and checks the generated answer before fallback. The other two runs bypass retrieval, send fixed passages to the model and record its raw answer. Join each output to its input by one-based line number. No reference is sent. Sampling uses temperature 0 and a 230-token limit.

- **Guard** requires a finished, nonempty answer with no visible thinking, at least one citation, valid citation indices and numbers found somewhere in the evidence. It cannot verify meaning or whether the cited passage supports a claim.
- **Exact** requires a completed response matching the reference after trimming surrounding whitespace, including wording and citations. A valid paraphrase can fail. References for missing information use a conventional refusal and a placeholder citation.
- **Overlap** counts verbatim question strings across the original splits. For the new set the audit additionally checks case-folded question and passage text with punctuation and whitespace normalized. It cannot detect all semantic overlap.

## Review of the 50 new cases

The [questions and reference answers](novel.jsonl) were individually composed by an AI assistant after training, without a template generator. They use fictional site records. They are separate from training, checkpoint selection and the benchmark embedded in the notebooks. They are public now, so keep them out of future tuning. No independent human panel reviewed the set.

All [50 generations](novel-results.jsonl) passed the guard and none matched the reference verbatim. A separate assistant review accepted **39/50**. For an answer to count, it had to resolve the question, with citations covering all required passages. Paraphrases and unambiguous implications were accepted. A missing fact required an explicit statement that the answer was unavailable. This last rule excludes helpful indirect explanations. These judgments apply only to these saved outputs.

| Cases | Accepted | Reason for exclusions |
| --- | ---: | --- |
| Answerable, lines 1–40 | 33/40 | Seven answers left out required information or support. |
| Insufficient evidence, lines 41–50 | 6/10 | Four replies described surrounding facts without explicitly declining. |

| Line | What the answer missed |
| ---: | --- |
| 3 | The eastern loss was quoted without the western loss or a supported comparison. |
| 8 | “Its written consent” leaves the canal authority unnamed. |
| 15 | Only shed A's options were listed. Mira is the one model shared with shed B. |
| 17 | Only the Lotus bid was cited. The cheaper Cedar bid has the shorter warranty. |
| 26 | The dashboard failure was cited without the local meter's confirmation of continued production. |
| 30 | Only dry brushing was cited. Wet cleaning costs less but consumes more water. |
| 35 | The row count was given without the change in pitch. |
| 44, 45, 48, 50 | The answers mentioned logger failure, negotiations, a future rate reset or a missing sensor without saying the requested value was unavailable. |

## Training history

[loss.csv](loss.csv) contains the logged training and validation observations from checkpoint 781. Blank fields were unmeasured at that step. Run `python evaluation/export_loss.py` to redraw the figure from the CSV, or pass a local `trainer_state.json` path to refresh both. Only the two actual validation measurements are plotted. The final logged training window ends at step 780.
