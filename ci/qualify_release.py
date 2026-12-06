#!/usr/bin/env python3
"""Rebuild and qualify the release on a Linux x64 GitHub-hosted runner."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'build/ci'
RUNTIME_URL='https://github.com/CPMArchives/rcpm-cpmsim/releases/download/v1.2.1/rcpm-v1.2.1-linux-x64.tar.gz'
RUNTIME_SHA='af838b12f99e03b85cb0748dab55ea8b70c0f267a53fe6c2d0e2fe296655cb85'
COMPILER_URL='https://www.bdsoft.com/dist/bdsc-all.zip'
COMPILER_SHA='bf5ab207081acb50729471fd29bf40ee63b3800e7617144e358e7533da558c0c'


def run(*args):
    subprocess.run(list(map(str,args)),cwd=ROOT,check=True)


def download(url,path,digest):
    run('curl','--fail','--location','--retry','3','--output',path,url)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('Input checksum mismatch: '+path.name)


def main():
    WORK.mkdir(parents=True,exist_ok=False)
    archive=WORK/'runtime.tar.gz';compiler=WORK/'bdsc-all.zip'
    download(RUNTIME_URL,archive,RUNTIME_SHA)
    download(COMPILER_URL,compiler,COMPILER_SHA)
    extracted=WORK/'runtime-source';extracted.mkdir()
    with tarfile.open(archive,'r:gz') as stream:
        stream.extractall(extracted,filter='data')
    instance=extracted/'RCPM-linux-x64'
    tools=instance/'runtime';runtime=tools/'cpmsim'
    stock=instance/'source/upstream/z80pack'
    assert (stock/'cpmsim/disks/library/cpm3-1.dsk').is_file()
    os.environ['DISKDEFS']=str(tools/'diskdefs')
    # The public runtime package has uninitialized release accounts, not live users.
    users=WORK/'release-users.bin'
    run(tools/'cpmcp','-f','z80pack-hd',instance/'disks/drivei.dsk','15:USERS.CCC',users)
    raw=users.read_bytes();assert raw[128:134]==b'SYSOP\0'
    password=raw[128+37:128+44].split(b'\0')[0].decode('ascii')
    assert 0<len(password)<=6
    (instance/'TEST-CREDENTIALS.json').write_text(json.dumps({'sysop_name':'SYSOP','sysop_password':password})+'\n')
    for drive,geometry,size in [('j','z80pack-hd',4177920),('p','z80pack-hdb',536870912)]:
        disk=instance/f'disks/drive{drive}.dsk'
        if not disk.exists():
            run(tools/'mkfs.cpm','-f',geometry,disk)
            with disk.open('r+b') as stream:stream.truncate(size)
    board=WORK/'candidate'
    common=['--stock',stock,'--runtime',runtime,'--tools',tools]
    run(sys.executable,ROOT/'build.py','--compiler',compiler,*common,'--output',board)
    manifest=json.loads((board/'BUILD.json').read_text())
    expected=json.loads((ROOT/'tests/evidence/binary-hashes.json').read_text())
    assert manifest['outputs']==expected,'Hosted binaries differ from the locally qualified build'
    for script,label in [('qualify.py','local'),('migration43.py','migration')]:
        run(sys.executable,ROOT/'tests'/script,*common,'--board',board,'--output',WORK/label)
    run(sys.executable,ROOT/'tests/install_check.py',*common,'--board',board,'--instance',instance,'--output',WORK/'install')
    run(sys.executable,ROOT/'tests/qualify_remote.py','--stock',stock,'--tools',tools,'--board',board,'--instance',instance,'--output',WORK/'remote')
    results={}
    for label in ('local','migration','install','remote'):
        source=WORK/label/'result.json';data=json.loads(source.read_text())
        assert data and all(value is True for value in data.values()),label
        results[label]=data
        shutil.copyfile(source,ROOT/f'tests/evidence/{label}.json')
    report={'commit':os.environ.get('GITHUB_SHA'),'runtime_input_sha256':RUNTIME_SHA,
            'compiler_input_sha256':COMPILER_SHA,'binary_hashes':manifest['outputs'],
            'memory':manifest['memory'],'results':results}
    (WORK/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)
    run(sys.executable,ROOT/'package.py','--board',board,'--output',ROOT/'build/releases/rbbs-4.3.0.zip')


if __name__=='__main__':main()
