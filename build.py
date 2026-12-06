#!/usr/bin/env python3
"""Build maintained RBBS 4.3 sources with BDS C 1.60 and DEFF15."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pty
import re
import select
import shutil
import subprocess
import time
import tty
import zipfile


class Machine:
    def __init__(self, root, runtime, log, env=None, speed='0'):
        self.master, slave = pty.openpty()
        tty.setraw(slave)
        self.log = open(log, 'wb')
        clean = {k: v for k, v in os.environ.items() if not k.startswith('RCPM_')}
        clean.update(env or {})
        self.proc = subprocess.Popen([str(runtime), '-f', speed], cwd=root,
                                     env=clean, stdin=slave, stdout=slave, stderr=slave)
        os.close(slave)

    def read(self, marker, timeout=45):
        data = bytearray()
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if select.select([self.master], [], [], .05)[0]:
                part = os.read(self.master, 65536)
                self.log.write(part)
                self.log.flush()
                data.extend(part)
                if marker in data:
                    return bytes(data)
        raise RuntimeError('Timeout waiting for %r: %r' % (marker, data[-2000:]))

    def command(self, command, prompt=b'I>'):
        print(command, flush=True)
        os.write(self.master, command.encode('ascii') + b'\r')
        data = self.read(prompt, 60)
        if re.search(rb'(?i)(undefined|error|not found|out of memory|missing|unmatched|bad constant|aborted|overflow|overlap)', data):
            raise RuntimeError(data.decode('ascii', 'replace'))
        return data

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        os.close(self.master)
        self.log.close()


def text(data):
    return data.split(b'\x1a')[0].decode('ascii').replace('\r\n', '\n')


def build(args):
    out = args.output.resolve()
    if out.exists(): raise ValueError('Use a new output directory')
    if not re.fullmatch(r'(?:[0-9]|1[0-5])/[A-P]:',args.drive):
        raise ValueError('Drive must be a CP/M user/drive prefix, e.g. 15/I:')
    if len(args.site)>29 or not args.site.isascii() or any(c in args.site for c in '\r\n"'):
        raise ValueError('Site must be at most 29 ASCII characters without quotes or newlines')
    out.mkdir(parents=True)
    original, configured = out/'original', out/'configured'
    original.mkdir(exist_ok=True)
    configured.mkdir(exist_ok=True)
    source=Path(__file__).resolve().parent/'src'
    files={f.name:f.read_text(encoding='ascii') for f in source.iterdir() if f.is_file()}
    # Profile substitutions are configuration only; maintained C is authoritative.
    for name,value in [('DRIVE','"'+args.drive+'"'),('SYSITE','"'+args.site+'"')]:
        files['RBBS4.H'],count=re.subn(r'(?m)^(#define\s+'+name+r'\s+)(?:"[^"\n]*"|\S+)',
            lambda m:m[1]+value,files['RBBS4.H'])
        if count!=1: raise ValueError('Configuration define missing: '+name)
    files['RBBS4.H']=re.sub(r'(?m)^#define\s+DSK\(fn\).*$',
        '#define DSK(fn) "'+args.drive+'fn"',files['RBBS4.H'])
    for name,content in files.items():
        (original/name).write_text(content,encoding='ascii')
        (configured/name).write_bytes(content.replace('\n','\r\n').encode('ascii')+b'\x1a')
    with zipfile.ZipFile(args.compiler) as z:
        for name in ('CC.COM', 'CC2.COM', 'CLINK.COM', 'C.CCC', 'DEFF.CRL', 'DEFF2.CRL'):
            (configured/name).write_bytes(z.read('bdsc160/' + name))
        for name in ('BDSCIO.H', 'DEFF15.CRL'):
            (configured/name).write_bytes(z.read('extra/' + name))
    machine = out/'machine'
    (machine/'disks').mkdir(parents=True, exist_ok=True)
    (machine/'conf').mkdir(exist_ok=True)
    for kind in ('server', 'client'):
        (machine/f'conf/net_{kind}.conf').write_text('# Offline compiler machine\n')
    shutil.copyfile(args.stock/'cpmsim/disks/library/cpm3-1.dsk', machine/'disks/drivea.dsk')
    def tool(name, *values):
        return subprocess.run([str(args.tools/name), *map(str, values)], check=True,
                              capture_output=True,timeout=60).stdout
    tool('cpmrm', '-f', 'ibm-3740', machine/'disks/drivea.dsk', '0:PROFILE.SUB')
    image = machine/'disks/drivei.dsk'
    tool('mkfs.cpm', '-f', 'z80pack-hd', image)
    for file in configured.iterdir():
        if file.suffix.upper() in ('.C', '.H', '.COM', '.CCC', '.CRL', '.SUB'):
            tool('cpmcp', '-f', 'z80pack-hd', image, file, '0:'+file.name)
    guest = Machine(machine, args.runtime, out/'compile.log')
    try:
        guest.read(b'A>')
        guest.command('I:')
        for name in ('RBBS4', 'MAINOP', 'LOGON', 'ENTER', 'RBBSFN', 'RBBSCIO', 'UTIL', 'UTILFN', 'AREAS', 'READPOS', 'MIGRATE'):
            guest.command('CC ' + name + ' -eA000')
        guest.command('CLINK RBBS4 -f MAINOP LOGON ENTER RBBSCIO READPOS AREAS RBBSFN DEFF15 -r 1000')
        guest.command('CLINK UTIL -f UTILFN LOGON MAINOP ENTER RBBSCIO READPOS AREAS RBBSFN DEFF15 -r 1000')
        guest.command('CLINK MIGRATE -f READPOS AREAS RBBSCIO RBBSFN DEFF15 -r 1000')
    finally:
        guest.close()
    for name in ('RBBS4.COM', 'UTIL.COM', 'MIGRATE.COM'):
        tool('cpmcp', '-f', 'z80pack-hd', image, '0:'+name, out/name)
    (out/'BUILD.json').write_text(json.dumps({
        'rbbs_version': '4.3.0', 'compiler': 'BDS C 1.60 with DEFF15',
        'inputs': {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in (args.compiler,)},
        'source': {n:hashlib.sha256((source/n).read_bytes()).hexdigest() for n in files},
        'profile': {'drive':args.drive,'site':args.site,'externals':'A000'},
        'memory': re.findall(r'Last code address: ([0-9A-F]+).*?Externals start at ([0-9A-F]+), occupy ([0-9A-F]+) bytes, last byte at ([0-9A-F]+)', (out/'compile.log').read_text(),re.S),
        'outputs': {n: hashlib.sha256((out/n).read_bytes()).hexdigest()
                    for n in ('RBBS4.COM', 'UTIL.COM', 'MIGRATE.COM')},
    }, indent=2)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--drive', default='15/I:')
    p.add_argument('--site', default='Chiayi, Taiwan')
    p.add_argument('--compiler', type=Path, required=True)
    p.add_argument('--stock', type=Path, required=True)
    p.add_argument('--runtime', type=Path, required=True)
    p.add_argument('--tools', type=Path, required=True)
    p.add_argument('--output', type=Path, default=Path('build/rbbs43'))
    a = p.parse_args()
    for name in ('stock', 'runtime', 'tools'):
        setattr(a, name, getattr(a, name).resolve())
    build(a)
