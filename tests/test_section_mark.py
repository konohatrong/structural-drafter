"""
drafter.steel.section_mark(): split-bubble section mark (guide 9.4, user rule 2026-12-17). Drawn in a child process, because the
engine opens its drawing at import (as test_weld_symbol.py).
"""
import json
import math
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
from drafter.steel import *
import ezdxf
p1, p2, look, S = json.loads(sys.argv[2])
sp = ezdxf.new().modelspace()
try:
    c = section_mark(sp, p1, p2, look, "2", "S2-13", S)
except ValueError as e:
    print(json.dumps(str(e))); sys.exit()
W = {"top": text_w("2", 2.8, "ANB") * S, "ref": text_w("S2-13", 1.9) * S}
tx = [[e.dxf.text, list(e.dxf.align_point)[:2], e.dxf.height, e.dxf.rotation] for e in sp.query("TEXT")]
hp = [[list(v[:2]) for v in h.paths[0].vertices] for h in sp.query("HATCH")]
cs = [[list(e.dxf.center)[:2], e.dxf.radius] for e in sp.query("CIRCLE")]
st = [[list(e.dxf.start)[:2], list(e.dxf.end)[:2]] for e in sp.query("LINE") if e.dxf.layer == "S-STL"]
print(json.dumps(dict(c=c, W=W, text=tx, point=hp, circles=cs, stroke=st)))
"""


def draw(p1, p2, look, S=5.0):
    r = subprocess.run([sys.executable, "-c", SCRIPT, str(ROOT), json.dumps([p1, p2, look, S])], capture_output=True, text=True,
                       encoding="utf-8", env=ENV, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("p1, p2, look", [((-200, 0), (200, 0), (0, -1)), ((-200, 0), (200, 0), (0, 1)),
                                          ((0, -200), (0, 200), (-1, 0)), ((0, 200), (0, -200), (1, 0))])
def test_mark(p1, p2, look):
    S, k = 5.0, 4.6 * 5.0
    o = draw(p1, p2, look, S)
    assert len(o["circles"]) == len(o["point"]) == len(o["stroke"]) == 2
    for (c, r), pt, st, p in zip(o["circles"], o["point"], o["stroke"], (p1, p2)):
        assert r == pytest.approx(k) and math.dist(c, (0, 0)) == pytest.approx(200 + k)      # outside the plane end
        tip = max(pt, key=lambda q: q[0] * look[0] + q[1] * look[1])
        assert tip == pytest.approx([c[0] + look[0] * k * 2 ** .5, c[1] + look[1] * k * 2 ** .5])
        assert st[0] == pytest.approx(p) and math.dist(st[1], (0, 0)) == pytest.approx(200 - 3 * S)      # toward the object
    for s, q, h, rot in o["text"]:
        c = min((x[0] for x in o["circles"]), key=lambda x: math.dist(x, q))
        w, dy = o["W"]["top" if s == "2" else "ref"], q[1] - c[1]
        assert rot == 0 and (dy > 0) == (s == "2") and abs(dy) - h / 2 > 0                    # upright, off the dividing line
        assert math.hypot(w / 2, abs(dy) + h / 2) < k                                         # inside the circle


def test_look_along_the_plane_is_refused():
    assert "square" in draw((-200, 0), (200, 0), (1, 0))
