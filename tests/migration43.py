#!/usr/bin/env python3
"""Exercise explicit migration and every interrupted rename boundary in CP/M."""
import argparse,json,os,shutil,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build import Machine

def record(fields):
    b=bytearray(b' '*126+b'\r\n')
    for off,value in fields:
        v=str(value).encode()+b'\0';b[off:off+len(v)]=v
    return bytes(b)

def account(name,values):
    return record([(0,name),(31,'!' if name=='SYSOP' else '+'),(33,0),(35,0),(37,'TEST43'),(44,'12/06/26'),(67,'TAIWAN')]+[(97+4*i,f'{v:03d}') for i,v in enumerate(values)])

def directory(count,version):
    b=bytearray(b' '*{'41':128,'42':256,'43':384}[version]);b[:3]=f'{count:02d}'.encode()+b'\0'
    if version!='41':b[3:7]=('V'+version).encode()+b'\0'
    for i in range(1,count+1):b[8*i:8*i+8]=('PERSONAL' if i==1 else 'AREA'+str(i)).ljust(8).encode()
    return bytes(b)

def positions(entries,binary=False):
    header=bytearray(128);magic=b'RBBS43 READ2' if binary else b'RBBS42 READ1';header[:13]=magic+b'\0'
    if binary:header[16:18]=bytes([32,1])
    rows=[]
    for name,values in entries:
        b=bytearray(128);encoded=name.encode();b[:len(encoded)+1]=encoded+b'\0'
        for i,v in enumerate(values):
            if binary:b[32+2*i:34+2*i]=struct.pack('<H',v)
            else:
                text=str(v).encode()+b'\0';b[32+6*i:32+6*i+len(text)]=text
        rows.append(b)
    return bytes(header)+b''.join(rows)

class Fixture:
    def __init__(self,a,label,version='42'):
        self.a=a;self.root=a.output/label;self.root.mkdir(parents=True,exist_ok=False)
        self.image=self.root/'disks/drivei.dsk';(self.root/'disks').mkdir();(self.root/'conf').mkdir()
        for kind in ('server','client'):(self.root/f'conf/net_{kind}.conf').write_text('# isolated migration tests\n')
        shutil.copyfile(a.stock/'cpmsim/disks/library/cpm3-1.dsk',self.root/'disks/drivea.dsk')
        self.tool('cpmrm','-f','ibm-3740',self.root/'disks/drivea.dsk','0:PROFILE.SUB')
        self.tool('mkfs.cpm','-f','z80pack-hd',self.image)
        for source,target in [('MIGRATE.COM','RBMIGR.COM'),('RBBS4.COM','RBBS41.COM'),('UTIL.COM','RBUTIL41.COM')]:self.put(target,(a.board/source).read_bytes(),0)
        self.users=record([(0,'MAX REC: 2')])+account('SYSOP',[11,22,33,44,55,66,77])+account('ALICE',[5]*7)
        self.subjects=directory(8 if version=='41' else 17,version)
        self.values=[0,1,255,256,999,1000,32767,23,24,25,26,27,28,29,30,31]
        self.oldpos=None if version=='41' else positions([('SYSOP',self.values),('OLD USER',[321]+[0]*15)])
        self.put('USERS.CCC',self.users);self.put('CALLERS.CCC',record([(0,'MAX CALR: 0 0')]))
        self.put('SUBJECTS.CCC',self.subjects)
        if self.oldpos is not None:self.put('READPOS.CCC',self.oldpos)
        self.message=record([(0,'MESSAGE BYTES MUST NOT CHANGE')]);self.put('PERSONAL.MSG',self.message)
        self.runs=0
    def tool(self,n,*args):return subprocess.run([str(self.a.tools/n),*map(str,args)],check=True,capture_output=True,timeout=20).stdout
    def put(self,name,data,user=15):
        f=self.root/'transfer';f.write_bytes(data)
        self.remove(name,user);self.tool('cpmcp','-f','z80pack-hd',self.image,f,f'{user}:{name}')
    def remove(self,name,user=15):self.tool('cpmrm','-f','z80pack-hd',self.image,f'{user}:{name}')
    def get(self,name,user=15):
        f=self.root/'readback';f.unlink(missing_ok=True)
        try:self.tool('cpmcp','-f','z80pack-hd',self.image,f'{user}:{name}',f)
        except subprocess.CalledProcessError:return None
        return f.read_bytes() if f.exists() else None
    def run(self,args='',answer=None,program='RBMIGR'):
        self.runs+=1;g=Machine(self.root,self.a.runtime,self.root/f'run-{self.runs}.log')
        try:
            g.read(b'A>');os.write(g.master,('I:'+program+args+'\r').encode())
            if answer is None:return g.read(b'A>',15)
            prompt=b'Restore pre-migration' if args else b'Convert forum directory'
            output=g.read(prompt,15);os.write(g.master,answer.encode());return output+g.read(b'A>',15)
        finally:g.close()
    def unchanged(self):
        assert self.get('USERS.CCC')==self.users
        assert self.get('PERSONAL.MSG')==self.message
    def restored(self):
        self.unchanged();assert self.get('SUBJECTS.CCC')==self.subjects
        assert self.get('READPOS.CCC')==self.oldpos
        for name in ('RBBS43.MIG','SUBJECTS.NEW','READPOS.NEW'):assert self.get(name) is None

def qualify(a):
    a.output.mkdir(parents=True,exist_ok=False);result={}
    f=Fixture(a,'upgrade-42')
    assert b'Migration required' in f.run(program='RBBS41')
    assert b'Migration required' in f.run(program='RBUTIL41')
    assert b'Cancelled' in f.run(answer='N');f.restored()
    assert b'Migration complete' in f.run(answer='Y');f.unchanged()
    assert f.get('SUBJECTS.BAK')==f.subjects and f.get('READPOS.BAK')==f.oldpos
    new=f.get('READPOS.CCC');assert new[:13]==b'RBBS43 READ2\0' and new[16:18]==bytes([32,1])
    rows={new[i:i+32].split(b'\0')[0].decode():new[i:i+128] for i in range(128,len(new),128)}
    assert struct.unpack('<32H',rows['SYSOP'][32:96])==tuple(f.values+[0]*16)
    assert struct.unpack('<32H',rows['ALICE'][32:96])==tuple([5]*7+[0]*25)
    assert struct.unpack('<32H',rows['OLD USER'][32:96])==tuple([321]+[0]*31)
    assert all(row[96:]==bytes(32) for row in rows.values())
    after={n:f.get(n) for n in ('SUBJECTS.CCC','READPOS.CCC','SUBJECTS.BAK','READPOS.BAK')}
    assert b'Already RBBS 4.3' in f.run()
    assert after=={n:f.get(n) for n in after}
    result['explicit_42_conversion_preserves_all_16_orphans_fallback_accounts_and_backups']=True
    # Every replacement boundary, with and without an existing reading file.
    for version in ('41','42'):
        for phase in range(5):
            f=Fixture(a,f'recovery-{version}-{phase}',version)
            journal=bytearray(128);journal[:12]=b'RBBS43 MIG1\0';journal[16]=(version=='42')
            newdir=directory(8 if version=='41' else 17,'43')
            newpos=positions([('SYSOP',[1]*32),('ALICE',[2]*32)],True)
            f.put('RBBS43.MIG',journal);f.put('SUBJECTS.NEW',newdir);f.put('READPOS.NEW',newpos)
            if phase>=1:f.put('SUBJECTS.BAK',f.subjects);f.remove('SUBJECTS.CCC')
            if phase>=2 and version=='42':f.put('READPOS.BAK',f.oldpos);f.remove('READPOS.CCC')
            if phase>=3:f.put('SUBJECTS.CCC',newdir);f.remove('SUBJECTS.NEW')
            if phase>=4:f.put('READPOS.CCC',newpos);f.remove('READPOS.NEW')
            assert b'Migration incomplete' in f.run(program='RBBS41')
            assert b'Recovery complete' in f.run(' RECOVER','Y');f.restored()
            assert b'No interrupted migration marker' in f.run(' RECOVER');f.restored()
    result['explicit_recovery_restores_both_inputs_at_all_five_commit_boundaries_41_and_42']=True
    for label,data in [('unknown',b'BAD VERSION'+bytes(117)),('out-of-range',positions([('SYSOP',[32768]+[0]*15)])),('bad-name',positions([('sysop',[1]*16)]))]:
        f=Fixture(a,'reject-'+label);f.put('READPOS.CCC',data);out=f.run()
        assert b'RBBS stopped' in out and f.get('READPOS.CCC')==data
        f.unchanged();assert f.get('SUBJECTS.CCC')==f.subjects and f.get('RBBS43.MIG') is None
    result['unknown_invalid_legacy_values_and_noncanonical_names_rejected_before_conversion']=True
    f=Fixture(a,'duplicate-positions');original=positions([('SYSOP',[1]*16),('SYSOP',[2]*16)])
    f.put('READPOS.CCC',original);assert b'Duplicate legacy' in f.run(answer='Y')
    assert f.get('READPOS.CCC')==original and f.get('SUBJECTS.CCC')==f.subjects
    f.oldpos=original;assert b'Recovery complete' in f.run(' RECOVER','Y');f.restored()
    result['duplicate_source_rows_leave_inputs_intact_and_recover_cleanly']=True
    f=Fixture(a,'existing-backup');f.put('READPOS.BAK',b'KEEP THIS BACKUP'.ljust(128,b'\0'))
    assert b'backup files already exist' in f.run();f.unchanged()
    assert f.get('READPOS.BAK')==b'KEEP THIS BACKUP'.ljust(128,b'\0')
    result['existing_backups_never_overwritten']=True
    f=Fixture(a,'international-name');label='測試'
    f.users=record([(0,'MAX REC: 2')])+account('SYSOP',[1]*7)+account(label,[2]*7)
    f.put('USERS.CCC',f.users);f.put('READPOS.CCC',positions([('SYSOP',[3]*16),(label,[456]*16)]))
    assert b'Migration complete' in f.run(answer='Y');f.unchanged()
    new=f.get('READPOS.CCC');assert label.encode()+b'\0' in new
    assert struct.unpack('<32H',new[288:352])==tuple([456]*16+[0]*16)
    result['existing_high_byte_account_names_and_positions_preserved']=True
    # New-format version/capacity and reserved bytes must not be silently reinterpreted.
    good=f.get('READPOS.CCC');gooddir=f.get('SUBJECTS.CCC')
    for label,offset,value in [('capacity',16,48),('encoding',17,2),('reserved',224,1),('range',161,128)]:
        corrupted=bytearray(good);corrupted[offset]=value;f.put('READPOS.CCC',corrupted)
        assert b'RBBS stopped' in f.run()
        assert f.get('READPOS.CCC')==corrupted and f.get('SUBJECTS.CCC')==gooddir
    result['unsupported_binary_capacity_encoding_extensions_and_range_rejected']=True
    (a.output/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('stock','runtime','tools','board','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();qualify(argparse.Namespace(**{k:v.resolve() for k,v in vars(a).items()}))
