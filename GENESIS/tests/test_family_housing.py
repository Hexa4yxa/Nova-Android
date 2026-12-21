"""Run: NOVA_HOUSING_SOURCE=baseline/NOVA60.py python3 test_housing.py (regression fails);
python3 test_housing.py (patched suite passes). No phone/Gemma/save paths used."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen

_home=tempfile.TemporaryDirectory(prefix='nova-housing-import-')
os.environ['HOME']=_home.name
source=Path(os.environ.get('NOVA_HOUSING_SOURCE','candidate/NOVA60.py')).resolve()
spec=importlib.util.spec_from_file_location('nova_housing',source)
g=importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
fixture=g.load(reset=True)

class Housing(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='nova-housing-fixture-')
        self.addCleanup(self.tmp.cleanup)
        g.P=Path(self.tmp.name)/'test-save.json'
        g.AUDIT=Path(self.tmp.name)/'test-audit.jsonl'
        g.s=copy.deepcopy(fixture)
        g.running=g.busy=False
        g.error=''
        g.state_cache=None
        g.state_cache_at=0
        g.s.update(done=True,houses=1,house_levels=[1],food=150,gemma_enabled=False,
                   next_id=20,birth_rate=5,clock_hours=0.,day=0,expand=True,progress=11,
                   frame58=True,defense=False,threat=0,damage=0)
    def person(self,i,sex,home,age=29,partner=None,parents=()):
        p=copy.deepcopy(fixture['people'][0])
        p.update(id=i,name=f'Семья {i}',age=age,sex=sex,parents=list(parents),
                 partner=partner,home=home,health=100,hunger=0,energy=100,carry=0,
                 birth_day=-10,role='строитель' if i==1 else 'ученик' if age<16 else 'лесоруб')
        return p
    def split_waitlist(self):
        people=[self.person(1,'f',0,partner=2),self.person(2,'m',0,partner=1),
                self.person(3,'f',None,partner=4),self.person(4,'m',None,partner=3),
                self.person(5,'m',None,age=8,parents=(3,4))]
        g.s['people']=people
        return people
    def finish(self, people):
        before=g.s['births']
        people[0].update(carry=1,cargo_role='строитель')
        with patch.object(g.random,'random',side_effect=AssertionError('building changed conception odds')):
            result=g.apply(people[0],'build','Строить')
        g.assign_homes()  # production step performs its routine post-action update
        self.assertEqual(before,g.s['births'])
        self.assertFalse(any(p.get('pregnancy52') for p in people))
        return result
    def test_completed_house_reunites_waiting_family_only(self):
        people=self.split_waitlist()
        self.assertTrue(g.birth_block(people[2],people[3]))
        self.assertIn('Дом готов', self.finish(people))
        self.assertEqual([0,0,1,1,1],[p['home'] for p in people])
        self.assertEqual('',g.birth_block(people[2],people[3]))
        log=g.s['log'][:]
        self.assertTrue(any('Семья 3 и Семья 4' in line and 'ограничение снято' in line for line in log))
        for _ in range(10):
            g.assign_homes()
            self.assertEqual([0,0,1,1,1],[p['home'] for p in people])
        self.assertEqual(log,g.s['log'])
        g.save()
        disk=g.P.read_bytes()
        g.s=g.load()
        g.assign_homes()
        self.assertEqual([0,0,1,1,1],[p['home'] for p in g.s['people']])
        self.assertEqual(disk,g.P.read_bytes())
    def test_build_does_not_bypass_original_family_gates(self):
        for changes, expected in [
            ({'food':3},'Мало еды на семью'),
            ({'threat':2},'Опасно для семьи'),
            ({'birth_rate':0},'Новые зачатия на паузе'),
            ({'health':69},'Родителям нужно восстановить здоровье'),
            ({'hunger':70},'Родители голодны'),
            ({'birth_day':0},'Восстановление после рождения'),
        ]:
            with self.subTest(changes=changes):
                self.setUp()
                people=self.split_waitlist()
                who=people[2] if next(iter(changes)) in ('health','hunger','birth_day') else g.s
                who.update(changes)
                self.finish(people)
                self.assertTrue(g.birth_block(people[2],people[3]).startswith(expected))
                self.assertFalse(any('Семья 3 и Семья 4' in line and 'ограничение снято' in line for line in g.s['log']))
    def test_occupied_family_home_still_has_housing_need(self):
        people=[self.person(1,'f',0,partner=2),self.person(2,'m',0,partner=1),
                self.person(3,'m',0,age=8,parents=(1,2)),self.person(4,'m',0),
                self.person(5,'f',1,partner=6),self.person(6,'m',1,partner=5)]
        g.s.update(houses=2,house_levels=[1,1],people=people)
        self.assertEqual('Нет места в семейном доме',g.birth_block(*people[:2]))
        self.assertTrue(g.need_housing())
        self.finish(people)
        self.assertEqual([2,2,2,0,1,1],[p['home'] for p in people])
        self.assertEqual('',g.birth_block(*people[:2]))
    def test_second_floor_checks_bad_home_ids_and_updates_same_family(self):
        people=self.split_waitlist()
        people[2]['home']=people[3]['home']=999
        g.s.update(expand=False,progress=0,community_build={'kind':'floor','home':0,'cost':8,'progress':7})
        # The original old save can contain a stale house index.
        self.assertTrue(g.birth_block(people[2],people[3]))
        self.finish(people)
        self.assertEqual([2],g.s['house_levels'])
        self.assertEqual([0,0,0,0,0],[p['home'] for p in people])
        self.assertEqual('',g.birth_block(people[2],people[3]))
    def test_pregnancy_counts_a_bed(self):
        people=self.split_waitlist()
        people[0]['pregnancy52']=dict(due=120,father=2,name=people[1]['name'])
        people[4].update(home=0,parents=[1,2])
        g.assign_homes()
        self.assertEqual([0,0,None,None,0],[p['home'] for p in people])
        self.assertEqual(4,sum(1+bool(p.get('pregnancy52')) for p in people if p['home']==0))
    def test_real_http_step_completes_and_reports(self):
        people=self.split_waitlist()
        people[0].update(carry=1,cargo_role='строитель')
        with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
            server.timeout=2
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            url=f'http://127.0.0.1:{server.server_address[1]}'
            try:
                with urlopen(Request(url+'/step',data=b'',method='POST'),timeout=5) as r:
                    self.assertEqual(204,r.status)
                with urlopen(url+'/state',timeout=5) as r:
                    state=json.load(r)
                self.assertEqual(1.,state['clock_hours'])
                self.assertEqual(2,state['houses'])
                self.assertEqual([0,0,1,1,1],[p['home'] for p in state['people']])
                self.assertTrue(any('Условия выполнены' in line and 'Семья 3' in line for line in state['families59']))
            finally:
                server.shutdown()
                thread.join()

if __name__=='__main__':
    unittest.main(verbosity=2)
