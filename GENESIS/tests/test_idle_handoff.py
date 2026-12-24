"""GENESIS 0.61 points 5–6, against isolated v60 + housing + clock.
Run here: python3 test_idle_handoff.py
Set NOVA_IDLE_SOURCE=../genesis61_time/combined/NOVA60.py for before cases.
"""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen

initial=tempfile.TemporaryDirectory(prefix='nova-idle-import-')
os.environ['HOME']=initial.name
source=Path(os.environ.get('NOVA_IDLE_SOURCE','candidate/NOVA60.py')).resolve()
spec=importlib.util.spec_from_file_location('nova_idle',source)
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
fixture=g.load(reset=True)

class IdleHandoff(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='nova-idle-fixture-')
        self.addCleanup(tmp.cleanup)
        g.P=Path(tmp.name)/'test-save.json'
        g.AUDIT=Path(tmp.name)/'test-audit.jsonl'
        g.s=copy.deepcopy(fixture)
        g.s.update(gemma_enabled=False,clock_hours=28.,day=1,done=True,houses=2,
            house_levels=[2,2],fence=16,gate=True,gate_closed=False,
            expand=False,progress=0,frame58=False,food=100,wood=0,boards=25,
            trees=30,threat=0,damage=0,next_plan=1000,candidate=None,focus58='Клей')
        g.s['stock58']['Клей']=1
        g.running=g.busy=False
        g.error=''
        g.council_pending=g.brain_task=g.brain_transport=None
        g.state_cache=None; g.state_cache_at=0.
        self.p=next(p for p in g.s['people'] if p['role']=='строитель')
        self.p.update(energy=75,health=100,hunger=10)
        g.assign_homes()

    def plan(self,p,order):
        g.s['gemma_enabled']=True
        g.s['director']=dict(id=1,until53=g.s['clock_hours']+10,focus='Снабжение',
            work=0,life=0,workers=[],actions={},other=0,idle=0,hits=0,effects={})
        p.update(order=order,round=1,stamp=list(g.signature(p)),order_source52='Gemma',hits=0)

    def test_healthy_builder_gets_logs_then_physically_delivers(self):
        g.step(resident_id=self.p['id'])
        self.assertFalse(g.error,g.error)
        self.assertEqual(29,g.s['trees'])
        self.assertEqual(0,g.s['wood'])
        self.assertEqual('строитель',self.p['role'])
        self.assertEqual('лесоруб',self.p['cargo_role'])
        mass=self.p['carry']
        self.assertGreater(mass,0)
        g.step(resident_id=self.p['id'])
        self.assertFalse(g.error,g.error)
        self.assertEqual(mass,g.s['wood'])
        self.assertEqual(0,self.p['carry'])
        self.assertEqual('строитель',self.p['role'])

    def test_ready_worker_practises_once_instead_of_rest_if_stocks_full(self):
        g.s.update(wood=50,boards=60)
        prior=self.p['skill'].get('строитель',0)
        g.step(resident_id=self.p['id'])
        self.assertFalse(g.error,g.error)
        self.assertGreater(self.p['skill'].get('строитель',0),prior)
        held=self.p['skill']['строитель']
        g.step(resident_id=self.p['id'])
        self.assertFalse(g.error,g.error)
        self.assertEqual(held,self.p['skill']['строитель'])

    def test_normal_recovery_and_day_off_not_overridden(self):
        for conditions,label in [({'energy':24},'Отдохнуть'),({'hunger':70},'Поесть')]:
            with self.subTest(conditions=conditions):
                self.setUp()
                self.p.update(conditions)
                g.step(resident_id=self.p['id'])
                self.assertIn(label,self.p['action'])
                self.assertEqual(30,g.s['trees'])
        self.setUp()
        g.s['day']=(-self.p['id']-1)%7
        g.assign_homes()
        self.assertTrue(self.p['day_off'])
        g.step(resident_id=self.p['id'])
        self.assertIn('Выходной',self.p['action'])
        self.assertEqual(30,g.s['trees'])

    def test_caregiver_and_normal_mealtime_remain_protected(self):
        self.p.update(caregiver=True)
        self.assertEqual('care',g.options(self.p)[0][0])
        g.s['clock_hours']=30. # 12:00, scheduled lunch
        self.p.update(caregiver=False,hunger=38)
        self.assertEqual(['eat'],[v[0] for v in g.options(self.p)])

    def test_valid_real_gemma_rest_remains_at_energy_75(self):
        self.plan(self.p,'отдых')
        g.step(resident_id=self.p['id'])
        self.assertFalse(g.error,g.error)
        self.assertEqual(30,g.s['trees'])
        self.assertIn('Отдохнуть',self.p['action'])
        self.assertIn('Gemma',self.p['last_reason'])
        self.assertEqual('отдых',self.p['order'])

    def test_mandatory_guard_never_becomes_plan_substitute(self):
        g.s.update(clock_hours=39.,threat=2,gate_closed=True,watch=0)
        q=g.duty_guard()
        self.plan(q,'снабжение')
        self.assertEqual([('guard','Ночное дежурство','site')],g.options(q))
        g.step(resident_id=q['id'])
        self.assertFalse(g.error,g.error)
        self.assertEqual('Ночное дежурство',q['action'])
        self.assertTrue(q['last_reason'].startswith('Правила'),q['last_reason'])
        self.assertEqual('снабжение',q['order'])
        self.assertEqual(0,q['hits'])
        self.assertGreater(g.s['watch'],g.s['clock_hours'])

    def test_real_http_step_runs_existing_relief(self):
        # /step permits only eligible ID modulo buckets in this game hour.
        g.s['clock_hours']=next(float(h) for h in (27,28,29) if (h+1)%3==self.p['id']%3)
        with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            url=f'http://127.0.0.1:{server.server_address[1]}'
            try:
                with urlopen(Request(url+'/step',data=b'',method='POST'),timeout=5) as r:
                    self.assertEqual(204,r.status)
                with urlopen(url+'/state',timeout=5) as r:
                    state=json.load(r)
                builder=next(p for p in state['people'] if p['id']==self.p['id'])
                self.assertFalse(state['error'],state['error'])
                self.assertGreater(builder['carry'],0)
                self.assertEqual(29,state['trees'])
                self.assertEqual('строитель',builder['role'])
            finally:
                server.shutdown()
                thread.join()

if __name__=='__main__':
    unittest.main(verbosity=2)
