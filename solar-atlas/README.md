# Surya Atlas

India-wide solar screening, financial scenario modelling and evidence-backed study review. The bundled dataset is real NASA POWER monthly data from 2001–2025, covering the India regional envelope including islands. No external weather key or account is required.

## Run

Use Python 3.10 or later. From this directory run:

    python -m venv .venv
    . .venv/bin/activate
    pip install -r requirements.txt
    python server.py

Open http://localhost:3000. Set PORT to choose another port. This is a final-year prototype. Use a production application server/reverse proxy, TLS and rate limits for a public deployment. For local generation on Windows, Linux or macOS, follow the [rank-16 adapter setup](#launch-and-evaluation) and use `python start_evidence.py` in place of `python server.py`. Alternatively set SOLAR_LLM_URL to a trusted OpenAI-compatible chat completions endpoint before starting server.py. Study excerpts are sent to that endpoint when configured. Without an available local generator the app returns retrieved evidence with citations. Answers can contain mistakes and the source list should be checked.

## Current weather and solar news

The weather report uses Open-Meteo. The daily generation forecast uses forecast global and diffuse irradiation and mean air temperature in the same fixed-tilt PV model as the long-term assessment. It compares the forecast with the historical median daily yield for that month. The short-term forecast is separate from the financial assessment.

The solar news card shows the latest headlines published by pv magazine India. To enable on-demand Gemini summaries, set the server's `GEMINI_API_KEY` environment variable before running `python server.py`. Optionally set `GEMINI_MODEL` to override `gemini-3.5-flash-lite`. Headlines and weather are available without a Gemini key.

## Research design and data

The weather CSVs hold 300 months from 2001–2025. NASA POWER monthly coverage begins in January 1984 for global and diffuse solar irradiation and January 1981 for 2 m temperature. The common period uses CERES SYN1deg and MERRA-2. The 992 solar cells and 3,185 temperature cells cover the regional envelope, including adjoining waters and countries. Solar uses kWh/m²/day and temperature uses °C. Run `python download.py` to reproduce the archive and the spatial validation inputs. See [NASA POWER monthly data](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/).

The south-facing array defaults to latitude tilt. The model uses mid-month daily solar geometry, isotropic sky diffuse and 0.20 ground reflectance. Cell heating uses a 45 °C nominal operating cell temperature and energy-weighted daylight irradiance. The silicon multiplier is 1 − 0.0035 × (T_cell − 25). The entered performance ratio represents other losses. Monthly weather and coarse grid spacing limit site-level accuracy. See [pvlib’s plane-of-array model](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.irradiance.get_total_irradiance.html).

Each of the 25 weather years is replayed with its actual month lengths. P50 is the median annual yield. P90 is the empirical 10th percentile with linear interpolation. The corresponding NPVs use the same cost and tariff assumptions. These quantiles account for historical weather variability.

Run `python validate.py` to reproduce `data/validation.json`. Rolling-origin Ridge tests hold out 2011–2025 one year at a time and use prior monthly means as the baseline. The four spatial folds hold out 4° blocks with a 1° buffer. Gradient boosting uses coordinates, season, T2M climatology, grid elevation, cloud cover and aerosol optical depth to predict long-run monthly GHI. Its baseline is inverse-distance weighting of the four closest training cells. Skill is 1 − MAE_ml / MAE_baseline. The spatial score applies where those predictor fields are available. Clouds and aerosols help produce the CERES target, so this is a gap-filling experiment within the gridded product. Project yield uses archived data directly. See [NASA POWER cloud and aerosol sources](https://power.larc.nasa.gov/docs/methodology/data/sources_clds_aerosols/).

The Charanka plant comparison uses SJVN gross generation for FY 2017–18, 2018–19 and 2022–23 to fit a multiplier and holds out FY 2023–24 and 2024–25. The park location, 5.6 MW nominal DC and latitude tilt are screening assumptions. The factor increased holdout error and is excluded from project estimates. Sources are [plant specifications](https://sjvn.nic.in/en/charanka-solar-power-station), [early operating figures](https://sjvn.nic.in/index.php/en/node/1139), [FY 2023–24 annual report](https://sjvn.nic.in/sites/default/files/2025-10/1135006895_PageDocument_Annual%20Report-2023-24Final.pdf#page=24), [FY 2024–25 annual report](https://sjvn.nic.in/sites/default/files/2025-10/1983880540_PageDocument_SJVNAnnualReport2024-25Final.pdf#page=29) and [park coordinates](https://www.adb.org/sites/default/files/project-documents/44431-013-ind-iee-01.pdf#page=76).

The local terrain check uses Open-Meteo's elevation API (Copernicus DEM) and four samples spaced approximately 500 m across. Its availability depends on the upstream service. Open-Meteo licensing applies to commercial use. The land map is from Natural Earth and the locality index is from GeoNames cities5000 (CC BY 4.0). It supports point selection throughout the regional envelope even when a town is absent from the gazetteer. Solar photography via Unsplash image 1509391366360-2e959784a276. Fonts are DM Sans and DM Serif Text (SIL OFL). Charts use Apache ECharts; map controls use Leaflet.

## Project finance

The default ₹3.50 crore/MW plant assumption is split into ₹1.35 modules, ₹0.35 inverters, ₹1.20 balance of system and ₹0.60 EPC, all in crore/MW. They are scenario assumptions. Land and grid evacuation are fixed project costs. The default inverter replacement is ₹0.25 crore/MW in operating year 11. Availability and curtailment are applied separately from the entered performance ratio. The example degradation schedule uses 1% in year one and 0.4 percentage points per later year from the [LONGi Hi-MO 7 performance warranty](https://static.longi.com/Limited_Warranty_for_LON_Gi_PV_Modules_HE_Bifacial_Series_of_Dual_Glass_V05_UBG_20240914_pdf_06107f9873.pdf#page=3). Saved scenarios with a single plant-cost field retain their total plant cost and previous degradation schedule when loaded.

Project NPV, IRR and simple payback use unlevered cash flow after simplified cash income tax. The tax rate defaults to zero and accepts a project-specific effective rate. Straight-line depreciation excludes land and includes replacement on its own schedule. Taxable income has a zero floor and losses do not carry forward. LCOE is pre-tax discounted lifecycle cost divided by discounted delivered energy. The NPV breakeven tariff equals that LCOE when tax is off and uses a monotone root solve when tax is on.

The debt option draws a fixed capex share upfront and capitalises interest during construction. Level real annual payments begin in the first operating year. Equity IRR uses cash flow after debt service and tax with an interest deduction. DSCR uses cash available after operating costs, tax and replacement divided by scheduled principal and interest. IRR is unavailable when there is no unique admissible result.

The tornado chart changes one input at a time by 10% and includes a P90 weather case against P50. The capex case scales upfront costs while holding replacement cost fixed. The budget optimiser maximises installed DC capacity in 1 kW steps under the upfront capex ceiling.

## Authentication and private data

Email/password, email links and Google OAuth use the linked Supabase project through a narrowly scoped same-origin proxy. Only a publishable key is used. Email is enabled on the connected project. Google requires provider credentials in Supabase Auth → Providers → Google. Register the Supabase callback URI shown there in the Google OAuth client and add the deployed app's /login URL in Supabase Auth redirect settings; also check the default site URL for email confirmations. Keep client secrets in the provider dashboard. For your own project set the Supabase project URL and publishable key in server.py and the publishable key in static/ui.js, and apply schema.sql. Row level security restricts saved scenarios to their owners. Unsaved questions and study excerpts are processed for the current request only.

## Study review

The CSV importer reads original and revised analyst-supplied files with the headers in static/study-template.csv. It requires one matching project allocation in INR crore per file, matching cost basis, distinct version IDs and an explicit status. The app cites CSV row numbers, asks the analyst to verify comparability, and computes the effect on NPV under the upfront-cost assumption. The reviewer enters the memo ceiling and pastes its supporting text. The ceiling is inclusive. The reader may ask about these excerpts and the active scenario without logging in. Automated determination of a binding approval from arbitrary legal text is outside this prototype.

## Surya 4B model card

Surya 4B adapts [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) under the [Apache 2.0 licence](LICENSE-Qwen3). The Colab run used NF4 QLoRA on the attention projections with rank 8, alpha 16, dropout 0.05 and a learning rate of 0.0001. It trained for one epoch on 200 sampled examples and evaluated 40 validation examples. The original weather archive splits years into 2001–2022 for training, 2023–2024 for validation and 2025 for testing.

The training examples ask about monthly weather values supplied in the prompt. The app retrieves site results and study excerpts separately. A model can select the wrong month, attach a valid number to the wrong metric, or cite a passage that does not support the claim. Review the quoted evidence before using an answer. The app requires at least one in-range citation, checks numeric tokens against the retrieved passages and returns extracts on failure. Generation is limited to 230 tokens and 90 seconds. The client requests thinking off and rejects exposed reasoning or truncated responses.

### Launch and evaluation

For the rank-16 Surya Evidence adapter, run `python start_evidence.py` from this directory. Open http://127.0.0.1:3000 when ready. Ctrl+C stops both services. The launcher looks for llama.cpp's `llama-server` on PATH or uses the copy bundled with Ollama on Windows. It verifies the active adapter using `/lora-adapters`. Use `--server /path/to/llama-server` to choose a binary, `--base /path/to/base.gguf` for another location, or `--gpu-layers 0` for CPU. Files normally go in `models/`. Windows also checks `%LOCALAPPDATA%\surya-atlas-model` for the base.

- `qwen3-4b-Q4_K_M.gguf` is the unmodified Qwen3-4B-Instruct-2507 base.
- `surya-evidence-r16.gguf` is the F16 adapter exported from `best-adapter` (rank 16, alpha 32, checkpoint 781).

On Linux or macOS you can also start the two services directly. Use a llama.cpp build with Qwen3 and LoRA support. From this directory in the first terminal run

```sh
llama-server -m models/qwen3-4b-Q4_K_M.gguf \
  --lora models/surya-evidence-r16.gguf \
  --host 127.0.0.1 --port 8091 -c 4096 -np 1 --alias surya-evidence
```

In a second terminal run

```sh
SOLAR_LLM_URL=http://127.0.0.1:8091/v1/chat/completions SOLAR_MODEL=surya-evidence python3 server.py
```

The standalone web server defaults to loopback. Set HOST=0.0.0.0 only when exposing it intentionally. Set SOLAR_LLM_URL=http://127.0.0.1:8091/v1/chat/completions to enable generation for a separately launched server. The older `start-model.sh` downloads a different merged model. Do not apply this adapter to that model.

To rebuild the adapter, use a Python environment with llama.cpp conversion dependencies. Set the paths to your llama.cpp checkout, original Hugging Face base directory and PEFT adapter directory.

    $models = "$env:LOCALAPPDATA\surya-atlas-model"
    python "$llamaCpp\convert_lora_to_gguf.py" --base "$models\base" --outtype f16 --outfile ".\models\surya-evidence-r16.gguf" "$adapterDir"

For separate terminals, `start-model.ps1` automatically selects this pair when the adapter exists. To run the older merged model explicitly, use the following commands in separate terminals.

    .\start-model.ps1 -Model "$env:LOCALAPPDATA\surya-atlas-model\surya-4b-Q4_K_M.gguf"

    $env:SOLAR_MODEL = 'surya-4b'
    $env:SOLAR_LLM_URL = 'http://127.0.0.1:8091/v1/chat/completions'
    python server.py

The launcher uses the CUDA runtime bundled with Ollama on this machine. Use -Server for another CUDA llama-server executable or -Model for a different GGUF. For limited VRAM try -GpuLayers 24 or -Context 2048. The local inference server listens on port 8091. The standalone app makes no model requests unless SOLAR_LLM_URL is set.

On Linux, run `bash start-model.sh` to download the [pinned Surya 4B release](https://huggingface.co/maddyy2222/qwen-solar-app/tree/a3a130f3f33a4cc27a70a596ef1d840eceb9b363). The CPU launcher verifies its SHA-256 and caches it under `$XDG_CACHE_HOME/surya-atlas-model` or `~/.cache/surya-atlas-model`. It skips the old 0.5B baseline when found at `model.gguf`. Other manually installed files at that path take precedence as trusted local models. Set `SOLAR_GGUF_URL` and `SOLAR_GGUF_SHA256` to select a different verified release.

Run python evaluate_model.py once per served model with SOLAR_MODEL set to its label. Each JSON line includes the question, generated candidate, sources, returned answer and latency. The final line compares the original numeric and index check, which allowed missing citations, with the current acceptance rule. The benchmark uses 30 public app questions and skips production fallback logging.

For unsupported, truncated or thinking responses without a memo, the app records a synthetic question and cited answer for the retrieved topic in .surya-fallbacks/candidates.jsonl. It uses public documentation and a fixed example scenario. User text, coordinates, project values and model responses are excluded. Review and deduplicate candidates before adding them to the next training split. Keep held-out data separate.


### Surya Evidence checkpoint 781

This run uses the **rank-16 adapter** with the unmodified Qwen3-4B-Instruct-2507 Q4_K_M base. The [public app benchmark](evaluation/public.jsonl) includes retrieval. The two evidence tests send frozen passages directly to the model. The guard checks citation indices and numbers. It can accept an incomplete answer. Exact match includes wording, punctuation and citations.

| Evaluation | Guard passed | Exact reference |
| --- | ---: | ---: |
| Public app questions | 30/30 | No reference |
| [Original test split](evaluation/test.jsonl) | 393/393 | 377/393 |
| [New evidence cases](evaluation/novel-results.jsonl) | 50/50 | 0/50 |

The public run had zero errors and zero fallbacks. Median response time was 0.75 seconds on an RTX 2050 with 4 GB VRAM. The historical 29/30 runs below used a different setup. A single extra guard pass does not establish a gain in accuracy.

The original 3,915 examples contain **135 distinct question strings**. In the test split, 89 of 97 distinct questions and 385 of 393 rows reuse training wording. Documentation facts also repeat. Treat the original scores as a measure of template reproduction. All eight rows with unseen wording matched exactly, too few to establish generalization. All 370 answerable rows matched exactly. Seven of 23 refusals matched exactly. The other 16 used different refusal wording with the same citation.

On the [50 separately authored questions](evaluation/novel.jsonl), an assistant review accepted **39/50** replies, including 33/40 answerable cases and 6/10 explicit refusals. For example, the model listed one shed's compatible inverters without identifying the model shared by both sheds. The guard accepted that answer. Verbatim matching rejected even correct paraphrases. See the [rubric, all 11 exclusions and reproduction commands](evaluation/README.md).

#### Training history

Checkpoint 781 logged 78 training intervals and two validation measurements. Validation loss was **0.00589582** at step 390 and **0.00589336** at step 781. The last logged training loss was 0.0027 at step 780. These values come from the saved trainer state. The [CSV](evaluation/loss.csv) preserves the logged precision. New notebook runs include `training-history.jsonl` in the results archive.

![Training loss on a log scale with two validation observations](evaluation/loss.svg)

### Earlier merged model evaluation

The merged surya-4b-Q4_K_M.gguf is 2,497,279,040 bytes. Its SHA-256 is `265f01a6eb68d34ea2ea4c3493e6e522b0a0151d1628d427b9274ff6d03742d7`. The build used Qwen revision `cdbee75f17c01a7cc42f958dc650907174af0554` and merged all 144 LoRA projection updates in an F16 GGUF before quantization.

| Model | Original check | Citation required | Raw fallbacks | Median response |
| --- | ---: | ---: | ---: | ---: |
| Qwen2.5 0.5B | 25/30 | 0/30 | 30/30 | 0.19 s |
| Qwen3 4B | 29/30 | 29/30 | 1/30 | 0.79 s |
| Surya 4B | 29/30 | 29/30 | 1/30 | 0.79 s |

These are single-run measurements on an RTX 2050 with 4 GB VRAM, 4,096 context tokens, 99 requested GPU layers and one slot. The timing includes retrieval, generation and checks. Background conversion ran during the untuned benchmark. No run returned visible thinking. Both 4B models misinterpreted P90 and fell back to the retrieved evidence. Manual review of all 30 tuned candidates also found a cited answer claiming the array tilt was unspecified even though the evidence gave latitude tilt.

A separate sample of 30 original 2025 weather prompts used seed 42 and excluded the notebook example. With a 100-token cap, the 0.5B, untuned 4B and tuned 4B matched 4, 9 and 13 references respectively under a text heuristic. It requires exactly the expected set of named months and the expected numeric value somewhere in the reply. Extra month names can cause false negatives, and a number used in the wrong context can pass.
## Evidence training

From this directory run `python make_training_data.py --scenarios 300 --out train_data`. The script uses synthetic financial assumptions, distinct rounded city coordinates and the server's own retrieval code. It excludes the normalized questions from evaluate_model.py and deduplicates prompts across splits. Sites can share NASA grid cells. The same documentation facts and question wording can occur across splits. The default seed produced 3,124 training, 398 validation and 393 test examples. Of the 3,915 targets, 255 are cited refusals. The numeric guard alone cannot establish factual correctness.

On a CUDA runtime with the training dependencies installed, run `python train_evidence.py`. The Colab notebook includes the dependencies and an embedded snapshot of the three splits, guard and benchmark prompts. The updated trainer uses rank 16, one epoch and completion-only masks. Run `python augment.py` to reproduce the 220 extra training rows in supplement.jsonl. The original checkpoint 781 used two epochs without this supplement. It saves the adapter with the lowest validation loss under surya-evidence-v2/best-adapter. Recovery checkpoints are saved every 10 optimizer steps. After interruption, rerun with the same data, base, output directory and `--resume` to load the latest checkpoint. The scores file compares the same NF4 model with the adapter disabled and enabled on both held-out sets. Run evaluate_model.py separately against each deployed GGUF to measure application latency and fallback behavior after quantization.
