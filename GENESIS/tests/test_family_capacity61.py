"""Offline reproduction of #42 with synthetic saves. Set NOVA_SOURCE to compare a base."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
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
        path = os.getenv('NOVA_SOURCE', Path(__file__).resolve().parents[1] / 'NOVA61.py')
        spec = importlib.util.spec_from_file_location('nova_under_test', path)
        self.g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.g)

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
        self.assertIn('Житель1', ' '.join(s['director']['fixes']))
        self.assertNotIn('Жилья хватает по числу мест', s['director']['fixes'])


if __name__ == '__main__':
    unittest.main()
