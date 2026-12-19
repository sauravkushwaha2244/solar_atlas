"""Run the same public questions against the currently served model."""
import json
import os
import statistics
from time import perf_counter

from server import reply

SCENARIO = dict(lat=27.5, lon=71.93, mw=1, price=3.2, cost=3.5, connection=.25,
                opex=5, rate=8, life=25, delay=1, pr=78, debt_share=50,
                debt_rate=8, debt_years=12, initial_degradation=1, annual_degradation=.4)
QUESTIONS = [
    "What is the P50 annual generation in MWh?",
    "What is the P90 annual generation in MWh?",
    "What is my P50 NPV in crore?",
    "What is the simple payback?",
    "What is the upfront capex?",
    "What is the project IRR?",
    "What is the pre-tax LCOE?",
    "What is the breakeven tariff?",
    "How much debt does the project draw?",
    "What is the minimum annual DSCR?",
    "What is the equity IRR?",
    "Which month has the highest sunlight?",
    "Which month has the lowest sunlight?",
    "What does P90 mean in the weather scenarios?",
    "How many weather years are replayed?",
    "Which years does the NASA POWER archive cover?",
    "What weather data does the archive contain?",
    "Can nearby plots share a weather cell?",
    "What is the default tilt of the array?",
    "How does the energy calculation account for temperature?",
    "How is revenue calculated?",
    "What does upfront capex include?",
    "What does a positive NPV mean?",
    "How does the terrain check estimate slope?",
    "Can the terrain check establish land title?",
    "What needs to match across study versions?",
    "What sets the decision threshold for study revisions?",
    "What is the rolling-origin Ridge skill?",
    "What is the spatial-block gradient boosting skill?",
    "What was the uncalibrated holdout MAE at Charanka?",
]


def evaluate():
    times = []
    statuses = []
    original_passes = 0
    for question in QUESTIONS:
        info = {}
        start = perf_counter()
        response = reply(question, SCENARIO, '', diagnostics=info)
        times.append(perf_counter() - start)
        original_passes += int(info.get('original_pass', False))
        statuses.append(info.get('status', 'no_generation'))
        print(json.dumps(dict(question=question, seconds=round(times[-1], 3),
                              **info, **response)), flush=True)
    print(json.dumps(dict(model=os.getenv('SOLAR_MODEL', 'local'), count=len(times),
                          original_passes=original_passes, passed=statuses.count('accepted'), errors=statuses.count('error'),
                          fallback=sum(s not in ('accepted', 'no_generation') for s in statuses),
                          thinking=statuses.count('thinking'), median_seconds=statistics.median(times),
                          mean_seconds=statistics.mean(times))))


if __name__ == '__main__':
    os.environ.setdefault('SOLAR_LLM_URL', 'http://127.0.0.1:8091/v1/chat/completions')
    evaluate()
