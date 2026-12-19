"""Audit split overlap and summarize saved generations without model access."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def normalize(text):
    return ' '.join(re.findall(r'\w+', text.casefold()))


def summarize(inputs, outputs):
    if len(outputs) != len(inputs):
        raise ValueError('Incomplete evaluation')
    for i, (source, result) in enumerate(zip(inputs, outputs), 1):
        ref = source['reference'] if 'reference' in source else source['messages'][-1]['content']
        if result['index'] != i or result['kind'] != source['kind']:
            raise ValueError(f'Misaligned output on line {i}')
        if result['exact'] and result['answer'] != ref.strip():
            raise ValueError(f'Wrong reference on line {i}')
    for kind in ('all', 'answer', 'refusal'):
        group = [r for r in outputs if kind == 'all' or r['kind'] == kind]
        print(kind, len(group), 'guard', sum(r['guard'] for r in group),
              'exact', sum(r['exact'] for r in group))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', nargs='?', type=Path, default=ROOT)
    results = parser.parse_args().results
    splits = {s: rows(ROOT.parent / 'train_data' / f'{s}.jsonl') for s in ('train', 'val', 'test')}
    packets = {s: [json.loads(r['messages'][1]['content']) for r in data] for s, data in splits.items()}
    questions = {s: {r['question'] for r in data} for s, data in packets.items()}
    seen = set.union(*questions.values())
    print('Distinct questions', len(seen))
    for s, qs in questions.items():
        repeated = sum(r['question'] in questions['train'] for r in packets[s])
        print(s, len(qs), 'distinct, shared with train', len(qs & questions['train']), 'rows shared', repeated)
    novel = rows(ROOT / 'novel.jsonl')
    new_questions = {normalize(r['question']) for r in novel}
    old_passages = {normalize(p) for data in packets.values() for r in data for p in r['evidence']}
    if len(new_questions) != len(novel) or new_questions & {normalize(q) for q in seen}:
        raise ValueError('Repeated challenge question')
    if any(normalize(p) in old_passages for r in novel for p in r['evidence']):
        raise ValueError('Repeated challenge passage')
    public = rows(results / 'public.jsonl')
    if len(public) != 31 or public[-1]['count'] != 30:
        raise ValueError('Incomplete public benchmark')
    if new_questions & {normalize(r['question']) for r in public[:-1]}:
        raise ValueError('Repeated public benchmark question')
    print('Original test')
    test = rows(results / 'test.jsonl')
    summarize(splits['test'], test)
    unseen = [r for p, r in zip(packets['test'], test) if p['question'] not in questions['train']]
    print('Unseen wording', len(unseen), 'exact', sum(r['exact'] for r in unseen))
    print('Novel packets')
    summarize(novel, rows(results / 'novel-results.jsonl'))
    print('Public application benchmark', public[-1])
