#!/bin/zsh
set -eu
cd "${0:A:h}"
d=$(mktemp -d)
c++ -O3 -std=c++17 replay.cpp -o "$d/model"
"$d/model" > "$d/data.json"
python3 - "$d/data.json" <<'PY'
import sys,json,pathlib,gzip,base64
p=pathlib.Path
b=p(sys.argv[1]).read_bytes()
for i,frames in enumerate(json.loads(b)):
 for a,n,l,t,boxes,ring in frames:
  assert sum(q+o+ds.count(1) for q,o,*ds in boxes)+len(ring)==(48 if i==2 else 12)
 print(i,len(frames),frames[0][:4],frames[-1][:4])
p('../SimVitro.html').write_text(p('index.in').read_text().replace('DATAHERE',base64.b64encode(gzip.compress(b)).decode()))
PY
