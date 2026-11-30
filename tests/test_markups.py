"""drafter.markups: the PDF comments without the AutoCAD SHX text annotations; the DXF diff without DWG rounding"""
import ezdxf
import pymupdf

from drafter import markups


def test_pdf_comments_skip_shx_text(tmp_path):
    d = pymupdf.open()
    pg = d.new_page()
    shx = pg.add_rect_annot(pymupdf.Rect(10, 10, 60, 20))
    shx.set_info(title=markups.SHX_TITLE, content="B1 250 x 600")
    shx.update()
    note = pg.add_freetext_annot(pymupdf.Rect(100, 100, 300, 130), "2 layers 3+2-DB16")
    note.set_info(title="engineer")
    note.update()
    cloud = pg.add_polygon_annot([(50, 200), (150, 200), (150, 260), (50, 260)])
    cloud.update()
    f = tmp_path / "review.pdf"
    d.save(f)
    cs = markups.pdf_comments(f)
    assert [c["type"] for c in cs] == ["FreeText", "Polygon"]
    assert cs[0]["content"] == "2 layers 3+2-DB16" and cs[0]["page"] == 1
    files = markups.render_comment_pages(f, tmp_path / "png")
    assert [p.name for p in files] == ["p01.png", "p01_zoom.png"]


def test_dxf_diff_drops_rounding_keeps_edits():
    a, b = ezdxf.new(), ezdxf.new()
    for d, dy in ((a, 0.0), (b, 0.8)):                                 # the same polyline, moved 0.8 by the DWG save
        d.modelspace().add_lwpolyline([(0, 0 + dy), (1000, 0 + dy), (1000, 500)], dxfattribs={"layer": "S-REBR"})
        d.modelspace().add_text("DB12@200", dxfattribs={"layer": "S-TEXT", "insert": (10, 10)})
    a.modelspace().add_circle((500, 250), 13.75, dxfattribs={"layer": "S-REBR"})    # a dot the engineer deleted
    b.modelspace().add_line((0, 0), (0, -150), dxfattribs={"layer": "S-REBR"})       # a hook leg the engineer added
    removed, added = markups.dxf_diff(a, b)
    assert [(g[0], g[1]) for g in removed] == [("CIRCLE", "S-REBR")]
    assert [(g[0], g[1]) for g in added] == [("LINE", "S-REBR")]
