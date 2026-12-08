"""drafter.i18n: a second language, off unless DRAFTER_LANG says so (07/12/2026)."""
import json

import ezdxf
import pytest
from ezdxf.enums import TextEntityAlignment as TA

from drafter import fonts, i18n


@pytest.fixture
def thai(tmp_path, monkeypatch):
    d = tmp_path / "t.json"
    d.write_text(json.dumps({"exact": {"TOP BARS": "เหล็กบน", "LAP LENGTH PER TABLE 6 OF THE NOTES":
                                       "ระยะทาบ ตามตารางที่ 6 ของ ข้อกำหนดประกอบแบบ", "SHEAR Ω0": "แรงเฉือน Ω0"},
                             "rules": [[r"SCALE (1:\d+)", "มาตราส่วน {1}"]], "keep": [r"B\d+"]}, ensure_ascii=False),
                 encoding="utf-8")
    monkeypatch.setattr(i18n, "ACTIVE", True)
    monkeypatch.setattr(i18n, "_EXACT", {})
    monkeypatch.setattr(i18n, "_RULES", [])
    monkeypatch.setattr(i18n, "_KEEP", [])
    monkeypatch.setattr(i18n, "_MISS", {})
    i18n.load(d)
    return i18n


def test_off_by_default_is_a_no_op():
    if i18n.LANG:
        pytest.skip("DRAFTER_LANG is set in this environment")
    assert i18n.tr("TOP BARS") == "TOP BARS"
    assert i18n.draw(None, "TOP BARS", "AN") == ("TOP BARS", "AN")
    assert i18n.para("A B C") == "A B C"
    assert not i18n.fallback("Ω", "THS")


def test_lookup_rules_keep_and_missing(thai):
    assert thai.tr("TOP  BARS") == "เหล็กบน"                              # spaces collapsed
    assert thai.tr("SCALE 1:25") == "มาตราส่วน 1:25"
    assert thai.tr("B12") == "B12" and "B12" not in thai._MISS            # kept English, not reported
    assert thai.tr("UNKNOWN LABEL") == "UNKNOWN LABEL" and "UNKNOWN LABEL" in thai._MISS
    assert thai.tr("เหล็กล่าง") == "เหล็กล่าง"                            # already Thai


def test_thai_is_wrapped_at_its_spaces_and_measured_in_its_font(thai):
    lines = fonts.wrap("LAP LENGTH PER TABLE 6 OF THE NOTES", 2.0, 30.0)
    assert len(lines) > 1 and all(i18n.has_thai(ln) for ln in lines)
    assert " ".join(lines) == "ระยะทาบ ตามตารางที่ 6 ของ ข้อกำหนดประกอบแบบ"
    assert all(fonts.text_w(ln, 2.0) <= 30.0 for ln in lines)
    assert fonts.text_w("TOP BARS", 2.0) == pytest.approx(fonts.text_w("เหล็กบน", 2.0, "THS"))


def test_draw_switches_style_and_greek_falls_back_to_arial(thai):
    doc = ezdxf.new()
    s, st = thai.draw(doc, "TOP BARS", "ANB")
    assert st == "THSB" and "THSB" in doc.styles
    s, st = thai.draw(doc, "SHEAR Ω0", "AN")
    assert st == "THS" and thai.fallback(s, st)
    msp = doc.modelspace()
    thai.mixed_text(msp, s, (0, 0), 2.0, {"layer": "0"}, TA.MIDDLE_CENTER, 0, st)
    runs = [(e.dxf.text, e.dxf.style, e.get_placement()[0].name) for e in msp.query("TEXT")]
    assert [r[1] for r in runs] == ["THS", "AN", "THS"] and runs[1][0] == "Ω"   # Ω in Arial Narrow, beside
    assert {r[2] for r in runs} == {"MIDDLE_LEFT"}                        # one line, centred as a whole
    xs = [e.dxf.insert.x for e in msp.query("TEXT")]
    assert xs[0] < 0 < xs[2] and xs == sorted(xs)


def test_bottom_aligned_thai_sits_on_the_english_baseline(thai):
    p, a = thai.place((10.0, 20.0), 2.0, TA.BOTTOM_LEFT, 0, "AN")
    assert a == TA.LEFT and p[0] == 10.0 and p[1] == pytest.approx(20.0 + 0.296 * 2.0, abs=0.01)
    assert thai.place((10.0, 20.0), 2.0, TA.MIDDLE_LEFT, 0, "AN") == ((10.0, 20.0), TA.MIDDLE_LEFT)
    p, a = thai.place((0.0, 0.0), 2.0, TA.BOTTOM_CENTER, 90, "AN")      # rotated: the lift is across the line
    assert a == TA.CENTER and p[0] == pytest.approx(-0.592, abs=0.01) and abs(p[1]) < 1e-9
