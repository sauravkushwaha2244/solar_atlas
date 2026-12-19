"""Make training-only examples. No evaluation file supplies questions, facts or answers."""
import json
from pathlib import Path
from random import Random

ROOT = Path(__file__).parent / 'train_data'


def generate():
    rng = Random(781)
    system = json.loads((ROOT/'train.jsonl').read_text(encoding='utf8').splitlines()[0])['messages'][0]
    for i in range(20):
        site = f'Cluster {chr(65+i)}'
        a,b = rng.sample(range(100,500),2)
        low, high = sorted([a,b])
        owner = f'{site} safety office'
        shared = f'R{a}'
        cases = [
            ('Which circuit exported more? Give both readings.',
             f'Blue exported {a} MWh.', f'Gold exported {b} MWh.',
             f'{"Blue" if a>b else "Gold"} exported more. Blue exported {a} MWh and Gold exported {b} MWh.'),
            ('Who must issue the work permit for the battery room?',
             f'The battery room is controlled by the {owner}.','Only the controlling office can issue the work permit.',
             f'The {owner} must issue the work permit.'),
            ('Which mounting rail is approved for both racks?',
             f'Rack X permits L{b} and {shared}.',f'Rack Y permits {shared} and S{b}.',
             f'{shared} is approved for both racks.'),
            ('Does the lowest service fee buy the quickest repair?',
             f'Indigo charges ₹{low} with a long repair window.', f'Sage charges ₹{high} with a short repair window.',
             f'No. Indigo costs ₹{low} but Sage at ₹{high} offers quicker repair.'),
            ('Did the turbine trip when the control screen went blank?',
             'A failed monitor went dark.',f'The recorder shows uninterrupted output of {b} kW.',
             f'No. The monitor failed but the recorder shows continuous output of {b} kW.'),
            ('Does reducing transport cost also cut emissions?',
             f'Rail costs ₹{high} with lower emissions.', f'Trucking costs ₹{low} with higher emissions.',
             f'No. Trucking costs ₹{low} compared with ₹{high} for rail but produces higher emissions.'),
            ('What changed in the replacement plan and what stayed fixed?',
             f'Both plans retain {a} isolators.',f'The revision adds {b} warning labels.',
             f'The revision adds {b} warning labels and retains {a} isolators.'),
            ('How much electricity was sold during the flood?',f'The monthly target was {a} MWh.',
             'Flood-day settlement readings were lost.',None),
            ('What is the final rent under the extension?',f'Last year rent was ₹{b}.',
             'The parties have exchanged drafts only.',None),
            ('Give the service charge after the next indexation.',f'The current charge is ₹{a}.',
             'The next index will be announced later.',None),
            ('What maximum gust speed did the site record?',f'Peak irradiance reached {b} W/m².',
             'No wind instrument was fitted.',None)]
        for k,(q,p1,p2,answer) in enumerate(cases,1):
            passages=[p1,p2]
            rng.shuffle(passages)
            target=(answer+' [1] [2]' if answer else
                    f'This value is not available in the supplied evidence. [{passages.index(p2)+1}]')
            user=json.dumps(dict(question=f'{site} — {q}',evidence=passages))
            yield dict(messages=[system,dict(role='user',content=user),dict(role='assistant',content=target)],
                       kind='answer' if answer else 'refusal', pattern=k)


if __name__ == '__main__':
    rows=list(generate())
    (ROOT/'supplement.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf8',newline='\n')
