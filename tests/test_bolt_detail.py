"""
drafter.steel connection detail helpers (steel S4.17, 2026-12-17): hatched cut steel, nuts, washers and threads as real parts.
The engine opens its drawing at import, so the parts are drawn in a child process (as test_weld_symbol.py).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}

SCRIPT = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from drafter import steel
from drafter.steel import *
import ezdxf
before = sorted(l.dxf.name for l in doc.layers)
P = lambda x, y: (x, y)
def points(f):
    sp = ezdxf.new().modelspace(); r = f(sp); o = []
    for e in sp:
        t = e.dxftype()
        o.append([t, e.dxf.layer, [list(e.dxf.start)[:2], list(e.dxf.end)[:2]] if t == "LINE" else [list(p[:2]) for p in e.get_points()] if t == "LWPOLYLINE" else []])
    return o, r
d = int(sys.argv[2]); af, hn, hh, wd, wt, p = BOLT_DIMS[d]
out = dict(before=before, nut=points(lambda sp: hex_side(sp, P, 0, 0, hn, af))[0], head=points(lambda sp: hex_side(sp, P, 0, -hh, 0, af, True, False))[0],
           washer=points(lambda sp: washer_side(sp, P, 0, 5, d)), far=points(lambda sp: bolt_shank(sp, P, 0, 0, 60, d, 5, True))[0],
           near=points(lambda sp: bolt_shank(sp, P, 0, 0, 60, d, 2, True))[0], dims=BOLT_DIMS[d])
sp = ezdxf.new().modelspace()
for w in (0, 1):
    cut_steel(sp, P, [(0, 0), (50, 0), (50, 16), (0, 16)], 5, w)
out["angle"] = [h.pattern.lines[0].angle for h in sp.query("HATCH")]
print(json.dumps(out))
"""


@pytest.fixture(scope="module", params=[12, 16, 20, 24, 30])
def parts(request):
    r = subprocess.run([sys.executable, "-c", SCRIPT, str(ROOT), str(request.param)], capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    return request.param, json.loads(r.stdout.strip().splitlines()[-1])


def box(ents):
    xs, ys = zip(*[q for e in ents for q in e[2]])
    return min(xs), max(xs), min(ys), max(ys)


def test_nut_and_head_size(parts):
    d, o = parts
    af, hn, hh = o["dims"][:3]
    for ents, y0, y1 in ((o["nut"], 0, hn), (o["head"], -hh, 0)):
        assert box(ents) == pytest.approx((-af / 3 ** .5, af / 3 ** .5, y0, y1), abs=1e-6)
    assert len(o["nut"]) == 1 + 2 + 6 and len(o["head"]) == 1 + 2 + 3      # outline, two edges, chamfer arcs


def test_washer(parts):
    d, o = parts
    ents, top = o["washer"]
    assert box(ents) == pytest.approx((-o["dims"][3] / 2, o["dims"][3] / 2, 5, 5 + o["dims"][4])) and top == 5 + o["dims"][4]
    assert o["dims"][3] > o["dims"][0]                                     # the washer is wider than the flats


def test_thread_only_at_large_scale(parts):
    d, o = parts
    assert not [e for e in o["far"] if e[1] == "S-THREAD"] and len([e for e in o["near"] if e[1] == "S-THREAD"]) > 10
    assert box(o["near"]) == pytest.approx((-d / 2, d / 2, 0, 60))


def test_layers_only_on_use_and_hatch_ways(parts):
    _, o = parts
    assert "S-THREAD" not in o["before"] and "S-HATCH-STL" not in o["before"]
    assert abs(o["angle"][1] - o["angle"][0]) == pytest.approx(90)
