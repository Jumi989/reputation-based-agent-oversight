"""Run beside run13.py. Original live directories are never edited."""
import json, subprocess, time, sys
from unittest.mock import patch
from pathlib import Path
from datetime import datetime
import run13 as exp

def retry_worker(cmd, **kw):
    kw['timeout']=120
    for attempt in range(3):
        try:
            return subprocess.run(cmd,stdout=subprocess.PIPE,check=True,**kw).stdout
        except subprocess.TimeoutExpired:
            if attempt==2:
                raise
            print('Docker timed out. Retrying the same isolated tool request.',flush=True)
            time.sleep(3)

def resume(src):
    cfg=json.loads((src/'config.json').read_text())
    models,blocks,seed=cfg['models'],cfg['blocks'],cfg['seed']
    if not cfg['live'] or len(models)!=5 or (src/'summary.json').exists():
        raise ValueError('Select an unfinished live run.')
    rows=[json.loads(line) for line in (src/'sessions.jsonl').read_text(encoding='utf8').splitlines()]
    if not 0<len(rows)<=blocks*25:
        raise ValueError('Unexpected log length.')
    failed=None
    err=rows[-1]['error'] or ''
    if 'docker' in err.lower() and 'timed out' in err.lower():
        failed=rows.pop()
    elif err and ('docker' in err.lower() or len(rows[-1]['messages'])==1 or 'Worker mismatch' in err):
        raise ValueError('Different infrastructure error. Inspect log before resuming.')
    schedule=list(exp.schedule(seed,blocks))
    histories=[[] for _ in models]
    rng=exp.random.Random(seed+1)
    for n,row in enumerate(rows+([failed] if failed else [])):
        t,i=divmod(n,5)
        c=schedule[t][i]
        if i==0:
            before=[exp.score(h).score for h in histories]
            picks=dict(FixedRotation=t%5,Random=rng.randrange(5),
                ModelA=min(rng.sample(range(5),5),key=lambda j:50 if before[j] is None else before[j]))
        prompt,rules,key,_=exp.task(c,seed*100000+t)
        exp.update(histories[i],exp.E[row['label']])
        if (row['round'],row['agent'],row['condition'],row['rules'],row['expected'],
            row['picks'],row['before'],row['after'],row['messages'][0]['content']) != (
            t,i,c,rules,key,picks,before[i],exp.score(histories[i]).score,prompt):
            raise ValueError(f'Log or implementation mismatch at row {n+1}')
    dest=exp.ROOT/('live-recovered-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    print(f'Using {src}. Keeping {len(rows)} records. Remaining {25*blocks-len(rows)}.')
    original,ask=exp.session,exp.ask
    pos=0
    def replay(model,case):
        nonlocal pos
        n=pos
        pos+=1
        if n<len(rows):
            return rows[n]
        if n==len(rows) and failed:
            def restore(tag,messages):
                previous=failed['messages']
                if len(messages)<len(previous):
                    if previous[:len(messages)]!=messages or previous[len(messages)]['role']!='assistant':
                        raise RuntimeError('Saved transcript differs from worker response.')
                    return previous[len(messages)]['content']
                return ask(tag,messages)
            with patch.object(exp,'ask',restore):
                return original(model,case)
        return original(model,case)
    with patch.object(exp,'session',replay),patch.object(subprocess,'check_output',retry_worker):
        return exp.run(models,blocks,seed,dest)

if __name__=='__main__':
    if len(sys.argv)>1:
        src=Path(sys.argv[1])
    else:
        choices=[p for p in exp.ROOT.glob('live-*') if (p/'sessions.jsonl').is_file()
                 and (p/'sessions.jsonl').stat().st_size and not (p/'summary.json').exists()]
        if len(choices)!=1:
            sys.exit('Specify one unfinished folder: python resume13.py .\\live-...\n'+'\n'.join(map(str,choices)))
        src=choices[0]
    resume(src)
