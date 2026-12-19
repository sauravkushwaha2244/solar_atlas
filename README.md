# Surya Atlas

Surya Atlas helps you screen potential solar sites across India. Estimate annual electricity generation, compare financial scenarios, and review the evidence behind a study. The bundled NASA POWER dataset covers 2001–2025, so you can run a historical assessment without a weather API key or an AI model.

## Quick start

Install Python 3.10 or newer and Git. Clone the repository and enter the application directory.

```sh
git clone https://github.com/sauravkushwaha2244/solar_atlas.git
cd solar_atlas/solar-atlas
python -m venv .venv
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

**Linux or macOS**

```sh
. .venv/bin/activate
python -m pip install -r requirements.txt
python server.py
```

Open [localhost on port 3000](http://localhost:3000). If your system uses `python3`, use it to create the virtual environment.

## Explore a site

Choose a location and enter your project assumptions. Compare the annual generation estimates before changing costs or tariffs.

| Estimate | How to interpret it |
| --- | --- |
| P50 | Median annual generation across the 25 historical weather years |
| P90 | 10th percentile of annual generation, useful for exploring lower-yield years |
| Net present value | Financial result for each yield scenario using the same cost and tariff assumptions |

P50 and P90 reflect historical weather variation. Monthly data and coarse grid spacing limit accuracy at individual sites. See the [application guide](solar-atlas/README.md) for model assumptions, validation, live forecasts, and deployment guidance.

## Evidence review and optional training

For local AI on Linux, macOS or Windows, install the Python requirements above and put llama.cpp's `llama-server` on PATH. Windows can also use the copy bundled with Ollama. From `solar-atlas`, run `python start_evidence.py` instead of starting a separate web server. The rank-16 adapter is included. Git users must supply the unmodified Qwen3-4B-Instruct-2507 Q4_K_M base as `models/qwen3-4b-Q4_K_M.gguf`. The full offline model ZIP already includes this file. See the [launch guide](solar-atlas/README.md#launch-and-evaluation) and [checkpoint 781 results](solar-atlas/README.md#surya-evidence-checkpoint-781).

The app can return source excerpts with citations. To generate answers, configure `SOLAR_LLM_URL` with a trusted OpenAI-compatible chat completions endpoint. The app sends study excerpts to that endpoint.

The training notebooks are independent of the local app setup.

| Notebook | Runtime |
| --- | --- |
| [Colab QLoRA](Surya-Evidence-QLoRA.ipynb) | Single GPU |
| [Kaggle QLoRA](Surya-Atlas-Kaggle-T4x2.ipynb) | Two T4 GPUs |

To regenerate the Kaggle notebook from the Colab notebook, run `python build_kaggle.py` from the repository root. This overwrites the Kaggle notebook, so save any independent edits first.
