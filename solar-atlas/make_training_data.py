"""Build QLoRA chat rows from the app's own evidence pipeline.

    python make_training_data.py --scenarios 300 --out train_data

Writes train.jsonl, val.jsonl and test.jsonl. Rows are split by scenario, so a
held-out site never appears in training. Benchmark questions are excluded.
"""
import argparse, json, os, random, re

from engine import ROOT
from evaluate_model import QUESTIONS as BENCH
from server import evidence_messages, reply, supported

def sentences(text):
    return re.split(r'(?<=[.!?])\s+(?=[A-Z₹])', text.strip())

def norm(q):
    return re.sub(r'\W+', ' ', q.lower()).strip()

HELD_OUT = {norm(q) for q in BENCH}

# (regex for the answering sentence, question phrasings)
METRICS = [
    (r'P50 annual generation is', ["How much electricity should this plant produce in a typical year?", "Give the median yearly energy output.", "Expected annual MWh at P50?", "What annual yield does the model give for this site?"]),
    (r'P50 NPV is', ["Is this project profitable?", "What NPV does the base case show?", "How much net present value does the median case give?", "Will the project make money in the median case?"]),
    (r'The simple payback is', ["How many years until the money is paid back?", "What is the payback period?", "When does the investment recover its cost?"]),
    (r'Weather-only P90', ["How low could annual output fall in a poor weather year?", "Give the P90 generation and NPV.", "What happens to NPV in a P90 weather year?", "What is the downside weather case?"]),
    (r'come from the median', ["What do P50 and P90 mean here?", "How are the P90 numbers calculated?", "Explain the P50 and P90 scenarios."]),
    (r'Upfront capex is', ["How much does the project cost to build?", "What total capital outlay is required?", "State the upfront investment."]),
    (r'Project IRR is', ["What is the project internal rate of return (IRR)?", "Give the unlevered IRR.", "What is the IRR before debt?"]),
    (r'Pre-tax LCOE', ["What does each unit of electricity cost to produce?", "What tariff makes the NPV zero?", "Give the levelised cost of energy."]),
    (r'The project draws', ["How much borrowing does the project need?", "What is the debt coverage ratio?", "What is the minimum debt service coverage ratio?"]),
    (r'Equity IRR is', ["What do equity investors earn?", "Give the levered return.", "What is the IRR on equity?"]),
    (r'highest modeled sunlight', ["Which month is sunniest?", "When is irradiation at its peak?", "What is the best solar month?"]),
    (r'The lowest is', ["Which month receives the least sunlight?", "When is irradiation weakest?", "What is the worst solar month?"]),
    (r'Rolling-origin Ridge skill', ["What is the Ridge validation skill score?", "Does the ML model beat the baseline?", "What skill do the validation models show?"]),
    (r'At Charanka', ["How well does the model match the real plant?", "What is the error against measured generation?", "How close is the model to Charanka output?"]),
]
EXTRA = [
    ['How many MWh does this plant generate at P50?', 'What annual generation represents a typical weather year?', 'What is the median annual generation for my plant?'],
    ['What is the project worth in P50 NPV terms?', 'Is the base case financially viable?', 'Report the P50 net present value in rupees crore.'],
    ['How long does simple payback take?', 'How quickly can I recoup the upfront investment?', 'Give the payback time in years.'],
    ['What is the P90 yield in MWh?', 'Give the weather-only P90 estimates.', 'How much energy does P90 imply?'],
    ['Which percentiles define the P50 and P90 cases?', 'How is weather variability reflected in P90?', 'How are historical weather years used for P50?'],
    ['Give the total capex in crore.', 'What upfront capex is needed for this site?', 'How much capital does the plant require upfront?'],
    ['Show the project IRR percentage.', 'What IRR does the plant achieve before borrowing?', 'What is the unlevered project IRR?'],
    ['How high is the NPV breakeven tariff?', 'What is the LCOE per kWh?', 'Give the cost per unit and breakeven price.'],
    ['What is the debt amount in crore?', 'How low does DSCR get?', 'How much debt is drawn at the start?'],
    ['How high is the equity IRR?', 'Which IRR applies to equity holders?', 'What return on equity does the model report?'],
    ['When is sunlight strongest?', 'Which month has peak modeled sunlight?', 'Which solar month has the most irradiation?'],
    ['Which month gets the lowest modeled sunlight?', 'When is solar irradiation weakest?', 'Which solar month gets the least energy?'],
    ['Compare Ridge and gradient boosting skill.', 'Report the spatial and temporal skill scores.', 'What are the validation skill percentages?'],
    ['What holdout MAE did Charanka show?', 'How did calibration affect Charanka error?', 'Compare calibrated and uncalibrated MAE at Charanka.'],
]

# Each documentation question targets the sentence that actually answers it.
DOC_Q = [
    ('Weather archive', 'bundled NASA POWER', ['What period does the bundled weather archive span?', 'Which monthly variables are available from NASA POWER?']),
    ('Weather archive', 'nearby plots', ['Why can two nearby plots have identical weather?', 'Can plots use the same gridded weather data?']),
    ('ML validation', 'Rolling-origin validation', ['What baseline does rolling-origin validation use?', 'How is Ridge validated against the monthly mean?']),
    ('ML validation', 'Spatial-block validation', ['What is the baseline for spatial-block validation?', 'How is gradient boosting compared with inverse-distance climatology?']),
    ('ML validation', 'physical equations', ['Does project yield use archived weather?', 'What inputs drive the physical project yield model?']),
    ('Energy calculation', 'south-facing', ['Which direction does the fixed array face?', 'How is fixed array tilt chosen by default?']),
    ('Energy calculation', 'Plane-of-array', ['Which radiation components make up plane-of-array radiation?', 'How is ground-reflected radiation included?']),
    ('Energy calculation', 'silicon temperature', ['Does the performance ratio include silicon heating?', 'What temperatures affect the silicon temperature factor?']),
    ('Investment model', 'discounts future', ['How does NPV account for grid connection costs?', 'Which cash flows are discounted for net present value?']),
    ('Investment model', 'positive NPV', ['How should I interpret a positive NPV?', 'What does positive NPV tell me about the discount rate?']),
    ('Investment model', 'Payback measures', ['Does payback use discounted cash flows?', 'How is simple payback defined here?']),
    ('Cash-flow assumptions', 'Revenue equals', ['How does tariff affect revenue?', 'Which energy figure is used to calculate revenue?']),
    ('Cash-flow assumptions', 'curtailment', ['How are curtailment and availability applied?', 'Is module degradation applied separately?']),
    ('Cash-flow assumptions', 'Upfront capex includes', ['Which items are included in upfront capex?', 'Does capex cover land and grid evacuation?']),
    ('Cash-flow assumptions', 'Operating cash flows', ['How is inverter replacement reflected in operating cash flow?', 'Where does simplified cash tax enter the model?']),
    ('Cash-flow assumptions', 'loan schedule', ['What schedule drives equity returns?', 'How is the loan schedule used for debt service?']),
    ('Terrain and land', 'samples ground', ['How far from the site is terrain elevation sampled?', 'What method estimates slope from elevation samples?']),
    ('Terrain and land', 'cannot resolve', ['Can the terrain check detect shading?', 'Does the terrain check verify plot boundaries or grid availability?']),
    ('Study revisions', 'Compare only', ['How should I compare revised project allocations?', 'What makes two study allocations comparable?']),
    ('Study revisions', 'shared-upgrade', ['Does a higher shared-upgrade total prove my allocation increased?', 'Can I infer my project allocation from a shared-upgrade total alone?']),
    ('Study revisions', 'Draft estimates', ['How are draft estimates handled?', 'What happens when a study estimate is draft?']),
    ('Study revisions', 'approved memo', ['Which memo defines the study decision threshold?', 'How is the threshold for revised studies set?']),
]
OUT_OF_SCOPE = ["Which company supplies the modules?", "What will the tariff be next year?", "Who owns the land at this site?", "What is the weather forecast for tomorrow here?"]
REFUSALS = ["The supplied evidence does not state this. [1]", "The evidence provided does not give this figure. [1]", "I cannot answer this from the supplied evidence. [1]"]

def scenario(rng, place):
    _, _, lat, lon, _ = place
    return dict(lat=round(lat, 3), lon=round(lon, 3), mw=rng.choice([0.5, 1, 2, 5, 10, 20, 50]),
                price=round(rng.uniform(2.2, 5.0), 2), cost=round(rng.uniform(2.8, 4.6), 2),
                connection=round(rng.uniform(0, .8), 2), opex=round(rng.uniform(3, 8), 1),
                rate=round(rng.uniform(6, 12), 1), life=rng.choice([20, 25, 30]), delay=rng.choice([0, 1, 2, 3]),
                pr=rng.choice([72, 75, 78, 80, 82]), debt_share=rng.choice([0, 0, 40, 50, 60, 70]),
                debt_rate=round(rng.uniform(7, 11), 1), debt_years=rng.choice([8, 10, 12, 15]),
                initial_degradation=1, annual_degradation=.4)

def find_answer(ev, pattern, title=None):
    for i, d in enumerate(ev):
        if title is not None and d['title'] != title:
            continue
        hit = [s for s in sentences(d['passage']) if pattern is None or re.search(pattern, s)]
        if hit:
            return hit[0] + f' [{i + 1}]'
    return None

def make_row(q, v, rng, keep_miss=.4, pattern=None, title=None, refuse_only=False):
    ev = reply(q, v, '')['sources']
    if not ev or norm(q) in HELD_OUT:
        return None
    answer = None if refuse_only else find_answer(ev, pattern, title)
    if not answer and not refuse_only and rng.random() >= keep_miss:
        return None   # retrieval misses are mostly a retrieval problem; keep few
    kind = 'answer' if answer else 'refusal'
    answer = answer or rng.choice(REFUSALS)
    if not supported(answer, [(d['title'], d['url'], d['passage']) for d in ev]):
        raise ValueError(f'Unsupported target for {q}')
    messages = evidence_messages(q, [d['passage'] for d in ev]) + [{'role': 'assistant', 'content': answer}]
    return dict(messages=messages, kind=kind)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scenarios', type=int, default=300)
    ap.add_argument('--per-scenario', type=int, default=14)
    ap.add_argument('--out', default='train_data')
    ap.add_argument('--seed', type=int, default=7)
    ap.add_argument('--keep-miss', type=float, default=.4, help='share of retrieval-miss refusals to keep')
    args = ap.parse_args()
    os.environ['SOLAR_LLM_URL'] = ''
    rng = random.Random(args.seed)
    places = json.loads((ROOT / 'data' / 'cities.json').read_text(encoding='utf-8'))
    locations = {(round(p[2], 3), round(p[3], 3)): p for p in places
                 if 6 <= p[2] <= 38 and 67 <= p[3] <= 98}
    if not 1 <= args.scenarios <= len(locations):
        ap.error(f'Choose between 1 and {len(locations)} scenarios')
    sites = rng.sample(list(locations.values()), args.scenarios)
    pairs = [(pattern, q) for (pattern, questions), extra in zip(METRICS, EXTRA, strict=True)
             for q in questions + extra]
    if not 0 <= args.keep_miss <= 1 or not 1 <= args.per_scenario <= len(pairs):
        ap.error('Invalid sampling parameters')
    rows = {'train': [], 'val': [], 'test': []}
    seen, stats = set(), dict(answer=0, refusal=0, dropped=0)
    for n in range(args.scenarios):
        split = 'test' if n % 10 == 0 else 'val' if n % 10 == 1 else 'train'
        v = scenario(rng, sites[n])
        jobs = [dict(q=q, pattern=p) for p, q in rng.sample(pairs, args.per_scenario)]
        for title, pattern, questions in rng.sample(DOC_Q, 2):
            jobs.append(dict(q=rng.choice(questions), title=title, pattern=pattern))
        jobs.append(dict(q=rng.choice(OUT_OF_SCOPE), refuse_only=True))
        for job in jobs:
            item = make_row(v=v, rng=rng, keep_miss=args.keep_miss, **job)
            key = json.dumps(item['messages'][:-1]) if item else None
            if not item or key in seen:
                stats['dropped'] += 1
                continue
            seen.add(key)
            stats[item['kind']] += 1
            rows[split].append(item)
    os.makedirs(args.out, exist_ok=True)
    for split, items in rows.items():
        with open(os.path.join(args.out, f'{split}.jsonl'), 'w', encoding='utf-8') as f:
            f.writelines(json.dumps(i, ensure_ascii=False) + '\n' for i in items)
    print({k: len(v) for k, v in rows.items()}, stats)

if __name__ == '__main__':
    main()