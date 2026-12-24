"""Уточнение конфигурации параллельных линий и независимое подтверждение."""
import argparse, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from study import HERE,run,save

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE/'results')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args();out=args.out;out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(args.workers) as pool:
        exe=Path(tmp)/'medlab'
        subprocess.run([shutil.which('clang++') or shutil.which('g++') or 'c++','-std=c++17','-O3',HERE/'medlab.cpp','-o',exe],check=True)
        def trial(job):
            c,h,q,load,j,base=job
            lines=[run(exe,c,h,base+1000*line+j,7,3,q,load/2) for line in (0,1)]
            n=sum(r['n'] for r in lines);late=sum(r['late'] for r in lines)
            return dict(config=c,holders=h,reject=q,load=load,rep=j+1,seed_base=base,n=int(n),late=int(late),
                        mean=sum(r['mean']*r['n'] for r in lines)/n,worst=max(r['maximum'] for r in lines))
        # Сокращаем ресурсы по одному направлению за раз около работоспособных решений.
        configs=['22122','22123','22222','22223','22232','22233','22322','22323','22332','22333','21223','21233']
        coarse=[(c,h,.01,1.,j,970400) for c in configs for h in (12,14,16,20,24) for j in range(12)]
        first=list(pool.map(trial,coarse));save(out/'refine.csv',first)
        viable={r['config'] for r in first if not any(t['late'] for t in first if t['config']==r['config'] and t['holders']==r['holders'])}
        if not viable:raise RuntimeError('No feasible candidate')
        shortlist=[(c,h,.01,1.,j,970400) for c in sorted(viable) for h in range(9,17) for j in range(30)]
        refined=list(pool.map(trial,shortlist));save(out/'shortlist.csv',refined)
        keys={(r['config'],r['holders']) for r in refined}
        feasible=[k for k in keys if not any(r['late'] for r in refined if (r['config'],r['holders'])==k)]
        chosen=min(feasible,key=lambda k:(sum(map(int,k[0])),k[1],k[0]))
        targets=set([chosen,('22333',16)])
        audit=[(c,h,q,f,j,1100400) for c,h in sorted(targets) for q,f in [(.01,1.),(.03,1.),(.01,1.1)] for j in range(30)]
        final=list(pool.map(trial,audit));save(out/'holdout.csv',final)
        for c,h in sorted(targets):
            run(exe,c,h,1100400,7,3,.01,.5,out/f'trace_final_{c}_{h}.csv')
        print('Кандидат:',chosen,flush=True)
if __name__=='__main__':main()
