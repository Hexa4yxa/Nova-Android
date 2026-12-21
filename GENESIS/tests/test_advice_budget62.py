"""Exact-source audit. Fake worker transport/clock; real planning, queue and commit."""
import copy, hashlib, importlib.util, os, sys
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest.mock import patch

EXPECTED='7dc51eff229293e8e2a144560cc9144f0ffa4f9b5946842292186598ca4f06bc'
path=Path(sys.argv[1]).resolve()
assert hashlib.sha256(path.read_bytes()).hexdigest()==EXPECTED
with TemporaryDirectory(prefix='nova62-advice-audit-') as home, patch.dict(os.environ,HOME=home):
    spec=importlib.util.spec_from_file_location('nova62_audit',path)
    game=importlib.util.module_from_spec(spec);sys.modules[spec.name]=game;spec.loader.exec_module(game)
    def world():
        s=game.load(reset=True)
        s.update(clock_hours=30.,food=70,wood=16,boards=12,next_plan=0,auto51=True,
                 gemma_enabled=True,damage=0,threat=0)
        s.pop('director',None)
        game.s=s
        game.council_pending=game.brain_task=None
        game.brain_retry_at=0;game.failures59=0
        game.running=True;game.error=''
        return s

    def pack(content):
        return {'choices':[{'message':{'content':content},'finish_reason':'stop'}]}

    def trace(mode, *, successor=0, clock_delta=6., crisis=False, ages=None, absolute=260.):
        s=world()
        if ages is not None:
            for p in s['people']:p['age']=ages
        started,release=Event(),Event()
        calls=[]; errors=Queue(); clock=[2000.]
        launched=[]
        def monotonic():return clock[0]
        class Transport:
            deadline=clock[0]+absolute
            def request(self,payload):
                job=launched[0]
                calls.append(job['stage'])
                if len(calls)==1:
                    v=[f[0] for f in job['fields']]
                    v[1]='отложить';v[3]='позже';v[5:8]=['По нужде','По профессии','По профессии']
                    clock[0]+=successor or 92.17
                    return pack(' | '.join(v+['Учитываю запасы.']))
                idx=list(job['ids']).index(job['petition']['person']) if job['petition']['person'] is not None else 0
                goal=job['fields'][0][0]
                requested=job['routes57'][goal][idx]
                alternate=next((t for t in job['menus'][idx] if t!=requested),requested)
                started.set()
                if not release.wait(5): errors.put('test failed to release advice')
                assert self.deadline==min(2000.+absolute,2092.17+40.)
                clock[0]+=39.42 if mode=='success' else 59.42
                if mode=='timeout': raise TimeoutError('совет не уложился')
                return pack(alternate+' | Проверь запасы на складе.')
        def launch(worker,timeout):
            assert timeout==260
            launched.append(game.council_pending)
            game.brain_task=Thread(target=worker,args=(Transport(),),daemon=True)
            game.brain_task.start()
        with patch.object(game.time,'monotonic',monotonic),patch.object(game,'launch_brain',launch):
            before=s['plans56']
            game.director_tick()
            if not successor:
                assert started.wait(5),calls
                assert calls==['Выбор стратегии','Личное наставление'],calls
                assert game.council_pending is launched[0] and game.council_pending['result'].empty()
                s['clock_hours']+=clock_delta
                if crisis:s.update(threat=2,food=0)
                game.director_tick()
                assert s['plans56']==before and 'director' not in s and not s['book52']
                if clock_delta==6.:assert game.council_clock_held53() and game.council_clock_left53()==0
                release.set()
            else:
                # Preserve same actual-world delta for fallback comparison. The
                # worker never commits; adjust before accepting from the queue.
                s['clock_hours']+=clock_delta
                if crisis:s.update(threat=2,food=0)
            game.brain_task.join(5);assert not game.brain_task.is_alive() and errors.empty()
            game.director_tick()
            assert game.council_pending is None and game.council_clock_left53() is None
            assert s['clock_hours']==30+clock_delta
            if mode=='stale':
                assert 'director' not in s and s['plans56']==before and s['stale53']==1
                assert 'Снимок мира устарел' in s['director_diag']
                return None
            assert s['plans56']==before+1 and s['book52'][0]['source']=='Gemma'
            assert s['next_plan']==s['clock_hours']+12 and s['director']['until53']==s['clock_hours']+48
            if crisis:
                assert s['director']['focus']=='Снабжение'
                assert not s['community_build'] and s['boards']==12
                assert all(p['order'] in game.choices_for(p) for p in s['people'])
            if mode=='success' and ages is None:
                p=next(p for p in s['people'] if p['id']==launched[0]['petition']['person'])
                assert p['heard51']==s['director']['id'] and p['guide50']=='Проверь запасы на складе.'
                assert p['lessons51'][-1]['advice']==p['guide50'] and s['journal51'][0]['blessed']
                assert 'direct57' in launched[0], launched[0]
                assert abs((clock[0]-launched[0]['start'])-131.59)<1e-6
            elif mode=='success':
                assert launched[0]['petition']['person'] is None and len(calls)==2
                assert len(s['journal51'])==1 and s['journal51'][0]['person'] is None
                assert 'direct57' not in launched[0] and s['journal51'][0]['blessed']
            else:
                assert 'без личного ответа' in s['director_diag'] and not s['journal51']
                assert s['director'].get('guide') is None
                assert not any(p['order_source52']=='Gemma' for p in s['people'])
            if mode in ('timeout','late'):
                assert any(game.PERSONAL_ADVICE_LATE62 in fix for fix in s['director']['fixes'])
                assert game.failures59==0 and game.brain_retry_at==0.
            return (s['director']['focus'],s['queue59'],s['community_build'],s['boards'],
                    s['survival_plan'],[(p['order'],p['order_source52']) for p in s['people']])

    trace('success')
    trace('success',ages=6)
    trace('stale',clock_delta=24.)
    fast=trace('fast',successor=100.01,crisis=True)
    assert trace('timeout',crisis=True)==fast
    assert trace('late',crisis=True)==fast
    assert trace('late',crisis=True,absolute=100.)==fast
    print('PASS fake-time: advice success at +39.42s, late valid/timeout ignored, existing absolute limit not extended, stale/cap and safe fallback unchanged')

    # Native sockets: make only the personal POST delay its response, invoke
    # the real monitor exactly as the loop does, then permit a distinct probe.
    import json,time
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    call_times=[]
    advice_read=Event()
    release_native=Event()
    late_written=Event()
    class Model(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_POST(self):
            payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            message=payload['messages'][0]['content']
            call_times.append(time.monotonic())
            if 'Личное наставление:' in message:
                advice_read.set()
                release_native.wait(5)
                reply=pack('отдых | Проверь работу.')
                late_written.set()
            elif message=='probe':
                reply=pack('готова')
            else:
                job=game.council_pending
                v=[f[0] for f in job['fields']]
                v[1]='отложить';v[3]='позже';v[5:8]=['По нужде','По профессии','По профессии']
                reply=pack(' | '.join(v+['Учитываю запасы.']))
            body=json.dumps(reply).encode()
            try:
                self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):
                pass

    s=world()
    with ThreadingHTTPServer(('127.0.0.1',0),Model) as server:
        server.daemon_threads=True
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with patch.object(game,'GEMMA_PORT',server.server_port),patch.object(game,'PERSONAL_ADVICE_WAIT62',.22):
                # The fake server only implements POST, not the independent
                # health probe. Suppress that unrelated probe branch.
                game.probe_due56=time.monotonic()+30
                game.director_tick()
                assert advice_read.wait(3)
                transport=game.brain_transport
                assert transport.advice_deadline62==transport.deadline
                assert 0<transport.deadline-time.monotonic()<=.22
                assert not s.get('director')
                while game.brain_task.is_alive() and time.monotonic()-call_times[1]<2:
                    with game.lock:game.monitor56(time.monotonic())
                    time.sleep(.005)
                assert not game.brain_task.is_alive() and not release_native.is_set()
                assert transport._cancelled or time.monotonic()>=transport.deadline
                with game.lock:game.director_tick()
                assert s['plans56']==1 and 'без личного ответа' in s['director_diag']
                assert s['ai_stats']['requests']==2 and s['ai_stats']['responses']==1 and s['ai_stats']['errors']==0
                assert game.generation52['success'] and not game.generation52['error'] and game.failures59==0
                assert not s['journal51'] and game.council_pending is None
                release_native.set();assert late_written.wait(2)
                fresh=game.GemmaTransport(3)
                assert fresh.request(dict(messages=[dict(role='user',content='probe')]))==pack('готова')
                assert not fresh._cancelled and s['plans56']==1 and not s['journal51']
                print('PASS native delayed read: worker returned before server release; no false global failure, late answer unused, fresh transport succeeds')
        finally:release_native.set();server.shutdown();thread.join()
