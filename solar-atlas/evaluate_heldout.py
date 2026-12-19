"""Score frozen evidence packets directly without retrieval or fallback."""
import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from server import supported, evidence_messages


def generate(messages):
    endpoint = os.getenv('SOLAR_LLM_URL', 'http://127.0.0.1:8091/v1/chat/completions')
    payload = dict(model=os.getenv('SOLAR_MODEL', 'surya-evidence'), messages=messages,
                   temperature=0, max_tokens=230, chat_template_kwargs={'enable_thinking': False})
    request = Request(endpoint, json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    with urlopen(request, timeout=90) as response:
        return json.load(response)['choices'][0]


def score(row):
    if 'messages' in row:
        messages = row['messages'][:-1]
        reference = row['messages'][-1]['content']
    else:
        messages = evidence_messages(row['question'], row['evidence'])
        reference = row['reference']
    packet = json.loads(messages[1]['content'])
    choice = generate(messages)
    message = choice['message']
    answer = (message.get('content') or '').strip()
    complete = (choice['finish_reason'] == 'stop' and not message.get('reasoning_content')
                and not message.get('reasoning') and '<think>' not in answer.lower()
                and '</think>' not in answer.lower())
    guard = complete and supported(answer, [('', '', p) for p in packet['evidence']])
    return dict(kind=row['kind'], answer=answer, guard=guard, exact=complete and answer == reference.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset', type=Path)
    args = parser.parse_args()
    for index, line in enumerate(args.dataset.read_text(encoding='utf-8').splitlines(), 1):
        print(json.dumps(dict(index=index, **score(json.loads(line)))), flush=True)


if __name__ == '__main__':
    main()
