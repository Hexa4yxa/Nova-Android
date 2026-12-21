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


if __name__ == '__main__':
    unittest.main(verbosity=2)
