"""Fictional wolf raid game calendar. Always uses disposable world fixtures."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request,urlopen

sandbox=tempfile.TemporaryDirectory(prefix='genesis-wolf-watch-')
os.environ['HOME']=sandbox.name
p=Path(os.environ['NOVA_WOLF_SOURCE']).resolve(strict=True)
spec=importlib.util.spec_from_file_location('wolf_watch_candidate',p)
g=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=g
spec.loader.exec_module(g)
world=copy.deepcopy(g.s)
g.save=lambda:None
g.audit_exchange=lambda *args:None

class WatchBoundary(unittest.TestCase):
    def setUp(self):
        g.s=copy.deepcopy(world)
        g.running=g.busy=False
        g.error=''
        g.council_pending=g.brain_task=g.brain_transport=None
        g.state_cache=None
        g.state_cache_at=0
        g.s.update(gemma_enabled=False,clock_hours=14.,day=0,turn=0,done=True,houses=1,house_levels=[1],
                   food=100,wood=20,boards=38,defense=True,fence=16,gate=True,gate_closed=False,
                   damage=0,watch=0,fire=0,birth_rate=0,expand=False,community_build=None)
        self.guard=next(q for q in g.s['people'] if q['id']%3==0)
        for resident in g.s['people']:
            resident.update(health=100 if resident is self.guard else 60,hunger=5,energy=100,home=0)

    def raid(self,h,watch,*,ident=True,fire=0):
        g.s.update(clock_hours=float(h),threat=3,gate_closed=True,watch=watch,
                   watch_id=self.guard['id'] if ident else None,fire=fire)
        g.clock_boundary(h,False)

    def test_both_arrivals_count_exact_watch_and_not_expired_watch(self):
        for h in (18,21):
            with self.subTest(raid_hour=(h+6)%24):
                self.setUp()
                self.raid(h,h)
                self.assertEqual(0,g.s['damage'])
                self.assertEqual((100,20,38),(g.s['food'],g.s['wood'],g.s['boards']))
                self.assertFalse(g.wolves_held_outside61(), 'family safety must still treat an ended shift as ended')
                self.raid(h,h-0.01)
                self.assertEqual(1,g.s['damage'])
                self.assertEqual((100,20,38),(g.s['food'],g.s['wood'],g.s['boards']))

    def test_invalid_guard_or_unmanned_wall_never_protects(self):
        for bad in ('unmanned','dead','child','caregiver','away'):
            with self.subTest(bad=bad):
                self.setUp()
                if bad=='dead':self.guard['health']=0
                if bad=='child':self.guard['age']=15
                if bad=='caregiver':self.guard['caregiver']=True
                if bad=='away':g.s['expedition']=dict(id=self.guard['id'],region='river',stage='out',cargo=0)
                self.raid(18,18 if bad=='unmanned' else 20,ident=bad!='unmanned')
                self.assertEqual(1,g.s['damage'])

    def test_fire_and_breach_keep_existing_rules(self):
        self.raid(18,0,ident=False,fire=18)
        self.assertEqual(1,g.s['damage'])
        self.raid(21,0,ident=False,fire=22)
        self.assertEqual(1,g.s['damage'])
        g.s['fence']=12
        self.raid(21,0,ident=False)
        self.assertEqual(98,g.s['food'])
        self.assertEqual(38,g.s['boards'])

    def test_real_calendar_preserves_threat_and_avoids_repair_loop(self):
        pick=g.random.choice
        with patch.object(g.random,'choice',side_effect=lambda seq:3 if seq==[0,0,1,2,3] else pick(seq)):
            for _ in range(8):
                g.advance_clock(1,rate=1,work=True)
        self.assertFalse(g.error,g.error)
        self.assertEqual(3,g.s['threat'])
        self.assertEqual(0,g.s['damage'])
        self.assertEqual((100,20,38),(g.s['food'],g.s['wood'],g.s['boards']))
        self.assertEqual(3,sum('Ночное дежурство' in line for line in g.s['log']))
        self.assertEqual(2,sum('Волки держатся вдали' in line for line in g.s['log']))
        self.assertEqual(24.,g.s['watch'])
        g.advance_clock(2,rate=1,work=False)
        self.assertEqual(0,g.s['threat'])
        self.assertFalse(g.s['gate_closed'])

    def test_real_http_step_at_midnight(self):
        g.s.update(clock_hours=17.,gate_closed=True,threat=2,watch=18,watch_id=self.guard['id'])
        with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            url=f'http://127.0.0.1:{server.server_address[1]}'
            try:
                with urlopen(Request(url+'/step',data=b'',method='POST'),timeout=5) as r:
                    self.assertEqual(204,r.status)
                with urlopen(url+'/state',timeout=5) as r:
                    state=json.load(r)
                self.assertEqual(18.,state['clock_hours'])
                self.assertEqual(2,state['threat'])
                self.assertEqual(0,state['damage'])
                self.assertEqual(38,state['boards'])
            finally:
                server.shutdown()
                worker.join()

    def test_repair_spends_real_boards(self):
        g.s.update(damage=2,clock_hours=4.,focus58='Запас есть')
        builder=next(r for r in g.s['people'] if r['role']=='строитель')
        builder['health']=100
        self.assertIn('take',{x[0] for x in g.options(builder)})
        g.apply(builder,'take','Забрать доски')
        self.assertEqual(36,g.s['boards'])
        self.assertEqual(2,builder['carry'])
        g.apply(builder,'build','Строить')
        self.assertEqual(0,g.s['damage'])
        self.assertEqual(36,g.s['boards'])
        self.assertEqual(0,builder['carry'])

if __name__=='__main__':
    unittest.main(verbosity=2)
