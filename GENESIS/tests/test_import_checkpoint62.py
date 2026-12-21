"""Isolated loopback and real temporary HOME. Never touches a phone or actual save."""
import contextlib,json,os,re,signal,socket,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.request import build_opener,ProxyHandler

v60,v61,v62=map(lambda p:Path(p).resolve(),sys.argv[1:])
opener=build_opener(ProxyHandler({}))
def connected(port):
    with socket.socket() as sock:
        return sock.connect_ex(('127.0.0.1',port))==0
assert not connected(8160), 'Leave existing process alone; cannot run live test'
with tempfile.TemporaryDirectory(prefix='nova62-test-') as td, socket.socket() as sibling:
    h=Path(td); env={**os.environ,'HOME':td,'PYTHONDONTWRITEBYTECODE':'1'}
    sibling.bind(('127.0.0.1',0));sibling.listen(); sibling_port=sibling.getsockname()[1]
    p60=h/'.nova_world_v60_mind.json';p61=h/'.nova_world_v61_mind.json';p62=h/'.nova_world_v62_mind.json'
    old60=h/'.termux/nova-farm-v60/NOVA60.py';old61=h/'.termux/nova-farm-v61/NOVA61.py'
    current=h/'.termux/nova-farm-v62/NOVA62.py'
    old60.parent.mkdir(parents=True);old60.write_bytes(v60.read_bytes())
    old61.parent.mkdir(parents=True);old61.write_bytes(v61.read_bytes())
    button=h/'.shortcuts/NOVA-FARM';button.parent.mkdir()
    original=(b'#!/data/data/com.termux/files/usr/bin/bash\r\n'
        b'if false; then llama-server --host 127.0.0.1 --port 8090 --model "$HOME/known.gguf" & fi\r\n'
        b'python -u "$HOME/.termux/nova-farm-v61/NOVA61.py" & # current widget\r\n'
        b'am start -d http://127.0.0.1:8160\r\n')
    button.write_bytes(original);button.chmod(0o751)
    older_backup=old61.parent/'NOVA-FARM.v60.backup';older_backup.write_bytes(original.replace(b'v61/NOVA61.py',b'v60/NOVA60.py'))
    def run(*args,ok=True):
        p=subprocess.run([sys.executable,*map(str,args)],env=env,capture_output=True,text=True,timeout=10)
        assert (p.returncode==0)==ok,(args,p.stdout,p.stderr)
        return p.stdout+p.stderr
    def seed(exe,turn,level=None):
        recent="; s.update(houses=4,house_levels=[2,3,2,2],done=True)" if level else ""
        run('-c',"import runpy,sys; q=runpy.run_path(sys.argv[1]); s=q['s']; "
                "s.update(turn=int(sys.argv[2]),gemma_enabled=False,auto51=False,qa_sentinel='исходный мир'); "
                "s['people'][0]['skill'].update({'лесоруб':80.076543219,'фермер':100})"+recent+"; q['save']()",exe,turn)
    @contextlib.contextmanager
    def launch(exe):
        assert not connected(8160)
        p=subprocess.Popen([sys.executable,'-u',str(exe)],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        try:
            for _ in range(70):
                assert p.poll() is None
                try:
                    with opener.open('http://127.0.0.1:8160/health',timeout=.3) as f:health=json.load(f)
                    if health.get('pid')==p.pid:break
                except OSError:pass
                time.sleep(.1)
            else:raise AssertionError('No health on 8160')
            yield p,health
        finally:
            if p.poll() is None:p.send_signal(signal.SIGINT)
            try:out,_=p.communicate(timeout=10)
            except subprocess.TimeoutExpired:p.kill();p.communicate();raise
            assert p.returncode==0,(p.returncode,out)
            assert not connected(8160)
    seed(old60,71);seed(old61,912)
    old60_before=p60.read_bytes();older_before=older_backup.read_bytes()
    backup=current.parent/'NOVA-FARM.v61.backup'
    with launch(old61) as (old,health):
        assert health['version']=='0.61' and health['turn']==912
        hold=p61.read_bytes()
        run(v62,'--install');run(v62,'--install')
        assert not p62.exists() and p61.read_bytes()==hold
        assert old.poll() is None and connected(sibling_port)
        assert 'Порт 8160 занят' in run(current,ok=False)
        assert not p62.exists() and p61.read_bytes()==hold
    old61_before=p61.read_bytes()
    new_launcher=original.replace(b'v61/NOVA61.py',b'v62/NOVA62.py')
    assert button.read_bytes()==new_launcher and backup.read_bytes()==original
    assert button.stat().st_mode&0o777==0o751
    assert current.read_bytes()==v62.read_bytes()
    with launch(current) as (_,health):
        assert health['version']=='0.62' and health['turn']==912
        data=json.loads(p62.read_bytes())
        assert data['people'][0]['skill']=={'лесоруб':80.076543219,'фермер':100}
        assert data['qa_sentinel']=='исходный мир'
    assert p61.read_bytes()==old61_before and p60.read_bytes()==old60_before
    seed(current,950,level=3)
    p62_live=p62.read_bytes()
    run(v62,'--rollback');run(v62,'--rollback')
    assert button.read_bytes()==original and backup.read_bytes()==original
    assert p62.read_bytes()==p62_live
    with launch(old61) as (_,health):
        assert health['turn']==912
    assert p62.read_bytes()==p62_live
    old61_before=p61.read_bytes()
    run(v62,'--install')
    assert p62.read_bytes()==p62_live and p61.read_bytes()==old61_before
    with launch(current) as (_,health):
        assert health['version']=='0.62' and health['turn']==950
        with opener.open('http://127.0.0.1:8160/state',timeout=2) as f:world=json.load(f)
        assert world['house_levels']==[2,3,2,2] and world['capacity']==26
        assert world['people'][0]['skill']['лесоруб']==80.076543219
    assert p61.read_bytes()==old61_before
    assert p60.read_bytes()==old60_before and older_backup.read_bytes()==older_before
    assert old60.read_bytes()==v60.read_bytes() and old61.read_bytes()==v61.read_bytes()
    assert connected(sibling_port)
    backup.write_bytes(new_launcher)
    assert 'нет проверяемого отката' in run(v62,'--install',ok=False)
    assert backup.read_bytes()==new_launcher
    backup.write_bytes(original)
    button.write_bytes(new_launcher+b'# edited button\n');changed=button.read_bytes()
    assert 'не перезаписал' in run(v62,'--rollback',ok=False)
    assert button.read_bytes()==changed
    button.write_bytes(original.replace(b'v61/NOVA61.py',b'v60/NOVA60.py'));changed=button.read_bytes()
    assert 'не распознана' in run(v62,'--install',ok=False)
    assert button.read_bytes()==changed
    current.write_bytes(b'# unknown 0.62')
    button.write_bytes(original)
    assert 'неизвестная' in run(v62,'--install',ok=False)
    assert current.read_bytes()==b'# unknown 0.62' and button.read_bytes()==original
    print('PASS: 0.61 launcher-only switch and 0.61-only rollback, live server/other service untouched, collision no writes, v61 precedence, exact mastered points, existing v62 authoritative and level3 survives restart, unknown code/button refusal.')

with tempfile.TemporaryDirectory(prefix='nova62-v60-') as td:
    h=Path(td); env={**os.environ,'HOME':td,'PYTHONDONTWRITEBYTECODE':'1'}
    def run(*args,ok=True):
        p=subprocess.run([sys.executable,*map(str,args)],env=env,capture_output=True,text=True,timeout=10)
        assert (p.returncode==0)==ok,(args,p.stdout,p.stderr)
    p60=h/'.nova_world_v60_mind.json';p61=h/'.nova_world_v61_mind.json';p62=h/'.nova_world_v62_mind.json'
    run('-c',"import runpy,sys; q=runpy.run_path(sys.argv[1]); q['s']['turn']=67; q['save']()",v60)
    before=p60.read_bytes()
    run('-c',"import runpy,sys; q=runpy.run_path(sys.argv[1]); assert q['s']['turn']==67; q['save']()",v62)
    assert p60.read_bytes()==before and not p61.exists() and json.loads(p62.read_bytes())['turn']==67
    bad=b'broken save';p62.write_bytes(bad)
    run('-c',"import runpy,sys; runpy.run_path(sys.argv[1])",v62,ok=False)
    assert p62.read_bytes()==bad and p60.read_bytes()==before
    print('PASS: no-0.61 standalone read-only 0.60 fallback; corrupt existing 0.62 not replaced by fallback.')
