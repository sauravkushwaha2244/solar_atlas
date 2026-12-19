"""Create separate review sheets or score completed sheets. Keep the folder outside Git."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean

FIELDS = ['correct', 'complete', 'cited', 'explicit_unavailable_if_needed']
HEAD = ['id','kind','question','evidence','reference','answer',*FIELDS,'notes']


def interval(k,n):
    z=1.95996398454
    p=k/n
    center=(p+z*z/(2*n))/(1+z*z/n)
    margin=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return center-margin,center+margin


def ratings(path, records):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=len(records):
        raise ValueError('Review count mismatch')
    scores=[]
    for row,record in zip(rows,records):
        if [row[k] for k in HEAD[:6]]!=list(map(str,record)):
            raise ValueError('Case data or order changed')
        if any(row[k] not in ('0','1') for k in FIELDS):
            raise ValueError('Complete every criterion with 0 or 1')
        scores.append(all(row[k]=='1' for k in FIELDS))
    return scores


def main(folder,score):
    def read(name):
        return [json.loads(line) for line in (folder/name).read_text(encoding='utf8').splitlines()]
    questions,answers=read('questions.jsonl'),read('answers.jsonl')
    if len(questions)!=100 or len(answers)!=100:
        raise ValueError('Expected 100 paired cases')
    records=[]
    for i,(q,a) in enumerate(zip(questions,answers),1):
        if i!=a['index'] or q['kind']!=a['kind']:
            raise ValueError('Mismatched case')
        passages=' '.join(f'[{j}] {p}' for j,p in enumerate(q['evidence'],1))
        records.append([i,q['kind'],q['question'],passages,q['reference'],a['answer']])
    files=[folder/f'reviewer-{x}.csv' for x in 'AB']
    if not score:
        for path in files:
            with path.open('x',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f)
                w.writerow(HEAD)
                w.writerows(row+['']*5 for row in records)
        return
    a,b=[ratings(path,records) for path in files]
    for name,values in [('A',a),('B',b),('Both accept',[x and y for x,y in zip(a,b)])]:
        print(name,mean(values),'95% Wilson',interval(sum(values),len(values)))
    observed=mean(x==y for x,y in zip(a,b))
    expected=mean(a)*mean(b)+(1-mean(a))*(1-mean(b))
    print('Agreement',observed,'Cohen kappa',(observed-expected)/(1-expected) if expected!=1 else 'undefined')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--score',action='store_true')
    args=parser.parse_args()
    main(args.folder,args.score)
