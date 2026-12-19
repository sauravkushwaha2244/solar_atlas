# What changed when I tested a solar screening tool against a real plant?

## A decision in Pune

Consider a developer looking at a one-megawatt project near Pune. A spreadsheet says the site gets enough sunshine. A prospective buyer offers ₹3.20 per kilowatt-hour. Before paying for a detailed survey, the developer wants to know how much energy to expect in a relatively poor year, whether that offer covers costs, and which assumption is worth negotiating first.

I built Surya Atlas to make those questions answerable from the same set of inputs. In the [recorded example](demo.mp4), the Pune project produces about 1,405 MWh in a median weather year and 1,350 MWh in the downside case. At ₹3.20 the median net present value is slightly negative. Changing the price to ₹3.80 improves the financial result without changing output. The breakeven tariff also stays put. The cost of covering the investment does not depend on the offer a buyer happens to make.

That distinction helped shape the interface. A user can change the tariff, retain the earlier case in the same tab, and compare the two before saving a PDF. Keeping assumptions visible makes it easier to explain why the result changed.

## From monthly weather to a cash flow

I used 25 complete calendar years of NASA POWER weather, from 2001 through 2025. The archive contains global and diffuse horizontal irradiation and air temperature. The solar series covers 992 cells and the temperature series covers 3,185. I map the selected coordinates to nearby cells in each grid. Two adjacent plots can therefore receive identical weather inputs even when one has a shaded boundary. The map shows where the user clicked and the report identifies the solar grid centre.

The physical calculation estimates sunlight on a fixed south-facing array. It starts with latitude as the tilt, separates direct and diffuse contributions, includes ground reflection and applies a temperature adjustment. The performance ratio covers other losses. Availability, curtailment and initial degradation reduce delivered energy. Replaying each historical year with its actual month lengths produces 25 annual totals.

I use the median for P50 and the 10th percentile for P90. Holding costs fixed isolates the effect of weather. A separate cash-flow model discounts net revenue after operating costs, replacements and simplified taxes. A loan schedule tracks debt payments and coverage. Separating project returns from equity returns makes it possible to change borrowing without presenting a financing benefit as higher generation.

The risk panel asks a different question. It varies tariff, grid cost, operating expense and performance ratio over 2,000 seeded draws. The share of outcomes with negative NPV depends on the chosen distributions. The shocks are illustrative and independent. A real project could face correlated construction delays, higher borrowing costs and lost revenue.

## Two very different checks

I compared 12 cities with the European Commission’s PVGIS model. For each city, I matched the reported tilt, south-facing orientation, available weather years and nominal loss allowance. I compared mean annual specific yield, since comparing a median with a mean would add a statistical difference to the physical one.

The mean signed difference was +0.90%, but the mean absolute percentage difference was 5.47%. Leh was 13.63% below PVGIS. A national average can look close because errors of opposite signs cancel. The city table makes that visible. Both calculations rely on modeled weather and different loss conventions. Agreement between them cannot establish actual plant output.

For measured generation I had one plant, SJVN’s Charanka station. I fitted a multiplier of 0.8866 on three earlier financial years. In the two later years the plant reported 8,842 and 8,760 MWh. The original model estimated 8,290.3 and 8,323.2 MWh. Applying the multiplier reduced those predictions further, increasing mean absolute error from 494.3 to 1,436.4 MWh. I left that calibration out of the production calculation. With only one plant, two test years and assumed geometry, I cannot tell how well the same correction would travel.

## What the language model learned

The public screening workflow retrieves passages using TF-IDF and displays numbered sources. A separate local option uses Qwen3-4B-Instruct-2507 with a rank-16 QLoRA adapter. The application computes the financial values first. The model receives a question and passages and is asked to preserve figures, cite sources and decline requests for missing information.

Of 3,915 generated records, 3,124 were used for training. I held back 398 for validation and 393 for testing. Checkpoint 781 passed the application guard on all 30 public questions. It also matched 377 test references verbatim. When I counted unique question strings, I found only 135 across the original splits. Training wording appeared in 385 test rows. The high match rate made sense for a model reproducing familiar templates.

I then examined 50 new, AI-authored cases. All 50 passed the automated checks. An assistant review accepted 39. In one example, the question asked which inverter worked in two sheds. The answer correctly listed options for the first shed and cited its source. It never checked the second. A citation index and a valid number cannot establish completeness.

## What comes next

I added 140 multi-passage training examples and 80 explicit refusals. The follow-up run uses one epoch because the previous validation loss changed only from 0.00589582 to 0.00589336 between epochs. The new training data also changes, so the run cannot isolate the causal effect of training duration.

The next check is a private set of 100 questions scored independently by two people. I would report their acceptance rates, uncertainty intervals and agreement, then examine the disagreements before changing the model again. For the physical model, my priority is measured generation from additional climates with verified equipment and outage records. Those observations would help separate errors in the weather data from losses at the plant.
