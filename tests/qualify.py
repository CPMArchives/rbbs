#!/usr/bin/env python3
"""Qualify RBBS on disposable disk copies; never use a running installation."""
import argparse,json,os,re,shutil,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build import Machine

def qualify(a):
    root=a.output.resolve();root.mkdir(parents=True,exist_ok=False)
    for n in ('disks','conf'): (root/n).mkdir()
    for n in ('server','client'):(root/f'conf/net_{n}.conf').write_text('# Offline qualification\n')
    shutil.copyfile(a.stock/'cpmsim/disks/library/cpm3-1.dsk',root/'disks/drivea.dsk')
    def tool(n,*args):
        return subprocess.run([str(a.tools/n),*map(str,args)],check=True,capture_output=True).stdout
    tool('cpmrm','-f','ibm-3740',root/'disks/drivea.dsk','0:PROFILE.SUB')
    image=root/'disks/drivei.dsk';tool('mkfs.cpm','-f','z80pack-hd',image)
    def put(name,data,user=15):
        f=root/'transfer';f.write_bytes(data)
        tool('cpmrm','-f','z80pack-hd',image,f'{user}:{name}')
        tool('cpmcp','-f','z80pack-hd',image,f,f'{user}:{name}')
    def get(name,user=15):
        f=root/'readback';f.unlink(missing_ok=True)
        tool('cpmcp','-f','z80pack-hd',image,f'{user}:{name}',f)
        return f.read_bytes()
    put('RBBS41.COM',(a.board/'RBBS4.COM').read_bytes(),0)
    put('RBUTIL41.COM',(a.board/'UTIL.COM').read_bytes(),0)
    put('RBMIGR.COM',(a.board/'MIGRATE.COM').read_bytes(),0)
    for f in (a.board/'configured').glob('*.CCC'):
        if f.name!='C.CCC':put(f.name,f.read_bytes())
    def record(fields):
        b=bytearray(b' '*126+b'\r\n')
        for off,value in fields:
            v=str(value).encode()+b'\0';b[off:off+len(v)]=v
        return bytes(b)
    def user(name,status,positions):
        return record([(0,name),(31,status),(33,0),(35,0),(37,'TEST42'),(44,'11/26/26'),(67,'TAIWAN')]+[(97+4*i,f"{v:03d}") for i,v in enumerate(positions)])
    # Legacy accounts contain nonzero, distinct reading positions.
    accounts=record([(0,'MAX REC: 3')])+user('SYSOP','!',[11,22,33,44,55,66,77])+user('REMOVED','#',[1]*7)+user('ALICE','+',[2,3,4,5,6,7,8])
    put('USERS.CCC',accounts)
    put('CALLERS.CCC',record([(0,'MAX CALR: 0 0')]))
    subjects=bytearray(b' '*128);subjects[:3]=b'08\0'
    names=['PERSONAL','GENERAL','CPM','TEST','AREA5','AREA6','AREA7','AREA8']
    for i,n in enumerate(names,1):subjects[i*8:i*8+8]=n.ljust(8).encode()
    put('SUBJECTS.CCC',subjects)
    for n in names:put(n+'.MSG',b'')
    result={};guest=None
    expert=False
    current='SYSOP'
    def boot():
        nonlocal guest
        guest=Machine(root,a.runtime,root/f'local-{len(list(root.glob("local-*.log")))}.log')
        guest.read(b'A>')
    def send(value,marker,key=False):
        for b in value.encode()+ (b'' if key else b'\r'):
            os.write(guest.master,bytes([b]));time.sleep(.002)
        return guest.read(marker,12)
    def login(name='SYSOP',new=False):
        nonlocal expert,current
        expert=False
        current=name
        send('I:RBBS41',b'Enter your name:')
        if new:
            send(name,b'Is the name correct');send('Y',b'Enter your City, State:',True)
            send('TAIWAN',b'Is the name,');send('Y',b'Enter new password',True)
            send('TEST42',b'Enter the new password again:')
            return send('TEST42',b'Command:')
        send(name,b'Password:');return send('TEST42',b'Command:')
    def forum(k):
        listing=send('F',b'Forum number:',not expert)
        return listing,send(k,b'Command:',not expert)
    def post(subject,body,to=''):
        send('E',b'To:',not expert);send(to,b'Subject:');send(subject,b' 1>:')
        send(body,b' 2>:');send('.',b'Choice:');return send('S',b'Command:',not expert)
    def read(number='1'):
        send('R',b'Message Number:',not expert);return send(number,b'Command:')
    def leave():
        if current=='SYSOP':send('C',b'A>',not expert)
        else:
            send('C',b'SKIP leaving a msg for the SYSOP',not expert)
            send('Y',b'A>',not expert)
    try:
        boot()
        blocked=send('I:RBBS41',b'A>');assert b'Migration required' in blocked
        blocked=send('I:RBUTIL41',b'A>');assert b'Migration required' in blocked
        send('I:RBMIGR',b'Convert forum directory and reading positions')
        cancelled=send('N',b'A>',True);assert b'Cancelled' in cancelled
        guest.close();guest=None
        assert get('USERS.CCC')==accounts and get('SUBJECTS.CCC')==subjects
        result['normal_startup_refuses_legacy_and_cancel_leaves_data_unchanged']=True
        boot();send('I:RBMIGR',b'Convert forum directory and reading positions')
        converted=send('Y',b'A>',True);assert b'Migration complete' in converted
        same=send('I:RBMIGR',b'A>');assert b'Already RBBS 4.3' in same
        initial=login();assert b'Last read:        11' in initial,initial
        leave();guest.close();guest=None
        # First save preserves existing legacy data and migrates seven counters.
        migrated=get('READPOS.CCC');assert migrated.startswith(b'RBBS43 READ2\0') and migrated[16:18]==bytes([32,1])
        assert [int.from_bytes(migrated[160+2*i:162+2*i],'little') for i in range(32)]==[11,22,33,44,55,66,77]+[0]*25
        after=get('USERS.CCC');assert after[128:128+44]==accounts[128:128+44]
        assert after[128+97:128+125]==accounts[128+97:128+125]
        result['legacy_accounts_passwords_and_seven_positions_migrate']=True
        boot();send('I:RBUTIL41',b'Choice:')
        send('4',b'Forum number:',True)
        assert b'out of range' in send('H',b'Forum number:',True)
        send('2',b'Choice:',True)
        for n in range(9,34):
            send('5',b'New forum name',True)
            if n==9:
                assert b'already exists' in send('PERSONAL',b'New forum name')
                assert b'Use letters' in send('BAD/NAME',b'New forum name')
            send('AREA'+str(n),b'Choice:')
        bounded=send('5',b'Choice:',True);assert b'Maximum: 32 public forums plus PERSONAL.' in bounded
        for k,name in [(('123456789ABCDEFGHIJKLMNOPQRSTUVWX')[i-1], 'PERSONAL' if i==1 else ('GENERAL' if i==2 else ('CPM' if i==3 else ('TEST' if i==4 else 'AREA'+str(i))))) for i in range(1,34)]:
            send('4',b'Forum number:',True);selected=send(k,b'Choice:',True);assert name.encode() in selected
        send('9',b'A>',True)
        login()
        for k,name in [(('123456789ABCDEFGHIJKLMNOPQRSTUVWX')[i-1], 'PERSONAL' if i==1 else ('GENERAL' if i==2 else ('CPM' if i==3 else ('TEST' if i==4 else 'AREA'+str(i))))) for i in range(1,34)]:
            _,data=forum(k);assert name.encode() in data,data
        listing,_=forum('X')
        screen=listing[listing.index(b'FORUMS -'):].strip().splitlines()
        assert len(screen)<=23 and all(len(line)<=79 for line in screen)
        result['compact_two_column_list_fits_80_by_24']=True
        result['create_and_select_all_33_areas_in_both_executables']=True
        post('HIGH AREA','HIGHEST FORUM CONTENT')
        assert b'HIGHEST FORUM CONTENT' in read()
        _,general=forum('2');assert b'HIGHEST FORUM CONTENT' not in general
        _,highest=forum('X');assert b'Last read:        1' in highest
        # Expert semicolon commands still traverse the one-key forum mapping.
        send('X',b'Command:',True);expert=True
        shortcut=send('F;A',b'Command:');assert b'AREA10 Command:' in shortcut
        shortcut=send('F;X',b'Command:');assert b'AREA33 Command:' in shortcut
        assert b'HIGHEST FORUM CONTENT' in send('R;1',b'Command:')
        send('X',b'Command:');expert=False
        send('F',b'Forum number:',True)
        os.write(guest.master,b'0Z\r\n') # invalid immediate keys ignored
        send('X',b'Command:',True)
        leave();guest.close();guest=None
        directory=get('SUBJECTS.CCC');assert len(directory)==384 and directory[:7]==b'33\0V43\0'
        assert directory[264:272]==b'AREA33  '
        result['directory_version_bounds_exact_width_and_maximum']=True
        result['highest_area_post_read_separation_and_expert_shortcuts']=True
        boot();login();_,highest=forum('X');assert b'Last read:        1' in highest
        # New accounts must not inherit another account's high-area position.
        leave();login('BOB',True);_,highest=forum('X');assert b'Last read:        0' in highest
        assert b'HIGHEST FORUM CONTENT' in read();leave()
        login('ALICE');_,highest=forum('X');assert b'Last read:        0' in highest
        post('RE: HIGH AREA','PUBLIC REPLY IN AREA 33',to='SYSOP')
        assert b'PUBLIC REPLY IN AREA 33' in read('2')
        result['reply_post_at_area_33']=True
        forum('1');post('PRIVATE ALICE','PRIVATE BODY FOR ALICE',to='BOB');leave()
        login('BOB');forum('1');assert b'PRIVATE BODY FOR ALICE' in read();leave()
        login('CAROL',True);forum('1');assert b'PRIVATE BODY FOR ALICE' not in read();leave()
        result['restart_per_user_tracking_new_account_and_private_mail']=True
        # Compact USERS.CCC: ALICE and BOB move record slots but retain own counters.
        send('I:RBUTIL41',b'Choice:');send('7',b'Write deleted records',True)
        send('Y',b'Choice:',True);send('9',b'A>',True)
        login('BOB');_,highest=forum('X');assert b'Last read:        1' in highest;leave()
        login('ALICE');_,highest=forum('X');assert b'Last read:        2' in highest;leave()
        result['account_compaction_preserves_named_tracking']=True
        # Edit early and highest counters using immediate maintenance Y/N prompts.
        send('I:RBUTIL41',b'Choice:');send('6',b'Enter user name:',True)
        send('SYSOP',b'Last msg (File #2)')
        send('Y',b'Enter new value:',True)
        send('12345',b'Last msg (File #2)');send('N',b'Last msg (File #3)',True)
        for i in range(3,33):send('N',f'Last msg (File #{i+1})'.encode(),True)
        send('Y',b'Enter new value:',True)
        send('32768',b'Last msg (File #33)') # reject overflow without changing it
        send('Y',b'Enter new value:',True)
        send('32767',b'Last msg (File #33)');send('N',b'MF stat:',True)
        send('N',b'Password:',True);send('N',b'Choice:',True);send('9',b'A>',True)
        login();_,early=forum('2');assert b'Last read:        12345' in early
        _,high=forum('X');assert b'Last read:        32767' in high
        assert b'No unread messages' in send('N',b'Command:',True);leave()
        result['maintenance_edits_full_width_counters_without_record_overflow']=True
        guest.close();guest=None
        data=get('USERS.CCC');assert data[128+97:128+101]==b'999\0'
        assert data[128+37:128+44]==b'TEST42\0'
        # Delete and recreate BOB, whose old named sidecar row remains after compaction.
        records=[bytearray(data[i:i+128]) for i in range(0,len(data),128)]
        for rec in records[1:]:
            if rec.startswith(b'BOB\0'):rec[31:33]=b'#\0'
        put('USERS.CCC',b''.join(records))
        boot();send('I:RBUTIL41',b'Choice:');send('7',b'Write deleted records',True)
        send('Y',b'Choice:',True);send('9',b'A>',True)
        login('BOB',True);_,high=forum('X');assert b'Last read:        0' in high;leave()
        guest.close();guest=None
        result['deleted_account_name_reuse_resets_all_counters']=True
        # Corrupt existing sidecars are never silently treated as an empty migration.
        saved_positions=get('READPOS.CCC')
        put('READPOS.CCC',b'UNKNOWN'+saved_positions[7:])
        boot();stopped=send('I:RBBS41',b'A>');assert b'Migration required or unknown READPOS format' in stopped
        guest.close();guest=None;put('READPOS.CCC',saved_positions)
        result['unknown_reading_position_version_stops_safely']=True
        # Versioned directory corruption must stop instead of indexing outside bounds.
        for label,data in [('count',b'99\0V43\0 '+directory[8:]),('truncated',directory[:128]),('version',directory[:3]+b'V99\0 '+directory[8:])]:
            put('SUBJECTS.CCC',data);boot();stopped=send('I:RBUTIL41',b'A>')
            assert b'RBBS stopped' in stopped,(label,stopped)
            guest.close();guest=None
        put('SUBJECTS.CCC',directory)
        result['corrupt_count_version_and_truncation_stop_safely']=True
        boot();send('I:RBUTIL41',b'Choice:');send('3',b'Are you sure',True)
        send('Y',b'Choice:',True);send('9',b'A>',True);guest.close();guest=None
        reset=get('READPOS.CCC');assert reset[:13]==b'RBBS43 READ2\0'
        assert reset[128:134]==b'SYSOP\0' and reset[160:224]==bytes(64)
        result['explicit_account_reset_initializes_binary_tracking']=True
    finally:
        if guest:guest.close()
        (root/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('stock','runtime','tools','board','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();qualify(argparse.Namespace(**{k:v.resolve() for k,v in vars(a).items()}))
