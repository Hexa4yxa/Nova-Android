"""Offline reproduction of #42 with synthetic saves. Set NOVA_SOURCE to compare a base."""
import copy
import importlib.util
import json
import os
from itertools import product
from pathlib import Path
import tempfile
from threading import Thread
from urllib.request import Request, urlopen
import unittest
from unittest.mock import patch


def world(g, counts):
    s = g.load(reset=True)
    original = s['people']
    homes = [h for h, count in enumerate(counts) for _ in range(count)]
    s.update(houses=4, house_levels=[2]*4, done=True, expand=False,
             community_build=None, boards=41, food=165, wood=12, people=[],
             next_id=len(homes), birth_rate=5, gemma_enabled=True)
    for i, h in enumerate(homes):
        person = copy.deepcopy(original[i % 4])
        person.update(id=i, name=f'Житель{i}', age=25, health=100, hunger=0,
                      energy=95, home=h, partner=1-i if i < 2 else None, parents=[])
        s['people'].append(person)
    g.s = s
    return s


def split_household(g):
    s = world(g, [3, 4, 6, 6])
    father, mother, _, neighbour, *rest = s['people']
    mother['home'], neighbour['home'] = neighbour['home'], mother['home']
    for child in rest[:3]:
        child.update(age=9, role='ученик', parents=[101, 102])
    s.update(gemma_enabled=False, school=True)
    return s


def crafts(g):
    job, _ = g.make_request()
    strategy = [menu[0] for menu in job['fields']]
    strategy[0:4] = ['Ремёсла', 'отложить', 'пропуск', 'позже']
    strategy[5:8] = ['По нужде', 'По профессии', 'По профессии']
    orders = [menu[0] for menu in g.guidance50(job)]
    orders[0] = 'Ремёсла'
    g.accept_plan(job, (' | '.join(strategy + ['Дефицит жилья.']),
                        ' | '.join(orders + ['Действуй.'])))
    return json.loads(job['context'])


class FamilyCapacity(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        env = patch.dict(os.environ, HOME=home.name)
        env.start()
        self.addCleanup(env.stop)
        path = os.getenv('NOVA_SOURCE', Path(__file__).resolve().parents[1] / 'NOVA62.py')
        spec = importlib.util.spec_from_file_location('nova_under_test', path)
        self.g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.g)

    def test_safe_second_choice_before_ranking(self):
        g = self.g
        s = split_household(g)
        before = [p['home'] for p in s['people']]
        self.assertIn('дом №2', g.families59()[0])
        self.assertEqual([p['home'] for p in s['people']], before)
        g.community_plan()
        self.assertEqual([p['home'] for p in s['people']], [1, 1] + before[2:])
        self.assertFalse(g.birth_block(s['people'][1], s['people'][0]))

    def test_real_steps_leave_unrelated_children_in_place(self):
        g = self.g
        s = split_household(g)
        before = [p['home'] for p in s['people']]
        g.save()
        g.s = g.load()
        self.assertEqual([p['home'] for p in g.s['people']], before)
        for i in (0, 1, 4, 7):
            turn = g.s['turn']
            g.step(resident_id=i)
            self.assertFalse(g.error, g.error)
            self.assertEqual(g.s['turn'], turn + 1)
            self.assertEqual([p['home'] for p in g.s['people']], [1, 1] + before[2:])
        self.assertEqual(sum('семья заселилась' in line for line in g.s['log']), 1)
        self.assertFalse(any('дети останутся одни' in line for line in g.s['log']))

    def test_both_homes_need_their_only_adult(self):
        g = self.g
        s = split_household(g)
        for child in s['people'][2:4]:
            child.update(age=8, role='ученик')
        before = [p['home'] for p in s['people']]
        self.assertIn('дети останутся одни', g.families59()[0])
        for i in (0, 1, 4):
            g.step(resident_id=i)
            self.assertFalse(g.error, g.error)
            self.assertEqual([p['home'] for p in s['people']], before)
        self.assertFalse(any('семья заселилась' in line for line in s['log']))

    def test_three_vacancies_together(self):
        g = self.g
        s = world(g, [6, 6, 6, 3])
        a, b, *others = s['people']
        previous = [p['home'] for p in others]
        self.assertTrue(g.birth_block(b, a))
        context = crafts(g)
        self.assertEqual([context[k] for k in ('жителей','дома','мест','доски','еда','минимум_еды')],
                         [21, 4, 24, 41, 165, 42])
        self.assertEqual((a['home'], b['home']), (0, 0))
        g.community_plan()
        g.assign_homes()
        self.assertEqual((a['home'], b['home']), (3, 3))
        self.assertFalse(g.birth_block(b, a))
        self.assertEqual([p['home'] for p in others], previous)
        self.assertEqual((s['wood'], s['boards'], g.capacity()), (12, 41, 24))
        self.assertFalse(s['expand'] or s['community_build'])

    def test_three_vacancies_apart(self):
        g = self.g
        s = world(g, [6, 5, 5, 5])
        previous = [p['home'] for p in s['people']]
        crafts(g)
        g.community_plan()
        g.assign_homes()
        self.assertEqual([p['home'] for p in s['people']], previous)

        self.assertNotIn('Жилья хватает по числу мест', s['director']['fixes'])
        reason = next(line for line in s['director']['fixes'] if 'предел стройки' in line)
        for token in ('Житель1 и Житель0', 'Места в разных домах', 'Дом №1', '2/3', 'освободится место'):
            self.assertIn(token, reason)
        self.assertIn(reason, s['journal51'][0]['fixes'])
        self.assertIn(reason, g.journal_lines51())
        for _ in range(3):
            g.community_plan()
        self.assertEqual(s['log'].count(reason), 1)
        self.assertEqual((s['wood'], s['boards'], g.capacity()), (12, 41, 24))
        self.assertNotIn(g.HOUSE_STEP61, g.menu59())
        # Once a bed opens in this home there is no need to move at all.
        s['people'].pop(5)
        g.community_plan()
        self.assertFalse(g.birth_block(s['people'][1], s['people'][0]))
        self.assertNotIn(reason, g.families59())

    def test_existing_child_moves_with_both_parents_or_nobody_moves(self):
        g = self.g
        for free in (3, 4):
            with self.subTest(free=free):
                s = world(g, [6, 6, 6, 6-free])
                s['people'][2].update(age=4, parents=[0, 1], role='ученик')
                g.community_plan()
                g.assign_homes()
                expected = 3 if free == 4 else 0
                self.assertEqual([p['home'] for p in s['people'][:3]], [expected]*3)
                self.assertEqual(g.capacity(), 24)
                self.assertFalse(any(p.get('pregnancy52') for p in s['people']))

    def test_pregnancy_blocks_stale_offer(self):
        g = self.g
        s = world(g, [6, 6, 6, 3])
        self.assertIn('дом №4', crafts(g)['семья'])
        # The offer is advisory. A new reservation takes priority over that snapshot.
        s['people'][18]['pregnancy52'] = dict(due=60, father=19, name='Житель19')
        g.community_plan()
        self.assertEqual(s['people'][1]['home'], 0)
        self.assertEqual(g.housing_slots(s['people']), 22)
        self.assertIn('2/3', g.families59()[0])

    def test_do_not_move_the_last_adults_away_from_children(self):
        g = self.g
        s = world(g, [6, 6, 6, 3])
        for child in s['people'][2:6]:
            child.update(age=11, role='ученик')
        g.community_plan()
        self.assertEqual(s['people'][1]['home'], 0)
        self.assertTrue(any('дети останутся одни' in line for line in s['log']))

    def test_no_move_on_load_or_view_even_for_split_partners(self):
        g = self.g
        s = world(g, [6, 5, 5, 5])
        s['people'][1]['home'] = 1
        before = [p['home'] for p in s['people']]
        old = g.P.with_name('.nova_world_v61_mind.json')
        original = json.dumps(s).encode()
        old.write_bytes(original)
        g.s = g.load()
        g.view()
        g.make_request()
        self.assertEqual([p['home'] for p in g.s['people']], before)
        self.assertEqual(old.read_bytes(), original)
        self.assertFalse(g.P.exists())

    def test_actual_turn_and_save_do_not_repeat_the_move(self):
        g = self.g
        s = world(g, [6, 6, 6, 3])
        s.update(gemma_enabled=False, school=True)
        g.step(resident_id=0)
        self.assertFalse(g.error, g.error)
        self.assertEqual(s['people'][0]['home'], 3)
        g.save()
        g.s = g.load()
        g.community_plan()
        self.assertEqual(g.s['people'][1]['home'], 3)
        self.assertEqual(sum('семья заселилась' in msg for msg in g.s['log']), 1)

    def test_last_floor_reaches_cap_only_after_real_delivery(self):
        g = self.g
        s = world(g, [6, 6, 6, 3])
        s['house_levels'][3] = 1
        s['community_build'] = dict(kind='floor', home=3, cost=8, progress=6)
        crafts(g)
        self.assertEqual(s['director']['focus'], 'Ремёсла')
        self.assertEqual((g.capacity(), s['boards'], s['community_build']['progress']), (22, 41, 6))
        worker = s['people'][3]
        g.apply(worker, 'take', 'Забрать')
        self.assertEqual((worker['carry'], s['boards'], g.capacity()), (2, 39, 22))
        g.apply(worker, 'build', 'Строить')
        self.assertEqual((worker['carry'], s['boards'], g.capacity()), (0, 39, 24))
        self.assertIsNone(s['community_build'])
        g.community_plan()
        self.assertFalse(g.birth_block(s['people'][1], s['people'][0]))
        self.assertEqual((s['houses'], s['wood'], s['boards']), (4, 12, 39))

    def test_every_distribution_of_three_free_beds(self):
        # All 20 distributions, including a family already in a non-full home.
        g = self.g
        for vacancies in product(range(4), repeat=4):
            if sum(vacancies) != 3:
                continue
            with self.subTest(vacancies=vacancies):
                s = world(g, [6-n for n in vacancies])
                before = [p['home'] for p in s['people']]
                target = vacancies.index(3) if 3 in vacancies else 0
                for _ in range(2):
                    g.community_plan()
                    g.assign_homes()
                self.assertEqual([p['home'] for p in s['people']], [target]*2 + before[2:])
                blocked = vacancies[0] == 0 and 3 not in vacancies
                self.assertEqual(bool(g.birth_block(s['people'][1], s['people'][0])), blocked)
                self.assertEqual((s['wood'], s['boards'], s['food'], g.capacity()), (12, 41, 165, 24))

    def test_waiting_family_visible_even_if_another_pair_is_ready(self):
        g = self.g
        s = world(g, [6, 5, 5, 5])
        # Present a ready couple first in the list.
        a, b = s['people'][8:10]
        a['partner'], b['partner'] = b['id'], a['id']
        s['people'] = s['people'][6:] + s['people'][:6]
        self.assertFalse(g.birth_block(b, a))
        self.assertIn('Места в разных домах', crafts(g)['семья'])

    def test_no_move_during_threat_or_pause(self):
        g = self.g
        for condition in (dict(threat=1), dict(birth_rate=0), dict(food=2)):
            with self.subTest(condition=condition):
                s = world(g, [6, 6, 6, 3])
                s.update(condition)
                g.community_plan()
                self.assertEqual(s['people'][0]['home'], 0)


    def test_parented_child_and_neighbours_stay_supervised_across_real_steps(self):
        g=self.g
        s=split_household(g)
        s['people'][4].update(parents=[0,1])
        for i in (19,20):
            neighbour=copy.deepcopy(s['people'][7])
            neighbour.update(id=i,name=f'Житель{i}',home=0,partner=None,parents=[])
            s['people'].append(neighbour)
        s['next_id']=21
        before=[r['home'] for r in s['people']]
        self.assertEqual(g.capacity(),24)
        self.assertEqual(g.housing_slots(s['people']),21)
        self.assertIsNone(g.third_floor_site61())
        self.assertIn('дом №2',g.families59()[0])
        for pid in (0,1,4,7):
            g.step(resident_id=pid)
            self.assertFalse(g.error,g.error)
            self.assertEqual([r['home'] for r in s['people']],[1]+before[1:])
            self.assertFalse(g.s['community_build'] and g.s['community_build'].get('level')==3)
        self.assertEqual(sum('семья заселилась' in msg for msg in s['log']),1)

    def test_verified_24_occupied_ready_blocked_and_in_progress(self):
        g=self.g
        s=world(g,[6,6,6,6])
        before=[r['home'] for r in s['people']]
        self.assertEqual(g.housing_plan61(),('third_floor',0))
        self.assertIn('можно начать третий этаж',g.families59()[0])
        self.assertNotIn('предел стройки',g.families59()[0].lower())
        self.assertIn(g.HOUSE_STEP61,g.menu59())
        self.assertEqual([r['home'] for r in s['people']],before)
        self.assertEqual((s['boards'],s['food'],s['wood']),(41,165,12))
        s['boards']=11
        self.assertIsNone(g.housing_plan61())
        self.assertIn('свободно досок 11 из 12',g.families59()[0])
        self.assertNotIn(g.HOUSE_STEP61,g.menu59())
        self.assertIn('не хватает свободных досок: 1',json.loads(g.make_request()[0]['context'])['новое_жильё'])
        s['boards']=41;s['threat']=1
        self.assertIsNone(g.housing_plan61())
        self.assertIn('обезопасить',g.families59()[0])
        self.assertIn('обезопасить',json.loads(g.make_request()[0]['context'])['новое_жильё'])
        s['threat']=0;s['community_build']=dict(kind='floor',level=3,home=0,cost=12,progress=4)
        self.assertIn('4/12',g.families59()[0])
        g.community_plan()
        self.assertEqual([r['home'] for r in s['people']],before)
        self.assertEqual(s['community_build']['progress'],4)
        self.assertEqual((s['boards'],s['food'],s['wood']),(41,165,12))

    def test_24_people_does_not_mean_24_valid_addresses(self):
        g=self.g
        s=world(g,[6,6,6,6])
        for bad in (None,False,7,0):
            with self.subTest(address=bad):
                s['people'][-1]['home']=bad
                self.assertEqual(len(s['people']),24)
                self.assertIsNone(g.third_floor_site61())
                self.assertIsNone(g.housing_plan61())
                self.assertNotIn(g.HOUSE_STEP61,g.menu59())

    def test_legacy_queued_roof_with_shortage_preserves_useful_followup(self):
        g=self.g
        s=world(g,[6,6,6,6])
        crafts(g)
        before=[r['home'] for r in s['people']]
        s['boards']=11;s['queue59']=[g.HOUSE_STEP61,'Доставить еду']
        g.direct59(s['director'])
        self.assertEqual(s['queue59'],['Доставить еду'])
        self.assertIn('Третий этаж отложен · свободно досок 11 из 12',s['last59'])
        self.assertFalse(s['community_build'])
        self.assertEqual((s['boards'],s['food'],s['wood']),(11,165,12))
        self.assertEqual([r['home'] for r in s['people']],before)


    def test_restore_route_keeps_21_addresses_until_first_real_turn(self):
        g=self.g
        state=world(g,[6,6,6,3])
        state.update(gemma_enabled=False, school=True, clock_hours=1., next_plan=1000)
        before=[r['home'] for r in state['people']]
        backup=g.P.with_name('.nova_world_v62_mind_backup.json')
        backup.write_text(json.dumps(state),encoding='utf-8')
        exact=backup.read_bytes()
        g.s=g.load(reset=True)
        with g.NovaHTTPServer(('127.0.0.1',0),g.H) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            url=f'http://127.0.0.1:{server.server_address[1]}'
            def get():
                with urlopen(url+'/state',timeout=5) as response:return json.load(response)
            def post(path):
                with urlopen(Request(url+path,data=b'',method='POST'),timeout=5) as response:return response.status
            try:
                self.assertEqual(post('/restore'),200)
                frozen=g.P.read_bytes()
                self.assertEqual([r['home'] for r in get()['people']],before)
                self.assertEqual(g.P.read_bytes(),frozen)
                self.assertEqual(post('/step'),204)
                self.assertEqual([r['home'] for r in get()['people']],[3,3]+before[2:])
                self.assertEqual(backup.read_bytes(),exact)
            finally:server.shutdown();thread.join()


if __name__ == '__main__':
    unittest.main()
