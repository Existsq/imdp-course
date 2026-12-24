"""Проверка двух полных линий на независимых потоках и аналитический тест транспортировки."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse, csv, shutil, subprocess, tempfile
from study import HERE, run, save

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE/'results')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args();out=args.out;out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(args.workers) as pool:
        exe=Path(tmp)/'medlab'
        subprocess.run([shutil.which('clang++') or shutil.which('g++') or 'c++','-std=c++17','-O3',HERE/'medlab.cpp','-o',exe],check=True)
        subprocess.run([exe,'--check'],check=True)
        with (out/'isolated.csv').open('w') as stream:
            subprocess.run([exe,'--control'],stdout=stream,check=True)
        choices=[('11122',24),('11222',24),('11223',12),('11223',16),('11223',20),
                 ('11223',24),('12222',20),('22222',28),('22223',32)]
        choices.extend((c,h) for c in ('11233','12323','12333','22333','23333','33333') for h in (16,20,24,28,32))
        conditions=[(c,h,.01,1.) for c,h in choices]
        for c,h in [('11223',20),('11223',24),('22223',32)]:
            conditions.extend([(c,h,.03,1.),(c,h,.01,1.10)])
        def trial(job):
            c,h,q,load,j=job
            lines=[run(exe,c,h,970400+1000*line+j,7,3,q,load/2) for line in (0,1)]
            n=sum(r['n'] for r in lines)
            late=sum(r['late'] for r in lines)
            return dict(config=c,holders=h,reject=q,load=load,rep=j+1,n=int(n),late=int(late),
                        ontime=100*(1-late/n),mean=sum(r['mean']*r['n'] for r in lines)/n,
                        worst=max(r['maximum'] for r in lines))
        rows=list(pool.map(trial,[(c,h,q,f,i) for c,h,q,f in conditions for i in range(30)]))
        save(out/'two_lines.csv',rows)
        a=[run(exe,'23333',48,880400+i,7,3,.01,1.) for i in range(30)]
        save(out/'one_alternative.csv',a)
        def boundary(job):
            flow,j=job
            return run(exe,'33333',48,880400+j,7,3,.01,flow)
        capacity=list(pool.map(boundary,[(flow,j) for flow in (.45,.50,.55,.60,.65,.70,.75,.80,.85) for j in range(30)]))
        save(out/'capacity.csv',capacity)

if __name__=='__main__':main()
