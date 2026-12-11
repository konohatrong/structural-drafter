"""
portal.cfs (AISI S100-16 lipped channel purlin) and the steel grades of portal.aisc (user 2026-12-01: "change material to
QB355 all element / then check for purlin size with cold formed section C 200x80x20x2.3 with L/3 sag rod").
Each property is checked against an independent value: hand formulas and the AISI Manual closed forms.
"""
import math

import pytest

from portal.cfs import LippedChannel, continuous_line, purlin_check, purlin_continuous
from portal.aisc import GRADES


@pytest.fixture(scope="module")
def c():
    return LippedChannel(200, 80, 20, 2.3, 355)


def test_gross_properties_by_hand(c):
    a, b, cc, t = c.a, c.b, c.c, c.t
    ix = t * a ** 3 / 12 + 2 * b * t * (a / 2) ** 2 + 2 * (t * cc ** 3 / 12 + cc * t * (a / 2 - cc / 2) ** 2)
    assert c.Ix == pytest.approx(ix, rel=1e-3)
    assert c.A == pytest.approx(t * (a + 2 * b + 2 * cc))
    assert c.J == pytest.approx(c.A * t * t / 3)


def test_shear_centre_and_cw_against_the_aisi_closed_forms(c):
    a, b, cc, t = c.a, c.b, c.c, c.t
    m = b * t * (3 * a * a * b + cc * (6 * a * a - 8 * cc * cc)) / (12 * c.Ix)
    assert -(c.xc + c.xo) == pytest.approx(m, rel=0.01)              # shear centre outside the web, at m
    cw = (a * a * b * b * t / 12) * (2 * a ** 3 * b + 3 * a * a * b * b - 48 * cc ** 4 + 112 * b * cc ** 3
                                    + 8 * a * cc ** 3 + 48 * a * b * cc * cc + 12 * a * a * cc * cc
                                    + 12 * a * a * b * cc + 6 * a ** 3 * cc) / (6 * a * a * b + (a + 2 * cc) ** 3
                                                                             - 24 * a * cc * cc)
    assert c.Cw == pytest.approx(cw, rel=0.01)


@pytest.mark.parametrize("fy", [235, 355])
def test_effective_section_not_above_gross(c, fy):
    s = LippedChannel(200, 80, 20, 2.3, fy)
    se, ie, yna = s.Se_x(fy)
    assert se < s.Sx
    assert yna < 0                                                     # compression parts removed: NA moves down


def test_thick_stocky_section_is_fully_effective():
    s = LippedChannel(100, 50, 20, 4.5, 235)
    se, _, _ = s.Se_x(235)
    assert se == pytest.approx(s.Sx, rel=0.03)


def test_purlin_check_hand_moment(c):
    loads = {"D": 0.1766, "L": 0.4903}
    r = purlin_check(c, 7500, 1200, 5.0, loads, (0.798, -0.834), lb=2500)
    u1 = r["rows"][0]
    w = (1.4 * r["wD"] + 1.7 * r["wL"]) * math.cos(math.radians(5))
    assert u1["Mx"] == pytest.approx(w * 7.5 ** 2 / 8)


def test_continuous_two_spans_against_the_closed_form():
    w, L = 1.0, 6000.0
    out, xs = continuous_line([L, L], 0.0, {"w": w})
    M = out["w"]["M"]
    assert xs == [0.0, L, 2 * L]
    assert min(M) == pytest.approx(-w * L * L / 8, rel=1e-3)          # over the middle support
    assert max(M) == pytest.approx(9 / 128 * w * L * L, rel=0.01)       # 3L/8 from the end support
    assert max(abs(v) for v in out["w"]["V"]) == pytest.approx(5 / 8 * w * L, rel=1e-3)


def test_continuous_overhang_moment_at_the_end_support():
    w, a = 2.0, 500.0
    out, _ = continuous_line([7500.0], a, {"w": w})
    m_sup = [m for x, m in zip(out["w"]["x"], out["w"]["M"]) if abs(x - a) < 1e-6]
    assert min(m_sup) == pytest.approx(-w * a * a / 2, rel=1e-6)


def test_cb_of_a_simple_span_braced_at_thirds():
    """uniform load, braces at L/3: middle segment Cb = 1.01 (AISC Manual, Table 3-1), governs over the ends (1.46)"""
    s = LippedChannel(200, 90, 20, 2.3, 350)
    r = purlin_continuous(s, [7500.0], 0.0, 1200.0, 0.0, {"D": 0.2, "L": 0.0}, (0.0, 0.0), lb=2500.0)
    seg = r["rows"][0]["seg"]
    assert (seg["x0"], seg["x1"]) == (2500.0, 5000.0)
    assert seg["Cb"] == pytest.approx(1.01, abs=0.01)


def test_purlin_continuous_sg350_c200x90_governs_next_to_the_first_interior_support():
    """engineer 2026-12-01: "purlin material SG350 with full continue span model with 0.50 m. overhang", then
    "C200x90x20x2.3"; 6 x 7.5 m, sag rods at L/3"""
    s = LippedChannel(200, 90, 20, 2.3, 350)
    r = purlin_continuous(s, [7500.0] * 6, 500.0, 1200.0, 5.0, {"D": 0.1766, "L": 0.4903},
                          (0.544 * 1.467, -0.544 * 1.533), lb=2500.0)
    g = max(r["rows"], key=lambda x: x["flex"])
    assert g["combo"].startswith("U2") and g["x"] in (8000.0, 38000.0)
    assert g["seg"]["Lb"] == pytest.approx(2500.0) and g["seg"]["Cb"] > 2.0   # support to the first sag rod
    # 03/12/2026: distortional buckling (F4) was missing; with it this purlin does NOT pass (0.96 was reported)
    assert g["flex"] == pytest.approx(1.03, abs=0.01)
    u1 = r["rows"][0]                                                    # all spans loaded: first interior support
    w = (1.4 * r["wD"] + 1.7 * r["wL"]) * math.cos(math.radians(5))     # kN/m normal to the roof
    assert abs(u1["Mx"]) == pytest.approx(0.1058 * w * 7.5 ** 2, rel=0.02)


def test_distortional_buckling_against_the_aisi_manual():
    """AISI Cold-Formed Steel Design Manual 2008, Table II-7, 9CS2.5x059: Fd / beta = 41.2 ksi, Lcr = 25.8 in"""
    i, ksi = 25.4, 6.894757
    f, L = LippedChannel(9 * i, 2.5 * i, 0.773 * i, 0.059 * i, 55 * ksi).Fcrd()
    assert f / ksi == pytest.approx(41.2, rel=0.01) and L / i == pytest.approx(25.8, rel=0.005)


def test_grades():
    assert GRADES["Q355B"](12) == 355 and GRADES["Q355B"](20) == 345
    assert GRADES["Q355B (uncertified, MOI cl. 27: Fy 235)"](12) == 235
    assert GRADES["SS400"](12) == 245


def test_lipped_z_shares_the_x_axis_properties_of_the_c_and_has_the_geometric_iy():
    """10/12/2026, purlin option "Z shape with same geometry as current C200": Z200x90x20x2.3"""
    from portal.cfs import LippedZ
    c, z = LippedChannel(200, 90, 20, 2.3, 350), LippedZ(200, 90, 20, 2.3, 350)
    assert z.A == pytest.approx(c.A) and z.Ix == pytest.approx(c.Ix) and z.Sx == pytest.approx(c.Sx)
    b, cl, t = 90 - 2.3, 20 - 2.3 / 2, 2.3                              # centre line: flanges b, lips c
    assert z.Iy == pytest.approx(2 * t * b ** 3 / 3 + 2 * t * cl * b ** 2, rel=1e-6)   # flanges on opposite sides
    assert z.xo == 0.0 and -30 < z.theta < -20                          # point-symmetric, principal axes inclined
    # F2.1.3-2: Fcre = Cb pi^2 E d (Iy/2) / (2 Sx Lb^2)
    Fcre = z.Mnx(2500.0)[1]["Fcre"]
    assert Fcre == pytest.approx(math.pi ** 2 * 203_000 * 200 * z.Iy / 2 / (2 * z.Sx * 2500.0 ** 2), rel=1e-9)


def test_laps_double_the_section_over_the_interior_supports_and_lower_the_ratio():
    """nested Z purlins lapped 1,500 over the interior frames (10/12/2026); laps=0 is the prismatic model as before"""
    from portal.cfs import LippedZ
    z = LippedZ(200, 90, 20, 2.3, 350)
    args = ([7500.0] * 6, 500.0, 1500.0, 5.0, {"D": 0.18, "L": 0.49}, (0.80, -0.83))
    r0 = purlin_continuous(z, *args, lb=2500.0, live_patterns=False)
    r1 = purlin_continuous(z, *args, lb=2500.0, live_patterns=False, laps=1500.0)
    assert r0["laps"] == [] and len(r1["laps"]) == 5
    g0, g1 = (max(max(q["flex"], q["h2"]) for q in r["rows"]) for r in (r0, r1))
    assert g1 < g0                                                       # two sections where the moment peaks
    # stiffer laps attract more moment to the supports: the U1 support moment grows
    m0 = max(abs(m) for x, m in zip(r0["x"], r0["M_unit"]) if abs(x - 8000.0) < 1)
    m1 = max(abs(m) for x, m in zip(r1["x"], r1["M_unit"]) if abs(x - 8000.0) < 1)
    assert m1 > m0
