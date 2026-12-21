"""Test the real ZIP, launcher, port and saves on Linux, not an Android device."""
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from zipfile import ZipFile

baseline,source,archive=map(lambda p:Path(p).resolve(),sys.argv[1:])
with ZipFile(archive) as z:
    assert z.namelist()==['__main__.py','NOVA61.py','README_RU.txt']
    assert z.testzip() is None and z.read('NOVA61.py')==source.read_bytes()
def connected():
    with socket.socket() as conn:
        return conn.connect_ex(('127.0.0.1',8160))==0
assert not connected(), 'Port 8160 already occupied: refusing to disturb unrelated processes'

with tempfile.TemporaryDirectory(prefix='genesis-archive-qa-') as td:
    h=Path(td)
    a=h/'Candidate QA with spaces.zip'
    shutil.copyfile(archive,a)
    env={**os.environ,'HOME':str(h),'PYTHONDONTWRITEBYTECODE':'1'}
    p60=h/'.nova_world_v60_mind.json'; p61=h/'.nova_world_v61_mind.json'
    exe60=h/'.termux/nova-farm-v60/NOVA60.py'; exe60.parent.mkdir(parents=True); exe60.write_bytes(baseline.read_bytes())
    exe61=h/'.termux/nova-farm-v61/NOVA61.py'
    button=h/'.shortcuts/NOVA-FARM'; button.parent.mkdir()
    original=(b'#!/bin/bash\n'
        b'if false; then llama-server --host 127.0.0.1 --port 8090 --model "$HOME/qa.gguf" & fi\n'
        b'python -u "$HOME/.termux/nova-farm-v60/NOVA60.py"\n')
    button.write_bytes(original);button.chmod(0o755)
    def call(*args, ok=True):
        p=subprocess.run([sys.executable,*map(str,args)],env=env,capture_output=True,text=True,timeout=12)
        assert (p.returncode==0)==ok,(args,p.returncode,p.stdout,p.stderr)
        return p
    def seed(path,turn):
        call('-c',"import runpy,sys; n=runpy.run_path(sys.argv[1]); n['s'].update(turn=int(sys.argv[2]),gemma_enabled=False,auto51=False); n['save']()",path,str(turn))
    def health(p,version,turn):
        result=None
        for i in range(70):
            assert p.poll() is None,p.poll()
            try:
                with urllib.request.urlopen('http://127.0.0.1:8160/health',timeout=.3) as f:
                    result=json.load(f)
                if result.get('pid')==p.pid:
                    break
            except OSError:
                pass
            time.sleep(.1)
        assert result and result['pid']==p.pid and result['version']==version and result['turn']==turn,result
        return result
    @contextlib.contextmanager
    def launch(exe):
        assert not connected()
        p=subprocess.Popen([sys.executable,'-u',str(exe)],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        try: yield p
        finally:
            if p.poll() is None:p.send_signal(signal.SIGINT)
            try: out,_=p.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill(); p.communicate(); raise
            assert p.returncode==0,(p.returncode,out)
            assert not connected()
    seed(exe60,117)
    before=p60.read_bytes()
    call(a,'--help');call(a,'--install','--run',ok=False)
    assert not exe61.exists()
    with launch(exe60) as legacy:
        health(legacy,'0.60',117)
        call(a,'--install')
        assert health(legacy,'0.60',117) and not p61.exists()
        assert p60.read_bytes()==before
    old_save=p60.read_bytes()
    assert exe60.read_bytes()==baseline.read_bytes()
    assert exe61.read_bytes()==source.read_bytes()
    assert button.read_bytes()==original.replace(b'v60/NOVA60.py',b'v61/NOVA61.py')
    with launch(exe61) as current:
        health(current,'0.61',117)
        with urllib.request.urlopen('http://127.0.0.1:8160/',timeout=2) as f:
            assert 'Живой мир' in f.read().decode()
    assert p60.read_bytes()==old_save and json.loads(p61.read_bytes())['turn']==117
    seed(exe61,125)
    updated=p61.read_bytes()
    call(a,'--install')
    assert p61.read_bytes()==updated and not connected()
    call(a,'--rollback')
    assert button.read_bytes()==original and p60.read_bytes()==old_save and p61.read_bytes()==updated
    call(a,'--install')
    with launch(exe61) as reinstalled:
        health(reinstalled,'0.61',125)
    assert json.loads(p61.read_bytes())['turn']==125 and p60.read_bytes()==old_save
    unpack=h/'unpacked';unpack.mkdir()
    (unpack/'NOVA61.py').write_bytes(source.read_bytes())
    call(unpack/'NOVA61.py','--rollback')
    call(unpack/'NOVA61.py','--install')
    assert button.read_bytes()==original.replace(b'v60/NOVA60.py',b'v61/NOVA61.py')
    assert not connected()
print('PASS: archive members and exact source; direct ZIP install, rollback, refusal of --run, old process survives installer, real Linux launch on 8160 with migration, authoritative 0.61 after reinstall, unpacked fallback.')
