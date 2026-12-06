#!/usr/bin/env python3
"""Verify stopped-image installation does not perform CP/M migration."""
import argparse,fcntl,hashlib,json,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import install_rcpm
from migration43 import Fixture

def check(a):
    a.output.mkdir(parents=True,exist_ok=False)
    f=Fixture(a,'fixture')
    shutil.copyfile(a.instance/'disks/drivea.dsk',f.root/'disks/drivea.dsk')
    before={n:f.get(n) for n in ('USERS.CCC','CALLERS.CCC','SUBJECTS.CCC','READPOS.CCC','PERSONAL.MSG')}
    with (f.root/'.console.lock').open('a+b') as lease:
        fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:install_rcpm.update(f.root,a.board,a.tools)
        except SystemExit as e:assert 'running' in str(e)
        else:raise AssertionError('Running installation was not refused')
    journal=f.root/'RBBS43-UPGRADE.json';journal.write_text('{"status":"prepared"}\n')
    try:install_rcpm.update(f.root,a.board,a.tools)
    except ValueError as e:assert 'Unfinished host upgrade' in str(e)
    else:raise AssertionError('Incomplete host upgrade was not refused')
    journal.unlink()
    install_rcpm.update(f.root,a.board,a.tools)
    assert before=={n:f.get(n) for n in before}
    receipt=json.loads(journal.read_text());assert receipt['status']=='installed'
    for drive in 'ai':assert (Path(receipt['backup'])/f'drive{drive}.dsk').stat().st_mode&0o777==0o600
    for n,source in [('RBUTIL41.COM','UTIL.COM'),('RBMIGR.COM','MIGRATE.COM')]:
        assert f.get(n,13)==(a.board/source).read_bytes()
    installed=f.root/'installed-board'
    f.tool('cpmcp','-f','ibm-3740',f.root/'disks/drivea.dsk','15:RBBS41.COM',installed)
    assert installed.read_bytes()==(a.board/'RBBS4.COM').read_bytes()
    # A plain offline boot avoids the fixture launcher profile for this CP/M-only assertion.
    shutil.copyfile(a.stock/'cpmsim/disks/library/cpm3-1.dsk',f.root/'disks/drivea.dsk')
    f.tool('cpmrm','-f','ibm-3740',f.root/'disks/drivea.dsk','0:PROFILE.SUB')
    assert b'Migration required' in f.run(program='RBBS41')
    assert before=={n:f.get(n) for n in before}
    assert b'Migration complete' in f.run(answer='Y')
    assert f.get('USERS.CCC')==before['USERS.CCC'] and f.get('PERSONAL.MSG')==before['PERSONAL.MSG']
    report={'live_console_lock_refused':True,'unfinished_host_upgrade_refused':True,
            'all_three_executables_installed_and_read_back':True,'private_full_image_backups':True,
            'host_install_preserves_legacy_accounts_messages_and_formats':True,
            'migration_requires_subsequent_explicit_cp_m_command':True}
    (a.output/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('stock','runtime','tools','board','instance','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();check(argparse.Namespace(**{k:v.resolve() for k,v in vars(a).items()}))
