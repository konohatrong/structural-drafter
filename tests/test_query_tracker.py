"""
drafter.query_tracker (docs/general/QUERY_TRACKER_INSTRUCTION.md): table, callouts, links both ways and the `!!` checks,
on two made-up sheets. `python tests/test_query_tracker.py <folder>` writes the example and the picture of the document.
"""
import sys
from pathlib import Path

import fitz
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from drafter.query_tracker import A3, FONTS, NAVY, Mark, Query, Sheet, Tracker, plain, spot, statuses  # noqa: E402

pytestmark = pytest.mark.skipif(not FONTS["R"].exists(), reason="Arial not installed")


def a_set(path, scale=1.0):
    """two sheets of an invented portal: an elevation with a parts list, and a base plate"""
    d = fitz.open()
    z = scale
    for no, name in (("S-201", "FRAME ELEVATION"), ("S-308", "BASE PLATE")):
        p = d.new_page(width=A3[0] * z, height=A3[1] * z)

        def t(x, y, s, f="R", size=9):
            p.insert_text((x * z, y * z), s, fontname="q" + f, fontfile=str(FONTS[f]), fontsize=size * z)

        def ln(*q, w=1.0, c=NAVY):
            for a, b in zip(q, q[1:]):
                p.draw_line([v * z for v in a], [v * z for v in b], color=c, width=w * z)

        def rect(x0, y0, x1, y1, fill=None, w=1.0):
            p.draw_rect([v * z for v in (x0, y0, x1, y1)], color=NAVY, fill=fill, width=w * z)

        rect(18, 14, 1172, 828)
        ln((960, 14), (960, 828))
        t(975, 690, name, "B", 15)
        t(975, 760, no, "B", 22)
        t(975, 60, "EXAMPLE CANOPY", "B", 15)
        if no == "S-201":
            ln((60, 400), (900, 400), w=0.6)
            for x in (180, 720):
                rect(x - 8, 190, x + 8, 396, (0.87, 0.89, 0.95))
                rect(x - 22, 396, x + 22, 400, NAVY)
            for dy in (0, 18):
                ln((120, 182 + dy), (450, 142 + dy), (800, 184 + dy), w=1.6)
            t(400, 120, "BEAM H300×150", "B", 9)
            t(60, 470, "PARTS LIST", "B", 11)
            for k, s in enumerate(("1    Post H300×150×6.5×9            2", "2    Beam H300×150×6.5×9            2", "3    Gutter 300 × 100               12 m")):
                t(60, 492 + 18 * k, s)
        else:
            rect(120, 120, 480, 400, (0.87, 0.9, 0.95), 1.6)
            rect(220, 170, 232, 350, (0.55, 0.6, 0.75))
            rect(368, 170, 380, 350, (0.55, 0.6, 0.75))
            rect(232, 256, 368, 264, (0.55, 0.6, 0.75))
            for x in (160, 440):
                for y in (170, 350):
                    p.draw_circle((x * z, y * z), 11 * z, color=NAVY, width=1.2 * z)
            t(120, 106, "BASE PLATE PL25 × 300 × 400 · 4 × M24", "B", 11)
    d.save(str(path))
    return path


def example(folder, scale=1.0, **over):
    folder = Path(folder)
    s = a_set(folder / f"set {scale:g}.pdf", scale)
    v = lambda *p: tuple(k * scale for k in p)                       # noqa: E731
    q = [Query(1, "Base plate", "Provide the base plate detail.", "Designed and drawn on S-308: one plate for both posts, four M24 anchor rods, 0.82 of the strength used.", "", "S", "Base plate and anchor rods: S-308."),
         Query(2, "Gutter slope", "Does the gutter slope?", "No slope: the gutter is level and designed for it. At 150 mm/h the water is 48 mm deep in a 100 mm gutter.", "Reviewer: confirm the design rainfall, 150 mm/h.", "A", "No slope is needed: 48 mm of water in a 100 mm gutter."),
         Query(3, "Post in the lane", "Move the post, it stands in the traffic lane.", "Move the right-hand post by 1.2 m. Checked: 0.91 of the strength used.", "Reviewer: agree to the new position. Then we change the drawings.", "P", "Move the post by 1.2 m."),
         Query(4, "Paint", "Which colour?", "We propose the standard grey of the supplier.", "Reviewer: confirm the colour.", "R", "Please confirm the colour.")]
    sh = [Sheet("S-201", s, 0, [Mark(1, v(180, 398), v(230, 440)), Mark(2, v(220, 524), v(270, 524)), Mark(3, v(728, 300), v(780, 280)), Mark(4, v(600, 168), v(640, 110))], v(420, 480, 480)),
          Sheet("S-308", s, 1, [Mark(1, [v(440, 170), v(440, 350)], v(540, 260))], v(580, 120, 340))]
    k = dict(title="QUERIES OF 01/12/2026", project="Example canopy · Rev B", date="05/12/2026", tag="A1", queries=q, sheets=sh, status=statuses(R=("REVIEWER", "information needed from the reviewer")))
    k.update(over)
    return Tracker(**k)


@pytest.mark.parametrize("scale", [1.0, 2.0])                         # A3, A1
def test_table_callouts_and_links(tmp_path, scale):
    t = example(tmp_path, scale)
    d = t.build()
    assert t.warnings == []
    assert len(d) == 3
    assert [x[1] for x in d.get_toc()] == ["Summary: how each query is solved", "Sheets with callouts", "S-201  (queries 1, 2, 3, 4)", "S-308  (query 1)"]
    out = d[0].get_links()
    assert len(out) == 5                                              # query 1 is on two sheets
    for k in out:
        assert plain(d[0].get_textbox(k["from"])).strip() in plain(d[k["page"]].get_text())
    back = [k for i in (1, 2) for k in d[i].get_links()]
    assert len(back) == 5 and all(k["page"] == 0 for k in back)
    assert "QUERIES ON THIS SHEET" in plain(d[2].get_text())
    assert "QUERIES ON THIS SHEET" not in plain(fitz.open(str(tmp_path / f"set {scale:g}.pdf"))[1].get_text())


def test_the_checks_speak(tmp_path):
    t = example(tmp_path)
    t.sheets[1].box = (200, 200, 300)                                 # over the base plate
    t.sheets[1].marks[0].bubble = (2000, 50)
    t.sheets[0].page = 1
    t.queries[2].need = ""
    t.build()
    w = "\n".join(t.warnings)
    for s in ("S-308: the box covers the drawing", "S-308: bubble 1 is outside the sheet", "S-201 is not written on page 2", "query 3 is PROPOSED"):
        assert s in w


def test_every_query_has_a_callout(tmp_path):
    t = example(tmp_path)
    t.sheets[0].marks.pop()
    with pytest.raises(AssertionError, match=r"without a callout \[4\]"):
        t.build()


def test_a_print_is_never_overwritten(tmp_path, capsys):
    out = tmp_path / "tracker A1.pdf"
    example(tmp_path).save(out)
    assert "1 SOLVED, 1 ANSWERED, 1 PROPOSED, 1 REVIEWER" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="next tag"):
        example(tmp_path).save(out)


def test_rotated_sheet_and_spot(tmp_path):
    t = example(tmp_path)
    src = fitz.open(str(tmp_path / "set 1.pdf"))
    x, y = spot(src[0], "Gutter 300")
    assert 60 < x < 300 and 515 < y < 530
    src[1].set_rotation(90)                                           # a sheet plotted on its side: positions as seen on screen
    src.save(str(tmp_path / "turned.pdf"))
    t.sheets[1] = Sheet("S-308", tmp_path / "turned.pdf", 1, [Mark(1, (600, 440), (600, 560))], (60, 600, 340))
    d = t.build()
    assert t.warnings == [] and d[2].rotation == 0 and d[2].rect.height > d[2].rect.width
    assert spot(d[2], "QUERIES ON THIS SHEET")[1] == pytest.approx(610, abs=3)


if __name__ == "__main__":
    to = Path(sys.argv[1])
    tr = example(to)
    doc = tr.build()
    print(tr.warnings)
    doc.save(str(to / "example.pdf"))
    pic = fitz.open()
    cut = 300                                                         # the table fills the top of its page only
    pg = pic.new_page(width=A3[0], height=cut + 12 + A3[1])
    pg.show_pdf_page(fitz.Rect(0, 0, A3[0], cut), doc, 0, clip=fitz.Rect(0, 0, A3[0], cut))
    pg.show_pdf_page(fitz.Rect(0, cut + 12, A3[0], cut + 12 + A3[1]), doc, 1)
    pg.get_pixmap(dpi=90).save(str(to / "query_tracker_example.png"))
