"""Gate: python3 test_v60_compatibility.py path/to/NOVA60.py path/to/candidate.py.

Only uses a synthetic save written by v0.60 and a temporary HOME.
Does not run Termux, Gemma or touch a player's real save.
"""
import copy
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from unittest.mock import patch


def load_module(source, name, home):
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    with patch.object(Path, "home", return_value=home):
        spec.loader.exec_module(module)
    return module


def create_v60_state(base):
    world = base.load(reset=True)
    base.s = world
    world.update(day=752, clock_hours=18054.375, world_year=2, age_clock=24,
                 turn=5187, speed=.5, food=68, wood=17, boards=27, ore=6, iron=2,
                 knowledge=8, houses=2, house_levels=[1, 2], done=True,
                 progress=0, gemma_enabled=False, births=1, next_id=13)
    a, b, c, d = world["people"][:4]
    a.update(sex="f", age=29, age_days=77, partner=b["id"], home=0, birth_day=150,
             pregnancy52=dict(due=792, father=b["id"], name=b["name"]))
    b.update(sex="m", age=31, age_days=83, partner=a["id"], home=0)
    c["home"] = d["home"] = 1
    d.update(carry=3, cargo_role="строитель")
    world["people"].append(dict(copy.deepcopy(c), id=12, name="QA child", age=9,
                                age_days=45, role="ученик", partner=None,
                                parents=[a["id"], b["id"]], home=0, care_home=None))
    world["stock58"] = {"Камень": 9, "Клей": 4, "Нож": 1}
    world["known58"] = {"Смола": dict(day=200, name=a["name"])}
    world["regions"]["river"].update(found=True, remaining=2)
    saw = base.tech_recipe("saw")
    world["projects"] = [dict(saw, done=True, progress=3, archived=False,
                              id=b["id"], goal=saw["task"])]
    base.save()
    return world


def fingerprint(world):
    keys = ("day clock_hours world_year age_clock turn speed food wood boards ore iron "
            "knowledge houses house_levels births next_id stock58 known58 projects").split()
    fields = "name age age_days partner parents home pregnancy52 birth_day carry cargo_role".split()
    return ({k: world[k] for k in keys}, world["regions"]["river"],
            {p["id"]: {k: p.get(k) for k in fields} for p in world["people"]})


def check(old, new, home):
    base = load_module(old, "compat_v60", home)
    world = create_v60_state(base)
    source, initial = base.P, base.P.read_bytes()
    exe = home / ".termux/nova-farm-v60/NOVA60.py"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(old.read_bytes())
    button = home / ".shortcuts/NOVA-FARM"
    button.parent.mkdir()
    model = 'llama-server --host 127.0.0.1 --port 8090 &'
    button.write_text('#!/data/data/com.termux/files/usr/bin/bash\n# QA sentinel\n'
                      'if false; then\n  ' + model + '\nfi\n'
                      'python -u "$HOME/.termux/nova-farm-v60/NOVA60.py" &\n'
                      'am start -d http://127.0.0.1:8160\n')
    button.chmod(0o700)
    subprocess.run([sys.executable, str(new), "--install"],
                   env=os.environ | {"HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"},
                   check=True, timeout=15)
    sh = button.read_text()
    assert "# QA sentinel" in sh and model in sh, "Installer changed the Gemma part of the launcher"
    target = re.search(r'python(?:\s+-u)?\s+"\$HOME/([^"]+\.py)"', sh)
    assert target and (home / target[1]).read_bytes() == new.read_bytes(), "Shortcut still targets old code"
    ports = re.findall(r'NovaHTTPServer\(\("127\.0\.0\.1",\s*(\d+)\)', new.read_text())
    assert ports and f"http://127.0.0.1:{ports[-1]}" in sh, "Launcher port must match candidate server"
    if (home / target[1]) == exe and old.read_bytes() != new.read_bytes():
        assert any(f.read_bytes() == old.read_bytes() for f in exe.parent.glob("previous-game-*.py")), "Missing code backup"
    assert source.read_bytes() == initial, "Installer changed the v0.60 save"
    candidate = load_module(new, "compat_candidate", home)
    candidate.assign_homes()
    assert fingerprint(candidate.s) == fingerprint(world) and candidate.tech_active("saw"), "Migration lost saved state"
    assert source.read_bytes() == initial, "Loading changed the v0.60 save"
    candidate.save()
    if candidate.P != source:
        assert source.read_bytes() == initial, "Writing the new save changed the v0.60 save"
    reopened = load_module(new, "compat_reopened", home)
    reopened.assign_homes()
    assert fingerprint(reopened.s) == fingerprint(world) and reopened.tech_active("saw"), "Save/reopen changed state"
    print("PASS: launcher, port, code backup, v0.60 load/save, families, pregnancy, calendar, stock and technologies.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 test_v60_compatibility.py old/NOVA60.py candidate/NOVA61.py")
    with tempfile.TemporaryDirectory(prefix="genesis-compat-") as d:
        check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(d))
