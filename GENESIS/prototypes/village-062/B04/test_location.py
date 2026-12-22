"""Reproduce B03's missing indoor state. A pass confirms the blocker, not entry.

Run with a composed B03 (or the same engine with the test map) as argument.
Only synthetic worlds are used. No server, saved player data or model required.
"""
import importlib.util
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


def boot(source, folder):
    spec = importlib.util.spec_from_file_location("location_game", source)
    game = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(game)
    assert game.P.parent == Path(folder)
    game.s["gemma_enabled"] = False
    return game


def location(person):
    return tuple(person[k] for k in ("home", "where", "x", "y", "target"))


def commit_and_reload(game, source, folder, label):
    turn = game.s["turn"]
    game.step(resident_id=3)
    assert not game.error and game.s["turn"] == turn + 1, game.error
    person = game.view()["people"][3]
    assert person["action"].startswith(label), person["action"]
    before = location(person)
    game.save()
    restarted = boot(source, folder)
    assert restarted.loaded_save62
    after = restarted.view()["people"][3]
    assert before == location(after) and after["action"] == person["action"]
    assert person.get("inside_home") == after.get("inside_home")
    print(person["action"], before, "reload OK")
    return restarted, before


def child(game, source, folder):
    game.s.update(houses=1, done=True, house_levels=[1], food=100)
    game.s["people"][3].update(role="ученик", age=9, parents=[0, 1], energy=95, hunger=0)
    game.assign_homes()
    # Same stock action code + destination. The label describes intent only.
    outside = "Играть возле дома"
    inside = "Играть дома до конца тревоги"
    for threat, label in ((0, outside), (1, inside), (0, outside)):
        game.s["threat"] = threat
        assert ("play", label, "home0") in game.options(game.s["people"][3])
        game, facts = commit_and_reload(game, source, folder, label)
        assert facts == (0, "home0", *game.places["home0"], None)
        assert game.view()["people"][3].get("inside_home") == ("home0" if threat else None)


def builder(game, source, folder):
    game.s.update(houses=2, done=True, house_levels=[2, 2], food=100,
                  defense=True, gate=True, fence=16)
    game.assign_homes()
    person = game.s["people"][3]
    address = person["home"]
    worksite = 1 - address
    game.s["community_build"] = dict(kind="floor", home=worksite, cost=12,
                                     progress=0, level=3, name="Третий этаж")
    person.update(carry=4, cargo_role="строитель", hunger=0)
    game, site = commit_and_reload(game, source, folder, "Строить третий этаж")
    assert game.s["community_build"]["progress"] == 4
    assert site[:2] == (address, f"home{worksite}")
    assert game.view()["people"][3].get("inside_home") is None
    game.s["people"][3]["hunger"] = 70
    game, meal = commit_and_reload(game, source, folder, "Поесть")
    assert meal[:2] == (address, f"home{address}")
    assert game.view()["people"][3].get("inside_home") == f"home{address}"


def cancellation(game, source, folder):
    # Change the available actions between selection and the engine's validation.
    # The target can already point at the house while the committed place is outside.
    game.s.update(houses=1, done=True, house_levels=[1], food=100, threat=1)
    p = game.s["people"][3]
    p.update(role="ученик", age=9, parents=[0, 1], energy=95, hunger=0)
    game.assign_homes()
    before = location(game.view()["people"][3])
    turn = game.s["turn"]
    assert before[1] == "site" and game.options(p)[0][0] == "play"
    options = game.options
    pending = []

    def revalidate(resident):
        if game.active and resident is p:
            pending.append(location(game.view()["people"][3]))
            return []
        return options(resident)

    with patch.object(game, "options", revalidate):
        game.step(resident_id=3)
    assert pending == [(0, "site", *game.places["home0"], "home0")], pending
    assert not game.error and game.s["turn"] == turn and game.active is None
    assert location(game.view()["people"][3]) == before
    game.save()
    restored = boot(source, folder)
    assert restored.loaded_save62 and location(restored.view()["people"][3]) == before
    print("Cancelled home target", pending[0], "kept", before, "reload OK")


if __name__ == "__main__":
    source = Path(sys.argv[1]).resolve(strict=True)
    for check in (child, builder, cancellation):
        with TemporaryDirectory() as folder, patch.dict(os.environ, HOME=folder):
            game = boot(source, folder)
            assert not game.loaded_save62
            check(game, source, folder)
    print("PASS: indoor presence, outdoor work, cancellation and reload")
