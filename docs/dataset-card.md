---
language:
- en
task_categories:
- text-generation
configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl
  - split: validation
    path: val.jsonl
  - split: test
    path: test.jsonl
- config_name: supplement
  data_files:
  - split: train
    path: supplement.jsonl
---

# Surya Evidence

Synthetic chat examples for answering Indian solar project questions with numbered citations. Each row has messages and an answer or refusal kind. The user turn contains a JSON question and ordered evidence passages. The assistant answer is the completion target. No private review cases or customer records are included.

The original 3,915 rows split into 3,124 training, 398 validation and 393 test examples. They contain **135 distinct question strings** and 255 refusal targets. The generator combines sampled site and cost assumptions with modeled outputs, retrieved public documentation and templates. Coordinates can share weather cells. Wording and documentation facts repeat across splits. Of 393 test rows, 385 use training question wording. Use this split to test template reproduction. It cannot establish performance on independent field questions.

The separate training supplement adds 140 multi-passage answers and 80 explicit unavailable-value refusals. Its 11 synthetic patterns address earlier failures. Field `pattern` identifies the generator branch. Keep it out of evaluation. Checkpoint 781 predates this supplement.

Weather inputs credit NASA Langley Research Center's POWER Project, funded by the NASA Earth Science Division. [Source and generator](https://github.com/sauravkushwaha2244/solar_atlas/tree/main/solar-atlas).
