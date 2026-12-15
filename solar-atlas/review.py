"""Compare two revision CSV records at a confirmed project allocation."""
import csv,io,math
HEADERS=['project_id','scope','unit','basis','version','status','amount']
def study(text,project):
    reader=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    if not reader.fieldnames or any(k not in reader.fieldnames for k in HEADERS):
        raise ValueError('Use the study template headers: '+', '.join(HEADERS))
    matches=[(reader.line_num,r) for r in reader if r['project_id'].strip()==project]
    if len(matches)!=1:raise ValueError('Each study needs exactly one matching project allocation row.')
    line,r=matches[0]
    if r['scope'].strip()!='project allocation' or r['unit'].strip()!='INR crore':
        raise ValueError('The records must describe project allocation in INR crore.')
    if not r['version'].strip() or not r['basis'].strip():raise ValueError('Missing version or cost basis.')
    if r['status'].strip().lower() not in ('draft','final'):raise ValueError('Status must be draft or final.')
    n=float(r['amount'])
    if not math.isfinite(n) or n<0:raise ValueError('Invalid allocation.')
    return line,r,n
def review(v):
    project=str(v['project']).strip()
    if not project:raise ValueError('Enter a project ID.')
    ai,a,old=study(v['original'],project);bi,b,new=study(v['revision'],project)
    if a['basis'].strip()!=b['basis'].strip() or a['version']==b['version']:raise ValueError('Cost basis differs or the versions are identical.')
    return dict(old=old,new=new,source=f"{project}, {a['basis']}. Original {a['version']} ({a['status']}), CSV row {ai}, column amount: ₹{old:g} crore. Revised {b['version']} ({b['status']}), CSV row {bi}, column amount: ₹{new:g} crore.")
