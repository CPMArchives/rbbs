#!/usr/bin/env python3
"""Package a data-free RBBS release; refuse stale source/binary combinations."""
import argparse,hashlib,json,zipfile
from pathlib import Path

def package(board,output):
    root=Path(__file__).resolve().parent
    manifest=json.loads((board/'BUILD.json').read_text())
    for name,digest in manifest['source'].items():
        if hashlib.sha256((root/'src'/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Source differs from build: '+name)
    for name,digest in manifest['outputs'].items():
        if hashlib.sha256((board/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Binary differs from build: '+name)
    if output.exists():raise ValueError('Output already exists')
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        for pattern in ('*.md','*.py','src/*','historical/*','tests/*.py','tests/evidence/**/*.json','ci/*.py','.github/workflows/*.yml'):
            for f in sorted(root.glob(pattern)):
                if f.is_file():z.write(f,f.relative_to(root))
        for source,name in ((root/'build/local-final/result.json','qualification/local.json'),(root/'build/migration-final/result.json','qualification/migration.json'),(board/'compile.log','qualification/compile.log')):
            if source.is_file():z.write(source,name)
        for name in ('RBBS4.COM','UTIL.COM','MIGRATE.COM','BUILD.json'):z.write(board/name,name)
        for name in ('HELP.CCC','MSGHELP.CCC','SELHELP.CCC'):
            z.write(board/'configured'/name,'configured/'+name)
    digest=hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(output.suffix+'.sha256').write_text(digest+'  '+output.name+'\n')
    print(output)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--board',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();package(a.board.resolve(),a.output.resolve())
