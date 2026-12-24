"""Полный план сравнения. Python 3.10+ и компилятор C++17."""
import argparse, csv, itertools, shutil, statistics, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE=Path(__file__).resolve().parent
FIELDS='config holders seed warm days reject demand n late ontime mean p95 p99 maximum preload denied peak_n peak_late queue_max'.split()

def save(path,rows):
    with path.open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def run(exe,cfg,holders,seed,warm,days,reject,demand,trace=None):
    args=[exe,cfg,holders,seed,warm,days,reject,demand]
    if trace is not None:args.append(trace)
    raw=subprocess.check_output([str(x) for x in args],text=True)
    row=dict(zip(FIELDS,raw.strip().split(',')))
    return {k:(v if k=='config' else float(v)) for k,v in row.items()}

def summaries(rows):
    groups={}
    for r in rows:
        key=(r['config'],int(r['holders']),r['reject'],r['demand'],int(r['warm']),int(r['days']))
        groups.setdefault(key,[]).append(r)
    result=[]
    for key,sample in groups.items():
        rec=dict(zip(('config','holders','reject','demand','warm','days'),key))
        rec['testers']=sum(map(int,key[0]))
        rec['replications']=len(sample)
        for k in ('ontime','mean','p95','p99','maximum','preload','denied','queue_max'):
            rec[k]=statistics.mean(r[k] for r in sample)
        vals=[r['ontime'] for r in sample]
        half={6:2.571,30:2.045}[len(sample)]*statistics.stdev(vals)/len(vals)**.5
        rec.update(low=rec['ontime']-half,high=rec['ontime']+half,total_n=sum(int(r['n']) for r in sample),
                   total_late=sum(int(r['late']) for r in sample),worst=max(r['maximum'] for r in sample),
                   peak_ontime=100*(1-sum(r['peak_late'] for r in sample)/sum(r['peak_n'] for r in sample)))
        result.append(rec)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE/'results')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--compiler',default=shutil.which('clang++') or shutil.which('g++') or 'c++')
    args=parser.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=args.workers) as pool:
        exe=Path(tmp)/'medlab'
        subprocess.run([args.compiler,'-std=c++17','-O3',str(HERE/'medlab.cpp'),'-o',str(exe)],check=True)
        def batch(tasks):
            return list(pool.map(lambda p:run(exe,*p),tasks))
        configs=[''.join(map(str,p))+'33' for p in itertools.product((1,2,3),(2,3),(2,3))]
        one=[(c,h,760400+i,3,1,.01,1.) for c in configs for h in range(15,49) for i in range(6)]
        a=batch(one);save(out/'screen_one.csv',a);sa=summaries(a);save(out/'screen_one_summary.csv',sa)
        winner=max(sa,key=lambda r:(r['ontime'],-r['testers'],-r['holders']))
        dual=['11122','11222','12122','12222','11223','12223','22222','22223','22233']
        two=[(c,h,760400+i,3,1,.01,.5) for c in dual for h in range(10,33) for i in range(6)]
        b=batch(two);save(out/'screen_half.csv',b);sb=summaries(b);save(out/'screen_half_summary.csv',sb)
        no_late=[r for r in sb if r['total_late']==0]
        finalist=min(no_late,key=lambda r:(r['testers'],r['holders'])) if no_late else max(sb,key=lambda r:r['ontime'])
        selected={(winner['config'],winner['holders'],7,3,.01,1.),(finalist['config'],finalist['holders'],7,3,.01,.5),
                  ('33333',48,7,3,.01,1.),('22222',28,7,3,.01,.5),('22223',32,7,3,.01,.5)}
        for w,q,flow in [(1,.01,1.),(14,.01,1.),(7,0.,1.),(7,.03,1.),(7,.01,.9),(7,.01,1.1)]:
            selected.add((winner['config'],winner['holders'],w,3,q,flow))
        for q,flow in [(0,.5),(.03,.5),(.01,.55)]:
            selected.add(('22223',32,7,3,q,flow))
        tasks=[(c,h,880400+i,w,m,q,f) for c,h,w,m,q,f in sorted(selected) for i in range(30)]
        final=batch(tasks);save(out/'validation.csv',final);save(out/'validation_summary.csv',summaries(final))
        for key,row in [('one',winner),('half',finalist)]:
            run(exe,row['config'],row['holders'],880400,7,3,.01,row['demand'],out/f'trace_{key}.csv')
        print('Одна линия:',winner['config'],winner['holders'],winner['ontime'])
        print('Половина потока:',finalist['config'],finalist['holders'],finalist['ontime'])

if __name__=='__main__':main()
