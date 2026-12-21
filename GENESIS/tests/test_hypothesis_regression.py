"""Developer-only, reproducible invariants against the actual GENESIS sim."""
import copy, importlib.util, os, sys
from pathlib import Path
from unittest.mock import patch

from hypothesis import given, settings, strategies as st

path = Path(os.environ['NOVA_HYPOTHESIS_SOURCE']).resolve(strict=True)
spec = importlib.util.spec_from_file_location('genesis_property_game', path)
g = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = g
with patch.object(Path, 'home', return_value=Path('/__genesis_qa_no_real_save__')):
    spec.loader.exec_module(g)
initial = g.load(reset=True)
person = initial['people'][0]
cfg = settings(max_examples=100, derandomize=True, database=None, deadline=None)
family = st.tuples(st.booleans(), st.booleans())  # dependent child, existing pregnancy


def make_world(settled, waiting, large):
    s = copy.deepcopy(initial)
    levels = [2 if large else 1] * len(settled) + ([2] if large else [])
    s.update(houses=len(levels), house_levels=levels, people=[], done=True,
             food=95, wood=19, boards=11, birth_rate=5)
    g.s = s
    for i, (child, pregnant) in enumerate(settled + waiting):
        home = i if i < len(settled) else None
        a = 10+i*4
        mom = dict(copy.deepcopy(person), id=a, partner=a+1, sex='f', age=28,
                   home=home, parents=[], health=100, hunger=0)
        dad = dict(copy.deepcopy(person), id=a+1, partner=a, sex='m', age=31,
                   home=home, parents=[], health=100, hunger=0)
        if pregnant:
            mom['pregnancy52'] = dict(due=120, father=a+1, name='Partner')
        s['people'] += [mom, dad]
        if child:
            s['people'].append(dict(copy.deepcopy(person), id=a+2, partner=None,
                                    role='ученик', age=8, home=home, parents=[a, a+1]))
    return s


@cfg
@given(st.lists(family, min_size=1, max_size=3), st.lists(family, min_size=1, max_size=3),
       st.booleans(), st.booleans())
def test_allocation_reserves_beds_and_keeps_settled_families(settled, waiting, large, reverse):
    s = make_world(settled, waiting, large)
    protected = {p['id']: p['home'] for p in s['people'] if p['home'] is not None}

    def family_state():
        return {p['id']: (p['partner'], tuple(p['parents']), p.get('pregnancy52')) for p in s['people']}

    def resources():
        return {k: s[k] for k in ('food', 'wood', 'boards', 'births', 'stock58')}

    before, stock = copy.deepcopy(family_state()), copy.deepcopy(resources())
    if reverse:
        s['people'].reverse()
    g.assign_homes()
    first = {p['id']: p['home'] for p in s['people']}
    assert all(h is None or type(h) is int and 0 <= h < s['houses'] for h in first.values())
    for h in range(s['houses']):
        assert sum(1+bool(p.get('pregnancy52')) for p in s['people'] if p['home'] == h) <= g.capacity(h)
    assert {pid: first[pid] for pid in protected} == protected
    assert family_state() == before and resources() == stock
    g.assign_homes()
    assert first == {p['id']: p['home'] for p in s['people']}


@cfg
@given(st.sampled_from((.25, .5, 1, 2, 4)), st.lists(st.integers(0, 8), min_size=1, max_size=24))
def test_calendar_is_independent_of_tick_partition(rate, eighth_seconds):
    fresh = copy.deepcopy(initial)
    fresh.update(day=0, clock_hours=0, age_clock=0, world_year=0, birth_rate=0)

    def advance(parts):
        g.s = copy.deepcopy(fresh)
        with patch.object(g.random, 'random', return_value=.99):
            for p in parts:
                g.advance_clock(p/8, rate=rate, work=False)
        return tuple(g.s[k] for k in ('clock_hours', 'day', 'age_clock', 'world_year'))

    whole = advance([sum(eighth_seconds)])
    assert advance(eighth_seconds) == whole
    assert whole[0] == rate*sum(eighth_seconds)/8
    assert whole[1] == int(whole[0])//24


if __name__ == '__main__':
    test_allocation_reserves_beds_and_keeps_settled_families()
    test_calendar_is_independent_of_tick_partition()
    print('PASS: two deterministic Hypothesis properties (up to 100 examples each).')
