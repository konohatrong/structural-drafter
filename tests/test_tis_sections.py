"""
drafter.tis_sections: the TIS 1227 / TIS 1228 catalogue and the true outlines (user 2026-10-18; steel S4.15).
Every outline's area must match the area its standard tabulates, so a wrong radius, flange slope, bend radius or a row
read into the wrong size shows here.
"""
import pytest

from drafter import tis_sections as T


def test_catalogue_complete():
    cat = T.catalogue()
    kinds = {}
    for s in cat.values():
        kinds[s["kind"]] = kinds.get(s["kind"], 0) + 1
    assert kinds["H"] == 80 and kinds["I"] == 20 and kinds["C"] == 17
    assert kinds["L"] >= 55 and kinds["LC"] >= 30 and kinds["CC"] >= 30
    assert all(s["src"].startswith(("TIS 1227", "TIS 1228")) for s in cat.values())


@pytest.mark.parametrize("name", sorted(T.catalogue()))
def test_outline_area_matches_the_table(name):
    s = T.section(name)
    a = T.area(T.outline(name)) / 100.0                               # cm2
    assert abs(a - s["area_cm2"]) / s["area_cm2"] < 0.02, (name, a, s["area_cm2"])


def test_known_sections():
    h = T.section("H 150x150x7x10")
    assert h["r"] == 11 and h["area_cm2"] == pytest.approx(40.14)
    c = T.section("C 150x75x6.5x10")
    assert (c["r1"], c["r2"]) == (10, 5)
    assert T.section("L 65x65x6")["r1"] == 8.5


def test_unknown_name_says_the_nearest():
    with pytest.raises(KeyError, match="nearest"):
        T.section("H 150x150x9x12")


H_NAMES = sorted(n for n, s in T.catalogue().items() if s["kind"] == "H")
PRINTED = ["Ix_cm4", "Iy_cm4", "ix_cm", "iy_cm", "Zx_cm3", "Zy_cm3"]


@pytest.mark.parametrize("name", H_NAMES)
def test_h_properties_match_the_printed_table(name):
    """TIS 1227 Table 5 (user 2026-12-01): computed from the dimensions within 0.6 % of the print, except the
    misprints listed under "errata", which must then agree with Ix / (H / 2) instead"""
    s, p = T.section(name), T.properties(name)
    assert abs(p["area_cm2"] - s["area_cm2"]) / s["area_cm2"] < 0.002
    for k in PRINTED:
        if k in s.get("errata", {}):
            assert abs(p[k] - s[k]) / p[k] > 0.03                     # the print really is wrong ...
            assert p[k] == pytest.approx(s["Ix_cm4"] / (s["dims"][0] / 20), rel=0.01)   # ... and this is right
        else:
            assert abs(p[k] - s[k]) / s[k] < 0.006, (name, k, p[k], s[k])


def test_h_errata_are_the_two_known_misprints():
    errata = {n: s["errata"] for n, s in T.catalogue().items() if "errata" in s}
    assert set(errata) == {"H 300x305x15x15", "H 346x174x6x9"}


@pytest.mark.parametrize("name", H_NAMES[::7])
def test_h_properties_match_the_outline(name):
    """the closed forms against an integration over the drawn outline (6-segment arcs): elastic and plastic"""
    from shapely.geometry import Polygon, box
    poly = Polygon(T.outline(name)[0])
    p = T.properties(name)
    h, b = T.section(name)["dims"][:2]
    pts = list(poly.exterior.coords)
    ixx = sum((x0 * y1 - x1 * y0) * (y0 * y0 + y0 * y1 + y1 * y1) for (x0, y0), (x1, y1) in zip(pts, pts[1:])) / 12
    iyy = sum((x0 * y1 - x1 * y0) * (x0 * x0 + x0 * x1 + x1 * x1) for (x0, y0), (x1, y1) in zip(pts, pts[1:])) / 12
    assert abs(ixx) / 1e4 == pytest.approx(p["Ix_cm4"], rel=0.002)
    assert abs(iyy) / 1e4 == pytest.approx(p["Iy_cm4"], rel=0.002)
    top = poly.intersection(box(-b, 0, b, h))
    right = poly.intersection(box(0, -h, b, h))
    assert 2 * top.area * top.centroid.y / 1e3 == pytest.approx(p["Zpx_cm3"], rel=0.002)
    assert 2 * right.area * right.centroid.x / 1e3 == pytest.approx(p["Zpy_cm3"], rel=0.002)


def test_properties_rolled_h_only():
    with pytest.raises(NotImplementedError):
        T.properties("C 150x75x6.5x10")


def test_profile_accepts_a_name():
    from drafter.steel_access import profile
    loops = profile("LC 100x50x20x2.3")
    assert len(loops) == 1 and len(loops[0]) > 20
