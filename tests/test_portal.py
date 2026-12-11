"""
portal.frame: the frame analytical model (user 2026-12-01). Statics close, the gable's base thrust agrees with an
independent flexibility-method integration, the carport geometry reproduces the pack's levels, the diagrams are
continuous at the joints, and the cantilever moment is w L^2 / 2.
"""
import math

import pytest

pytest.importorskip("Pynite")

from drafter.tis_sections import properties
from portal.frame import analyse, carport, gable, KG


@pytest.fixture(scope="module")
def g():
    return analyse(gable())


@pytest.fixture(scope="module")
def c():
    return analyse(carport(stiffener=None, wind=False))             # the pack's frame as drawn (proposal A1)


@pytest.fixture(scope="module")
def cw():
    return analyse(carport())                                        # proposal A2: stiffeners + wind


def _beam_length(f):
    return sum(math.dist(f.nodes[i], f.nodes[j]) for i, j, grp in f.members.values() if grp == "beam") / 1e3


def _plan_length(f):
    return sum(abs(f.nodes[j][0] - f.nodes[i][0]) for i, j, grp in f.members.values() if grp == "beam") / 1e3


def _col_length(f):
    return sum(math.dist(f.nodes[i], f.nodes[j]) for i, j, grp in f.members.values() if grp == "column") / 1e3


def _lengths(f, groups):
    return sum(math.dist(f.nodes[i], f.nodes[j]) for i, j, grp in f.members.values() if grp in groups) / 1e3


@pytest.mark.parametrize("fx", ["g", "c", "cw"])
def test_vertical_reactions_carry_the_loads(fx, request):
    res = request.getfixturevalue(fx)
    f, L = res["frame"], res["loads"]
    a = {grp: f.section(grp)["area_cm2"] * 1e-4 * 77.0 for grp in f.sections}     # kN/m, 77.0 kN/m3
    roof = [g for g in f.sections if g in f.roof_groups]
    total = {"D": L["w_sdl"] * _lengths(f, roof) + sum(a[g] * _lengths(f, [g]) for g in f.sections),
             "L": L["w_ll_plan"] * sum(abs(f.nodes[j][0] - f.nodes[i][0])
                                       for i, j, grp in f.members.values() if grp in roof) / 1e3}
    for combo, tot in total.items():
        r = res["combos"][combo]["reactions"]
        assert sum(v[1] for v in r.values()) == pytest.approx(tot, rel=2e-3)
        assert sum(v[0] for v in r.values()) == pytest.approx(0.0, abs=1e-4)   # kN; rigid links add round-off
    u = res["combos"]["U1 = 1.4D + 1.7L"]["reactions"]
    assert sum(v[1] for v in u.values()) == pytest.approx(1.4 * total["D"] + 1.7 * total["L"], rel=2e-3)


def test_gable_thrust_matches_the_flexibility_method(g):
    """two-pinned frame, L on plan: H = -int(M0 m1 / EI) / int(m1^2 / EI), bending only"""
    f = g["frame"]
    ic, ir = properties(f.sections["column"])["Ix_cm4"] * 1e4, properties(f.sections["beam"])["Ix_cm4"] * 1e4
    span = f.nodes["5"][0]
    h = f.nodes["2"][1]
    rise = f.nodes["3"][1] - h
    w = f.ll_kpa * 1e-3 * f.spacing
    n = 4000
    ds = math.hypot(span / 2, rise) / (n / 2)
    num = den = 0.0
    for i in range(n):
        x = (i + 0.5) * span / n
        y = h + rise * (1 - abs(x - span / 2) / (span / 2))
        num -= (w * span / 2 * x - w * x * x / 2) * y / ir * ds
        den += y * y / ir * ds
    for i in range(n):
        y = (i + 0.5) * h / n
        den += 2 * y * y / ic * (h / n)
    assert g["combos"]["L"]["reactions"]["1"][0] == pytest.approx(-num / den / 1e3, rel=0.005)


def test_carport_levels_match_the_pack(c):
    """S-201 key levels: top of beam at the cantilever tip +3.919 and at the ridge +4.155, U/S beam at B +3.031"""
    f = c["frame"]
    half = 440 / 2 / math.cos(math.radians(5))
    assert (f.nodes["TL"][1] + half) / 1e3 == pytest.approx(3.919, abs=0.002)
    assert (f.nodes["R"][1] + half) / 1e3 == pytest.approx(4.155, abs=0.002)
    assert (f.nodes["B"][1] - half) / 1e3 == pytest.approx(3.031, abs=0.002)


def test_carport_cantilever_moment(c):
    f = c["frame"]
    m = c["combos"]["L"]["members"]["BL"]["M"][-1]
    w = f.ll_kpa * f.spacing / 1e3
    assert abs(m) == pytest.approx(w * (abs(f.nodes["TL"][0]) / 1e3) ** 2 / 2, rel=2e-3)


@pytest.mark.parametrize("fx", ["g", "c"])
def test_joint_equilibrium_at_the_knee(fx, request):
    """moments at a two-member knee are continuous; at the carport post A the three member ends balance"""
    res = request.getfixturevalue(fx)
    for combo, cc in res["combos"].items():
        m = cc["members"]
        if fx == "g":
            assert m["C1"]["M"][-1] == pytest.approx(m["R1"]["M"][0], rel=1e-6)
        else:
            # beam left (ends at A), beam span (starts at A), post (ends at A): signs in member axes
            assert m["BL"]["M"][-1] - m["BM1"]["M"][0] + m["PA"]["M"][-1] == pytest.approx(0.0, abs=0.05)


def test_roof_live_load_is_the_legal_minimum():
    assert carport().ll_kpa == pytest.approx(50 * KG)


# ------------------------------------------------------------------ proposal A2: markup of A1 (engineer 01/12/2026)
def test_built_up_section_matches_the_stacked_outlines():
    """portal.sections.stacked: A, Ix and the centroid against an integration of the two true outlines"""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    from drafter.tis_sections import outline
    from portal.sections import stacked
    s = stacked("H 440x300x11x18", "H 200x200x8x12")
    polys = [Polygon([(u, v + off) for u, v in outline(p)[0]]) for p, off in s["parts"]]
    u = unary_union(polys)
    assert u.area / 100 == pytest.approx(s["area_cm2"], rel=0.01)
    yc = u.centroid.y
    assert yc == pytest.approx(s["e_mm"], abs=2.0)
    pts = list(u.exterior.coords)
    ix = abs(sum((x0 * y1 - x1 * y0) * (y0 * y0 + y0 * y1 + y1 * y1)
                 for (x0, y0), (x1, y1) in zip(pts, pts[1:])) / 12) - u.area * yc * yc
    assert ix / 1e4 == pytest.approx(s["Ix_cm4"], rel=0.01)


def test_modules_and_wind_from_the_markup(cw):
    f = cw["frame"]
    assert f.sdl["modules 735 W (engineer 01/12/2026)"] == 0.15
    assert f.wind["V"] == pytest.approx(25 * 1.52)                    # Chonburi group 1 x 1.52
    assert f.wind["qh_kpa"] == pytest.approx(0.613 * 0.85 * 0.85 * 38.0 ** 2 / 1e3)
    assert len(f.wind["cases"]) == 12


def test_wind_half_and_half_statics(cw):
    """W0-CA: windward half of each canopy CN +1.2, leeward +0.3, normal to a 5 deg roof: vertical = sum CN qhG s
    plan length (the normal pressure on a surface length L cos = plan length)"""
    f = cw["frame"]
    q = f.wind["qhG_kpa"] * f.spacing / 1e3
    tot = sum((c1 - c0) / 2 / 1e3 * (1.2 + 0.3) for c0, c1, _ in f.canopies) * q
    r = cw["combos"]["W0-CA"]["reactions"]
    assert sum(v[1] for v in r.values()) == pytest.approx(tot, rel=2e-3)


def test_wind_two_areas_fig_27_3_5_statics():
    """engineer's markup of print 6 (2026-12-01, "for rafter we have to check 2 area from 2 fig reference"): cantilever
    monoslope (halves at its middle), post A - ridge - edge pitched (halves at the ridge). W0-CA: CNW +1.2 on the
    windward halves, CNL +0.3 on the leeward halves; vertical reaction = sum CN qhG s plan length"""
    from portal.frame import carport, analyse
    f = carport(column="H 294x200x8x12", beam="H 294x200x8x12", stiffener="H 200x200x8x12", stiff_len=1500,
                wind_areas="fig27.3-5")
    assert len(f.canopies) == 2
    (l0, l1, _), (p0, p1, name) = f.canopies
    xr = f.nodes["R"][0]
    assert f.wind_split[name] == xr
    q = f.wind["qhG_kpa"] * f.spacing / 1e3
    tot = ((l1 - l0) / 2 * (1.2 + 0.3) + (xr - p0) * 1.2 + (p1 - xr) * 0.3) / 1e3 * q
    r = analyse(f)["combos"]["W0-CA"]["reactions"]
    assert sum(v[1] for v in r.values()) == pytest.approx(tot, rel=2e-3)
    with pytest.raises(ValueError):
        carport(wind_areas="three")


def test_carport_w_geometry_levels_and_statics():
    """RRACKS W version pack Rev A (2026-12-02), W-201 key levels with HM440: top of beam at the ridge +4.121, at the wing
    tips +4.095, U/S at the valleys +3.000; symmetric frame: equal post reactions under D and L, sum = the loads"""
    import math
    from portal.frame import carport_w, analyse, GAMMA
    from drafter.tis_sections import section
    f = carport_w(stiffener=None)
    d = section("H 440x300x11x18")["dims"][0]
    c = math.cos(math.radians(5))
    assert f.nodes["R"][1] + d / 2 / c == pytest.approx(4_121, abs=1)
    assert f.nodes["TL"][1] + d / 2 / c == pytest.approx(4_095, abs=1)
    assert f.nodes["TR"][1] == pytest.approx(f.nodes["TL"][1])
    assert f.nodes["A"][1] - d / 2 / c == pytest.approx(3_000)
    assert f.nodes["TR"][0] - f.nodes["TL"][0] == pytest.approx(30_451.68, abs=0.1)
    res = analyse(f)
    for case in ("D", "L"):
        r = res["combos"][case]["reactions"]
        assert r["A0"][1] == pytest.approx(r["B0"][1], rel=1e-6)
    lw = f.ll_kpa * f.spacing / 1e3 * 30_451.68 / 1e3                  # live load on plan, kN
    assert sum(v[1] for v in res["combos"]["L"]["reactions"].values()) == pytest.approx(lw, rel=1e-6)
    beam_len = 30_451.68 / c
    a_b = section("H 440x300x11x18")["area_cm2"] * 1e2
    a_c = section("H 300x300x10x15")["area_cm2"] * 1e2
    posts = 2 * (f.nodes["A"][1] - f.nodes["A0"][1])
    dl = (f.sdl_kpa * 1e-3 * f.spacing * beam_len + GAMMA * (a_b * beam_len + a_c * posts)) / 1e3
    assert sum(v[1] for v in res["combos"]["D"]["reactions"].values()) == pytest.approx(dl, rel=1e-4)  # area rounding
    # three wind areas: wings monoslope, A - ridge - B pitched with halves at the ridge
    assert len(f.canopies) == 3 and list(f.wind_split.values()) == [f.nodes["R"][0]]


def test_carport_w_with_stiffeners_links_both_posts():
    from portal.frame import carport_w, links
    f = carport_w()
    assert len(f.ties) == 4 and {"AS", "BS"} <= set(f.nodes)
    assert len(links(f)) == 4 * 9 - 2                                 # 9 nodes per tied pair, shared at AS and BS


def test_thai_wind_combinations(cw):
    from portal.frame import combinations
    strength, service = combinations(cw["frame"])
    assert strength["U2 W0-CA"] == {"D": 1.05, "L": 1.275, "W0-CA": 1.6}
    assert strength["U3 W0-CA"] == {"D": 0.9, "W0-CA": 1.6}
    assert len(strength) == 1 + 2 * 12 and "W90-OB" in service


@pytest.fixture(scope="module")
def cs():
    return analyse(carport(stiffener_model="section"))              # proposal A2: one combined section


def test_linked_stiffener_matches_the_combined_section(cw, cs):
    """markup of A2 (rigid links): total moment at post A, span side = M_beam + M_stiff + N_stiff x lever, within 5 %
    of the A2 single-section model; base reactions within 2 %"""
    lever = (440 + 200) / 2
    for cb in ("U1 = 1.4D + 1.7L", "U2 W0-CA", "D + L"):
        m = cw["combos"][cb]["members"]
        tot = m["BM1"]["M"][0] + m["SR"]["M"][0] + m["SR"]["N"][0] * lever / 1e3
        assert tot == pytest.approx(cs["combos"][cb]["members"]["BM1"]["M"][0], rel=0.05)
        assert cw["combos"][cb]["reactions"]["A0"][1] == pytest.approx(cs["combos"][cb]["reactions"]["A0"][1],
                                                                        rel=0.02)


def test_link_shears_carry_the_stiffener_axial_force(cw):
    """equilibrium of the stiffener SR (span side of post A): the links from post A (excluded) to its end give it its
    axial force at post A"""
    for cb in ("U1 = 1.4D + 1.7L", "U3 W180-OA"):
        c = cw["combos"][cb]
        ls = cw["frame"].nodes["SA2"][0]
        s = sum(l["shear"] for l in c["links"] if 0 < l["x"] <= ls + 1)
        assert abs(s) == pytest.approx(abs(c["members"]["SR"]["N"][0]), rel=0.02)


def test_rigid_links_converged():
    """the link section (I = 200 x the larger tied member's): 3 x stiffer links change the moment at post A by < 1 %,
    for the drawn beam and for a light one (01/12/2026: 0.4 % / 0.13 %)"""
    from portal.frame import build
    for f in (carport(wind=False), carport(beam="H 300x150x6.5x9", stiffener="H 150x150x7x10", stiff_len=2400,
                                           wind=False)):
        out = []
        for fac in (1, 3):
            m, _ = build(f)
            s = m.sections["rigid link"]
            s.Iy *= fac
            s.Iz *= fac
            m.analyze_linear(check_statics=False, sparse=False)
            out.append(m.members["BM1#1"].moment("Mz", 0, "U1 = 1.4D + 1.7L"))
        assert out[1] == pytest.approx(out[0], rel=0.01)


def test_extruded_view_draws_every_member():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from portal.extrude import draw
    fig = plt.figure()
    ax = fig.add_subplot(projection="3d")
    pc = draw(ax, carport(wind=False))
    assert pc.n_faces > 9 * 40                                        # 9 members (+ stiffeners) x outline faces
    plt.close(fig)


def test_carport_bays_statics_and_published_moments():
    """RRACKS Big Building pack Rev D (2026-12-02), six posts: live load = reactions; with the pack's own members the factored
    moments of S-205 (edge post F 484, beam S10 427 kN.m) are reproduced within 4 %"""
    from portal.frame import carport_bays, analyse
    from portal import design as D
    posts = dict(A=0.0, B=16_290.0, C=32_650.0, D=49_010.0, E=65_370.0, F=86_520.0)
    ridges = [8_130.0, 24_470.0, 40_830.0, 57_190.0, 75_960.0]
    f = carport_bays(posts, ridges, "H 250x250x9x14", "H 350x350x12x19", "H 390x300x10x16", sdl={"sdl": 0.317})
    r = analyse(f, n_seg=4)["combos"]["L"]["reactions"]
    assert sum(v[1] for v in r.values()) == pytest.approx(f.ll_kpa * 7.5 * 86.52, rel=1e-6)
    ev = D.evaluate(f, D.Restraints(1200, 2400, 1.0), second_order=True, n_seg=4, grade="Q355B")
    m = {}
    for rows in ev["forces"].values():
        for x in rows:
            m[x["member"]] = max(m.get(x["member"], 0), *(abs(v) for v in x["M"]))
    assert m["PF"] == pytest.approx(484, rel=0.04) and m["B5b"] == pytest.approx(427, rel=0.04)


def test_carport_bays_with_stiffeners_balances():
    from portal.frame import carport_bays, analyse
    posts, ridges = dict(A=0.0, B=16_000.0, C=32_000.0), [8_000.0, 24_000.0]
    f = carport_bays(posts, ridges, "H 200x200x8x12", "H 250x250x9x14", "H 396x199x7x11", stiffener="H 175x175x7.5x11",
                     sdl={"sdl": 0.3})
    r = analyse(f, n_seg=4)["combos"]["L"]["reactions"]
    assert sum(v[1] for v in r.values()) == pytest.approx(f.ll_kpa * 7.5 * 32.0, rel=1e-5)
    assert r["A0"][1] == pytest.approx(r["C0"][1], rel=1e-5)          # symmetric
