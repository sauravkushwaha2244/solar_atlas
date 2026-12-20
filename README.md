# Surya Atlas

Screen solar sites across India using P50/P90 electricity yield, NPV, IRR, LCOE and cited answers about project studies.

[Try Surya Atlas](https://surya-atlas.onrender.com/app) &middot; [Watch the two-minute demo](https://huggingface.co/spaces/maddyy2222/surya-atlas) · [Case study](docs/case-study.md) &middot; [ML fine-tuning and integration](docs/fine-tuning/README.md) · [![CI](https://github.com/sauravkushwaha2244/solar_atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/sauravkushwaha2244/solar_atlas/actions/workflows/ci.yml)

The free Render service may take a minute to wake up. Pick Pune under Reference sites to see yield and project value without signing in. Public study review returns cited excerpts. The optional Qwen adapter runs locally.

| Choose a site | Review cash flows |
| --- | --- |
| ![Map and weather scenarios](docs/map.png) | ![Project finance](docs/finance.png) |
| **Rank NPV sensitivities** | **Estimate probability of loss** |
| ![Tornado chart](docs/tornado.png) | ![NPV distribution](docs/risk.png) |

## Results

| Check | Observed result | Reproduce |
| --- | --- | --- |
| Charanka gross generation, two held-out years | 494.3 MWh mean absolute error. Fitted correction increased it to 1,436.4 MWh. | [Measured validation](solar-atlas/data/validation.json) |
| 12 cities versus PVGIS | +0.90% mean signed difference, 5.47% MAPE | [City table](#comparison-with-pvgis) |
| Rank-16 Qwen3 adapter | 30/30 app guard checks, 377/393 original test answers matched exactly | [Saved outputs](solar-atlas/evaluation/) |
| Separately composed questions | 39/50 accepted by AI review despite 50/50 guard passes | [All 11 failures](solar-atlas/evaluation/README.md) |

## Architecture

```mermaid
flowchart LR
  A[NASA POWER 2001–2025] --> B[engine.py • P50 and P90]
  B --> C[finance.py • NPV, IRR, LCOE and DSCR]
  C --> D[Web workspace]
  C --> F[TF-IDF retrieval]
  E[Study excerpts] --> F
  F -->|Default cited excerpts| D
  F -->|Optional| G[Qwen3-4B + LoRA]
  G --> H[Number and citation checks]
  H -->|Accepted answer or source fallback| D
```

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

Choose **Workspace → Pune**. Compare the median and downside values. Add the current case, change the sale tariff from ₹3.20 to ₹3.80, calculate again and add the new case. Up to four cases stay in this browser tab. Choose **Print / Save PDF** to export. Current weather and news require internet access. Historical calculations and cited retrieval run without an account, API key or GPU.

## Limitations

- The P90 is the 10th percentile of 25 replayed weather years at fixed costs. Nearby plots can share a grid cell. Confirm shading, land rights, plant design and grid access independently.
- The probability of a negative NPV assumes independent shocks around the current inputs. It excludes weather variation and cannot predict a project's actual default probability.
- Charanka is the only measured plant check. The PVGIS comparison uses another model. The fitted Charanka adjustment performed worse and is excluded.
- The original 3,915 examples contain 135 distinct question strings. Training wording recurs in 385/393 test rows. The 50 additional questions and their review were AI-authored. No human accuracy claim is made.

## Comparison with PVGIS

Mean annual specific yield in kWh/kWp for 2005–2023, using the reported south-facing fixed slope at each site. Atlas uses a 1 MW array and PVGIS uses 1 kWp. MWh/MW and kWh/kWp are numerically equivalent. The comparison uses mean annual yield on both sides rather than the dashboard median.

| City | Atlas mean | PVGIS mean | Difference |
| --- | ---: | ---: | ---: |
| Jaisalmer | 1786.7 | 1767.0 | +1.12% |
| Pune | 1561.7 | 1507.0 | +3.63% |
| Chennai | 1534.2 | 1493.9 | +2.70% |
| Guwahati | 1412.6 | 1323.8 | +6.71% |
| Shimla | 1523.8 | 1616.1 | -5.71% |
| Leh | 1749.0 | 2025.1 | -13.63% |
| Mumbai | 1594.1 | 1518.8 | +4.96% |
| Bengaluru | 1632.2 | 1515.4 | +7.71% |
| Delhi | 1508.1 | 1620.2 | -6.92% |
| Kolkata | 1396.4 | 1412.4 | -1.13% |
| Hyderabad | 1596.4 | 1502.0 | +6.28% |
| Bhopal | 1610.4 | 1531.6 | +5.15% |

The [European Commission PVGIS PVcalc service](https://re.jrc.ec.europa.eu/api/v5_3/PVcalc) used ERA5, free-standing crystalline silicon, no horizon shading and 14% system loss. Atlas used the same years, returned tilt, PR 86%, no initial degradation or curtailment, and a separate cell-temperature adjustment. The two loss definitions, irradiance sources and thermal models differ. Percentage differences are 100 × (Atlas / PVGIS − 1). Bias averages signed differences and MAPE averages their magnitudes. From `solar-atlas`, run `python compare_pvgis.py` with the [saved responses](solar-atlas/evaluation/pvgis/) or add `--refresh` to fetch them again.

## Run and verify the service

From the repository root run `docker build -t surya-atlas .` and `docker run --rm -p 127.0.0.1:3000:3000 surya-atlas`. Check `GET /health` for HTTP 200 and `ok`. The standalone server uses loopback and PORT 3000 by default. Docker and the [Render blueprint](render.yaml) set HOST to 0.0.0.0. Keep SOLAR_LLM_URL unset on public hosts. Supply optional secrets through the host environment. Only the Supabase publishable key belongs in the client.

Requests under /api/ are limited to 60 per minute per direct peer per process. The app ignores spoofable forwarded addresses. Configure per-client limits at a trusted proxy when sharing an origin. JSON logs omit query strings and bodies. From `solar-atlas`, install pytest and run `python -m pytest -q` and `python -m compileall -q .`.

### Terrain checks

Check terrain samples four nearby points with [Open-Meteo](https://open-meteo.com/en/docs/elevation-api). If that request fails or samples are missing, the server sends the same nearby coordinates to [Open Topo Data](https://www.opentopodata.org/datasets/srtm/) for NASA SRTM 90 m elevations. Each estimate uses one provider. Different elevation grids can produce different slopes. The server caches up to 2,048 successful site results in memory per process and omits coordinates from error logs. Use a parcel survey for site design.

## Evidence review and optional training

Download the [checkpoint 781 PEFT and GGUF adapters](https://huggingface.co/maddyy2222/surya-evidence-r16) and the [synthetic training dataset](https://huggingface.co/datasets/maddyy2222/surya-evidence). The separate supplement belongs to the next experiment. It was excluded from checkpoint 781.

For local AI on Linux, macOS or Windows, install the Python requirements above and put llama.cpp's `llama-server` on PATH. Windows can also use the copy bundled with Ollama. From `solar-atlas`, run `python start_evidence.py` instead of starting a separate web server. The rank-16 adapter is included. Git users must supply the unmodified Qwen3-4B-Instruct-2507 Q4_K_M base as `models/qwen3-4b-Q4_K_M.gguf`. The full offline model ZIP already includes this file. See the [launch guide](solar-atlas/README.md#launch-and-evaluation) and [checkpoint 781 results](solar-atlas/README.md#surya-evidence-checkpoint-781).

The app can return source excerpts with citations. To generate answers, configure `SOLAR_LLM_URL` with a trusted OpenAI-compatible chat completions endpoint. The app sends study excerpts to that endpoint.

The training notebooks are independent of the local app setup.

| Notebook | Runtime |
| --- | --- |
| [Colab QLoRA](Surya-Evidence-QLoRA.ipynb) | Single GPU |
| [Kaggle QLoRA](Surya-Atlas-Kaggle-T4x2.ipynb) | Two T4 GPUs |

To regenerate the Kaggle notebook from the Colab notebook, run `python build_kaggle.py` from the repository root. This overwrites the Kaggle notebook, so save any independent edits first.

See the [model card](docs/model-card.md), [dataset card](docs/dataset-card.md), [experiments](experiments.md), [technical guide](solar-atlas/README.md) and [résumé bullets](docs/resume.md).

## Sources and credits

The NASA Langley Research Center POWER Project, funded by NASA's Earth Science Division, supplied [monthly regional data](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/) for 2001–2025. The archived CSV files omit the original API version and retrieval date. [Open-Meteo](https://open-meteo.com/) provides weather and elevation under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with [API usage terms](https://open-meteo.com/en/terms). Site forecasts and slope estimates transform those data. Maps credit [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Natural Earth and GeoNames. See the technical guide for imagery, fonts, libraries and SJVN reports. The [Qwen license](solar-atlas/LICENSE-Qwen3) applies to the base model.

## License

The original Surya Atlas code is licensed under the [Apache License 2.0](LICENSE). Third-party models, libraries, fonts, maps and data retain their respective licenses and attribution requirements. See [Sources and credits](#sources-and-credits) and the [Qwen license](solar-atlas/LICENSE-Qwen3).
