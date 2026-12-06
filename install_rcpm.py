#!/usr/bin/env python3
"""Upgrade a stopped RCP/M installation to RBBS 4.3, preserving all board data."""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def update(instance, board, tools):
    manifest=json.loads((board/'BUILD.json').read_text())
    if manifest.get('rbbs_version')!='4.3.0':
        raise ValueError('Expected a maintained RBBS 4.3.0 build')
    if set(manifest['outputs'])!={'RBBS4.COM','UTIL.COM','MIGRATE.COM'}:
        raise ValueError('Expected all three RBBS 4.3 executables')
    for name,digest in manifest['outputs'].items():
        if hashlib.sha256((board/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Build output checksum mismatch: '+name)
    with (instance/'.console.lock').open('a+b') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('The installation is running. Stop it, then run this updater again.')
        prior=instance/'RBBS43-UPGRADE.json'
        if prior.exists() and json.loads(prior.read_text()).get('status')!='installed':
            raise ValueError('Unfinished host upgrade; restore both original images using RBBS43-UPGRADE.json')
        def tool(name,*args):
            return subprocess.run([str(tools/name),*map(str,args)],check=True,capture_output=True,timeout=60).stdout
        with tempfile.TemporaryDirectory(prefix='.rbbs43-upgrade-',dir=instance) as temp:
            stage=Path(temp)
            images={}
            for drive in 'ai':
                images[drive]=stage/f'drive{drive}.dsk'
                shutil.copyfile(instance/f'disks/drive{drive}.dsk',images[drive])
            def read(drive,user,name):
                fmt='ibm-3740' if drive=='a' else 'z80pack-hd'
                dest=stage/'readback'
                dest.unlink(missing_ok=True)
                tool('cpmcp','-f',fmt,images[drive],f'{user}:{name}',dest)
                return dest.read_bytes()
            names=tool('cpmls','-f','z80pack-hd',images['i'],'15:*').decode().split()
            protected=[n for n in names if n.lower().endswith('.msg') or n.lower() in
                       ('users.ccc','callers.ccc','subjects.ccc','readpos.ccc')]
            if not {'users.ccc','callers.ccc','subjects.ccc'}.issubset({n.lower() for n in protected}):
                raise ValueError('Expected an existing RBBS account and forum database')
            before={name:hashlib.sha256(read('i',15,name)).hexdigest() for name in protected}
            replacements=[('a',15,'RBBS41.COM',board/'RBBS4.COM'),
                          ('i',13,'RBUTIL41.COM',board/'UTIL.COM'),
                          ('i',13,'RBMIGR.COM',board/'MIGRATE.COM')]
            replacements += [('i',15,n,board/'configured'/n)
                             for n in ('HELP.CCC','MSGHELP.CCC','SELHELP.CCC')]
            for drive,user,name,source in replacements:
                fmt='ibm-3740' if drive=='a' else 'z80pack-hd'
                tool('cpmrm','-f',fmt,images[drive],f'{user}:{name}')
                tool('cpmcp','-f',fmt,images[drive],source,f'{user}:{name}')
                if read(drive,user,name).rstrip(b'\x1a')!=source.read_bytes().rstrip(b'\x1a'):
                    raise ValueError('Replacement readback mismatch: '+name)
            after={name:hashlib.sha256(read('i',15,name)).hexdigest() for name in protected}
            if before!=after:
                raise ValueError('Account/forum/message data changed; update refused')
            backup=instance/'backups'/datetime.datetime.now().strftime('before-rbbs43-%Y%m%d-%H%M%S')
            backup.mkdir(parents=True,exist_ok=False,mode=0o700)
            for drive in 'ai':
                shutil.copyfile(instance/f'disks/drive{drive}.dsk',backup/f'drive{drive}.dsk')
                (backup/f'drive{drive}.dsk').chmod(0o600)
            journal=instance/'RBBS43-UPGRADE.json'
            receipt={'status':'prepared','rbbs_build':manifest,
                     'account_forum_message_hashes_unchanged':before,'backup':str(backup)}
            journal.write_text(json.dumps(receipt,indent=2)+'\n')
            installed=[]
            try:
                for drive in 'ai':
                    os.replace(images[drive],instance/f'disks/drive{drive}.dsk')
                    installed.append(drive)
            except BaseException:
                for drive in installed:
                    shutil.copyfile(backup/f'drive{drive}.dsk',instance/f'disks/drive{drive}.dsk')
                raise
            receipt['status']='installed'
            journal.write_text(json.dumps(receipt,indent=2)+'\n')
    print('RBBS 4.3 executables staged and installed; all board data is unchanged.')
    print('Before opening the board, explicitly run SYSUTLS:RBMIGR at the private CP/M console.')



if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('instance','board','tools'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    update(a.instance.resolve(),a.board.resolve(),a.tools.resolve())
