"""
portal.design / portal.aisc: member checks on the frame and the section search (user 2026-12-01: "optimize stiffener
length and stiffener size and main runner rafter / add page showing DCR these member").
"""
import math

import pytest

pytest.importorskip("Pynite")

from portal import design as D
from portal.aisc import HSection, E, interaction
from portal.frame import carport


def test_aisc_against_hand_formulas():
    s = HSection("H 400x200x8x13")
    assert s.Fy == 245.0
    assert s.lp_lr()[0] == pytest.approx(1.76 * s.ry * math.sqrt(E / 245.0))
    assert s.phi_mn(0)[0] == pytest.approx(0.9 * 245.0 * s.Zx)
    fe = math.pi ** 2 * E / (6000 / s.ry) ** 2
    assert s.phi_pn(6000, 6000)[0] == pytest.approx(0.9 * 0.658 ** (245 / fe) * 245 * s.A)
    assert s.phi_vn() == pytest.approx(0.9 * 0.6 * 245 * 400 * 8)          # phi 0.90 (MR B.E. 2566), Cv1 = 1
    assert interaction(100, 1000, 50, 100) == pytest.approx(0.05 + 0.5)      # H1-1b
    assert interaction(500, 1000, 50, 100) == pytest.approx(0.5 + 8 / 9 * 0.5)  # H1-1a


@pytest.fixture(scope="module")
def ev():
    return D.evaluate(carport(wind=False))


def test_end_forces_match_pynite_results(ev):
    m = ev["model"]
    combo = "U1 = 1.4D + 1.7L +N"
    for row in ev["forces"][combo][::17]:
        mb = m.members[row["el"]]
        L = mb.L()
        assert row["N"][0] == pytest.approx(mb.axial(0, combo) / 1e3, abs=1e-6)
        assert row["N"][1] == pytest.approx(mb.axial(L, combo) / 1e3, abs=1e-6)
        assert row["M"][0] == pytest.approx(mb.moment("Mz", 0, combo) / 1e6, abs=1e-6)
        assert row["M"][1] == pytest.approx(mb.moment("Mz", L, combo) / 1e6, abs=1e-6)


def test_notional_loads_are_0002_of_the_gravity(ev):
    m, tot = ev["model"], ev["totals"]
    nd = sum(l[1] for n in m.nodes.values() for l in n.NodeLoads if l[2] == "ND")
    assert nd / 1e3 == pytest.approx(0.002 * tot["D"])
    assert {"U1 = 1.4D + 1.7L +N", "U1 = 1.4D + 1.7L -N"} <= set(m.load_combos)


def test_one_dcr_by_hand(ev):
    """the governing beam element: recompute its DCR from its forces with H1-1 and the stated lengths"""
    r = max((x for x in ev["dcr"] if x["group"] == "beam"), key=lambda x: x["dcr"])
    s = HSection(r["section"])
    if r["check"].startswith("H1"):
        pmn = s.phi_mn(r["Lb"])[0] / 1e6
        ppn, ppt = r["phiPn"], s.phi_pt() / 1e3
        assert interaction(r["N"], ppn, abs(r["M"]), pmn, ppt) == pytest.approx(r["dcr"])


def test_candidates_respect_the_limits():
    st = D.candidates(d_max=200)
    from drafter.tis_sections import section
    assert st and all(section(n)["dims"][0] <= 200 for n in st)
    ms = [section(n)["mass_kg_m"] for n in st]
    assert ms == sorted(ms)
