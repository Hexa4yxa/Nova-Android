"""Acceptance gate for the housing priority/queue candidate, not an end-to-end Gemma test.

Run on a disposable candidate:
  NOVA_STRATEGY_SOURCE=/path/NOVA61.py python3 test_housing_strategy_acceptance.py
Red baseline: the preliminary housing-strategy patch. Never load a real save.
"""
import copy
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest

scratch = tempfile.TemporaryDirectory(prefix='genesis-strategy-qa-')
os.environ['HOME'] = scratch.name
source = Path(os.environ['NOVA_STRATEGY_SOURCE']).resolve(strict=True)
spec = importlib.util.spec_from_file_location('genesis_strategy_qa', source)
g = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = g
spec.loader.exec_module(g)
g.save = lambda: None
g.audit_exchange = lambda *args: None
fixture = copy.deepcopy(g.s)


class StrategyAcceptance(unittest.TestCase):
    def setUp(self):
        g.s = copy.deepcopy(fixture)
        g.running = g.busy = False
        g.error = ''
        g.s.update(gemma_enabled=True, clock_hours=28., day=1, turn=1, done=True,
                   houses=1, house_levels=[1], fence=16, gate=True, gate_closed=False,
                   expand=False, progress=0, frame58=False, food=20, wood=20,
                   boards=0, trees=30, threat=0, damage=0, next_plan=1000,
                   candidate=None, focus58='Клей')
        g.s['stock58']['Клей'] = 1
        for i, q in enumerate(g.s['people']):
            q.update(health=100, energy=100, hunger=10, home=0 if i < 3 else None)

    def submit(self, goal, first, second):
        job, _ = g.make_request()
        values = [x[0] for x in job['fields']]
        values[:4] = [goal, 'отложить', 'пропуск', 'позже']
        values[5:8] = ['По нужде', first, second]
        choices = ['снабжение' if q['role'] == 'фермер' and 'снабжение' in opts else opts[0]
                   for q, opts in zip(g.s['people'], job['menus'])]
        g.accept_plan(job, [
            ' | '.join(values + ['Проверка плана.']),
            ' | '.join([goal] + choices + [next(iter(job['recipients'])), 'Проверь запасы.']),
        ])

    def step(self, role):
        q = next(q for q in g.s['people'] if q['role'] == role)
        g.step(resident_id=q['id'])
        self.assertFalse(g.error, g.error)
        return q

    def test_active_supply_plan_is_not_overridden_by_automatic_housing(self):
        self.assertTrue(g.need_housing())
        self.submit('Снабжение', 'Доставить еду', 'По профессии')
        self.step('фермер')
        self.assertFalse(g.s['expand'] or g.s['community_build'],
                         'Автоматика вытеснила действующий план снабжения')

    def test_obsolete_housing_does_not_block_food_already_delivered(self):
        self.submit('Снабжение', 'Доставить еду', 'По профессии')
        g.s.update(houses=3, house_levels=[2, 2, 2], expand=False,
                   community_build=None, queue59=['Начать жильё', 'Доставить еду'])
        for q in g.s['people']:
            q['home'] = 0
        self.assertFalse(g.need_housing())
        for _ in range(5):
            self.step('фермер')
        self.assertGreater(g.s['food'], 20)
        self.assertFalse(g.s['queue59'], g.s['queue59'])
        self.assertFalse(g.s['expand'] or g.s['community_build'])

    def test_accepted_housing_builds_using_transferred_boards(self):
        self.submit('Жильё', 'Начать жильё', 'Доставить еду')
        saw = carry = False
        for role in ['торговец', 'строитель', 'фермер', 'лесоруб'] * 24:
            wood, boards = g.s['wood'], g.s['boards']
            q = self.step(role)
            saw |= wood - g.s['wood'] == 2 and g.s['boards'] > boards
            carry |= role == 'строитель' and q['carry'] > 0 and boards - g.s['boards'] == q['carry']
            if g.s['house_levels'][0] == 2 or g.s['houses'] > 1:
                break
        self.assertTrue(saw, 'Не было распила с расходом брёвен')
        self.assertTrue(carry, 'Строитель не получил доски со склада')
        self.assertTrue(g.s['house_levels'][0] == 2 or g.s['houses'] > 1, 'Жилой проект не завершился')


    def test_binder_has_to_be_physically_gathered_delivered_and_crafted(self):
        for q in g.s['people']:
            q['home'] = 0
        g.s['stock58'].update({'Клей': 0, 'Смола': 0, 'Топор': 1, 'Нож': 1})
        self.submit('Жильё', 'Начать жильё', 'Доставить еду')
        self.assertEqual((g.qty58('Клей'), g.qty58('Смола')), (0, 0))
        harvest = unload = craft = frame = False
        for role in ['торговец', 'строитель', 'фермер', 'лесоруб'] * 36:
            resin, glue, wood, base = g.qty58('Смола'), g.qty58('Клей'), g.s['wood'], g.s['frame58']
            q = self.step(role)
            new_resin, new_glue = g.qty58('Смола'), g.qty58('Клей')
            if q.get('parcel58') == 'Смола' and q['carry'] > 0 and resin == 0:
                self.assertEqual((new_resin, new_glue), (0, 0))
                self.assertFalse(g.ready58('Каркас'))
                harvest = True
            if new_resin > resin:
                self.assertTrue(harvest)
                self.assertFalse(g.ready58('Каркас'))
                unload = True
            if new_glue > glue:
                self.assertTrue(unload)
                self.assertEqual((resin - new_resin, new_glue - glue), (2, 1))
                craft = True
            if not base and g.s['frame58']:
                self.assertTrue(craft)
                self.assertEqual((glue - new_glue, wood - g.s['wood']), (1, 6))
                frame = True
                break
        self.assertTrue(harvest and unload and craft and frame,
                        (harvest, unload, craft, frame, g.s['log'][:8]))

    def test_model_off_automatic_housing_remains_possible(self):
        self.submit('Снабжение', 'Доставить еду', 'По профессии')
        g.s['gemma_enabled'] = False
        self.assertTrue(g.need_housing())
        for _ in range(4):
            self.step('фермер')
        self.assertTrue(g.s['expand'] or (g.s['community_build'] or {}).get('kind') == 'floor')

    def test_housing_focus_is_not_permission_to_build_when_step_is_food(self):
        for q in g.s['people']:
            q['home'] = 0
        self.assertTrue(g.need_housing())
        self.submit('Жильё', 'Доставить еду', 'По профессии')
        self.assertFalse(g.s['expand'] or g.s['community_build'])
        self.step('фермер')
        self.assertFalse(g.s['expand'] or g.s['community_build'])

    def test_unrelated_automatic_school_not_regressed(self):
        g.s.update(houses=2, house_levels=[2, 2], food=100)
        for q in g.s['people']:
            q['home'] = 0
        for n in (20, 21):
            q = copy.deepcopy(g.s['people'][0])
            q.update(id=n, age=10, partner=None, name=f'Ученик {n}', role='ученик', home=0)
            g.s['people'].append(q)
        self.assertFalse(g.need_housing())
        self.submit('Ремёсла', 'По профессии', 'По профессии')
        self.step('фермер')
        self.assertEqual('school', (g.s['community_build'] or {}).get('kind'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
