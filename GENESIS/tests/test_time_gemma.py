"""GENESIS point 7: direct clock plus real HTTP controls with a delayed stand-in.
Run here: python3 test_time_gemma.py
Verify original failure: NOVA_TIME_SOURCE=../genesis61_housing/baseline/NOVA60.py
  python3 test_time_gemma.py ClockGemma.test_auto_long_request_stays_inside_window
"""
import copy
import importlib.util
import json
import os
from pathlib import Path
import queue
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen

initial=tempfile.TemporaryDirectory(prefix='nova-clock-import-')
os.environ['HOME']=initial.name
source=Path(os.environ.get('NOVA_TIME_SOURCE','candidate/NOVA60.py')).resolve()
spec=importlib.util.spec_from_file_location('nova_time',source)
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
fixture=g.load(reset=True)

class ClockGemma(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='nova-clock-fixture-')
        self.addCleanup(tmp.cleanup)
        g.P=Path(tmp.name)/'test-save.json'
        g.AUDIT=Path(tmp.name)/'test-audit.jsonl'
        g.s=copy.deepcopy(fixture)
        g.s.update(auto51=True,gemma_enabled=True,clock_hours=0.,latency51=12,speed=2,food=100,next_plan=0)
        g.running=g.busy=False
        g.error=''
        g.clock_ref=None
        g.council_pending=g.brain_task=g.brain_transport=None
        g.brain_retry_at=0.
        g.failures59=0
        g.gemma_health=('ready','test stub',0.0)
        g.state_cache=None
        g.state_cache_at=0.
        g.shutdown_requested.clear()

    def tick(self, now):
        # Exercise the real clock and calendar, without resident actions that
        # can start an unrelated Gemma request at an integer hour boundary.
        boundary = g.clock_boundary
        with patch.object(g, 'clock_boundary', lambda hour, _work: boundary(hour, False)):
            return g.clock_tick(now)

    def test_auto_long_request_stays_inside_window(self):
        g.running=True
        g.clock_ref=100.
        g.council_pending=dict(clock53=0.,start=100.,stage='test',result=queue.Queue())
        t=100.
        with patch.object(g.time,'monotonic',side_effect=lambda:t):
            for i in range(1,2601):
                t=100.+i/10
                # valid loop ticks remain true at a held clock: result conversion must run
                self.assertTrue(self.tick(t))
        self.assertLessEqual(g.s['clock_hours'],6.0)
        self.assertGreater(g.s['clock_hours'],5.95)

    def test_suspend_drop_and_no_delayed_catchup(self):
        g.running=True
        g.clock_ref=10.
        g.council_pending=dict(clock53=0.,start=10.,stage='test',result=queue.Queue())
        g.s['clock_hours']=6.
        with patch.object(g.time,'monotonic',return_value=11.):
            self.assertTrue(self.tick(11.))
        self.assertEqual(6.,g.s['clock_hours'])
        g.council_pending=None
        self.assertFalse(self.tick(111.))
        self.assertTrue(self.tick(111.5))
        self.assertEqual(6.5,g.s['clock_hours'])

    def test_controller_timeout_releases_hold(self):
        g.running=True
        g.clock_ref=300.
        g.council_pending=dict(clock53=0.,start=1.,stage='test',result=queue.Queue())
        g.s['clock_hours']=6.
        with patch.object(g.time,'monotonic',return_value=300.5):
            self.assertTrue(self.tick(300.5))
            self.assertEqual(6.,g.s['clock_hours'])
            g.director_tick()
        self.assertIsNone(g.council_pending)
        self.assertTrue(self.tick(301.))
        self.assertEqual(6.5,g.s['clock_hours'])

    def test_probe_thread_does_not_hold_game_clock(self):
        class Alive:
            def is_alive(self): return True
        g.brain_task=Alive()
        g.running=True
        g.clock_ref=1.
        self.assertTrue(self.tick(1.5))
        self.assertEqual(.5,g.s['clock_hours'])

    def test_live_delayed_gemma_manual_pause_and_resume(self):
        started=threading.Event()
        release=threading.Event()
        accepted=[]
        def delayed(job, data, send):
            started.set()
            if not release.wait(10): raise TimeoutError('test timeout')
            return 'stub valid response'
        def accept(job, raw):
            self.assertEqual('stub valid response',raw)
            accepted.append(g.s['clock_hours'])
            g.s['next_plan']=1000
        def wait_for(predicate, timeout=4.):
            until=time.monotonic()+timeout
            while time.monotonic()<until:
                found=predicate()
                if found: return found
                time.sleep(.06)
            self.fail('Timed out waiting for state')
        with patch.object(g,'monitor56',lambda _now:None), patch.object(g,'plan501',delayed), patch.object(g,'accept_plan',accept):
            with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
                gt=threading.Thread(target=g.loop,daemon=True)
                ht=threading.Thread(target=server.serve_forever,daemon=True)
                gt.start(); ht.start()
                url=f'http://127.0.0.1:{server.server_address[1]}'
                def state():
                    with urlopen(url+'/state',timeout=3.) as r:
                        return json.load(r)
                def post(path, **data):
                    with urlopen(Request(url+path,data=json.dumps(data).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=3.) as r:
                        return r.status
                try:
                    self.assertEqual(204,post('/start'))
                    self.assertTrue(started.wait(3.))
                    with g.lock:
                        mark=g.council_pending['clock53']
                        g.s['clock_hours']=mark+5.9999
                    def holding():
                        st=state()
                        return st if st.get('waiting_clock53') else None
                    held=wait_for(holding)
                    self.assertEqual(mark+6.,held['clock_hours'])
                    self.assertIn('часы ждут',held['sync_status'])
                    time.sleep(.4)
                    self.assertEqual(mark+6.,state()['clock_hours'])
                    self.assertEqual(200,post('/speed',speed=2))
                    self.assertGreater(wait_for(lambda:state()['clock_hours']-mark if state()['clock_hours']>mark+6.2 else False),6.2)
                    self.assertEqual(204,post('/stop'))
                    paused=state()['clock_hours']
                    self.assertEqual(200,post('/speed',speed=0))
                    self.assertEqual(0,len(accepted))
                    release.set()
                    wait_for(lambda:len(accepted)==1)
                    self.assertEqual(paused,accepted[0])
                    time.sleep(.35)
                    self.assertEqual(paused,state()['clock_hours'])
                    self.assertEqual(204,post('/start'))
                    wait_for(lambda:state()['clock_hours']>paused+.17)
                    self.assertEqual(204,post('/stop'))
                    self.assertLess(state()['clock_hours']-paused,1.1)
                    self.assertEqual(1,len(accepted))
                finally:
                    release.set()
                    g.shutdown_requested.set()
                    gt.join(2.)
                    server.shutdown()
                    ht.join(2.)
                    worker = g.brain_task
                    if worker is not None:
                        worker.join(2.)
                        self.assertFalse(worker.is_alive(), 'Delayed Gemma worker did not stop')
                    self.assertFalse(gt.is_alive(), 'World loop did not stop')
                    self.assertFalse(ht.is_alive(), 'HTTP server did not stop')


    def test_manual_to_auto_over_council_budget_no_rewind(self):
        g.running = True
        g.clock_ref = 100.
        g.council_pending = dict(clock53=0., start=100., stage='test', result=queue.Queue())
        g.s.update(auto51=False, speed=2, clock_hours=5.75)
        with patch.object(g.time, 'monotonic', return_value=101.):
            self.assertTrue(self.tick(101.))
        self.assertAlmostEqual(7.75, g.s['clock_hours'])

        g.s['auto51'] = True
        for now in (101.1, 101.2, 101.3):
            self.assertTrue(self.tick(now))
            self.assertTrue(g.council_clock_held53())
            self.assertAlmostEqual(7.75, g.s['clock_hours'])

        g.council_pending = None
        with patch.object(g.time, 'monotonic', return_value=101.8):
            self.assertTrue(self.tick(101.8))
        self.assertAlmostEqual(8.25, g.s['clock_hours'])

if __name__=='__main__':
    unittest.main(verbosity=2)
