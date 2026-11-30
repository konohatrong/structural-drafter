r"""
Reading the engineer's markups of a review print (DRAWING_PRODUCTION.md §1.2): the comments on the review PDF and the
edits the engineer saved in a DWG of the set.

    python -m drafter.markups pdf  "<review>.pdf" [out_dir]        list the comments, render each commented page
    python -m drafter.markups dwg  "<engineer's>.dwg" "<our>.dxf"  DXFOUT the DWG and list what changed

- An AutoCAD-plotted PDF carries one "AutoCAD SHX Text" annotation for every SHX text on the sheet (hundreds a page):
  they are not comments and are skipped (`pdf_comments`).
- The DWG is exported with the AutoCAD Core Console (`dwg_to_dxf`); its script must be given by an absolute path
  ("user.scr: Can't find file" otherwise). The xrefs need not resolve.
- A DWG saved by AutoCAD moves coordinates by up to about 1 mm (rounding): an entity removed and one added of the same
  type and layer within `tol` of each other are the same entity and dropped (`dxf_diff`). The original to compare
  with is the DXF the DWG was made from (for the per-scale CAD, the DXF beside it in 06 CAD\out\scaled\<scale>).
"""
import subprocess
import sys
from pathlib import Path

SHX_TITLE = "AutoCAD SHX Text"


# ----------------------------------------------------------------------- PDF comments
def pdf_comments(pdf):
    """the comments of a review PDF: [{page (1-based), type, rect, content, author, date, vertices}] without the
    AutoCAD SHX text annotations"""
    import pymupdf
    out = []
    with pymupdf.open(pdf) as d:
        for i, pg in enumerate(d):
            for a in pg.annots() or []:
                info = a.info or {}
                if info.get("title") == SHX_TITLE or info.get("subject") == SHX_TITLE:
                    continue
                out.append({"page": i + 1, "type": a.type[1], "rect": [round(v, 1) for v in a.rect],
                            "content": (info.get("content") or "").replace("\r", " / "), "author": info.get("title"),
                            "date": info.get("modDate"),
                            "vertices": [tuple(round(c, 1) for c in v) for v in (a.vertices or [])][:20]})
    return out


def render_comment_pages(pdf, out_dir, dpi=110, zoom_dpi=250, pad=60.0):
    """each commented page as PNG (annotations shown) and one close-up round the union of its comments; returns the
    file paths"""
    import pymupdf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    by_page = {}
    for c in pdf_comments(pdf):
        by_page.setdefault(c["page"], []).append(c)
    files = []
    with pymupdf.open(pdf) as d:
        for p, cs in by_page.items():
            pg = d[p - 1]
            f = out_dir / f"p{p:02d}.png"
            pg.get_pixmap(dpi=dpi, annots=True).save(f)
            files.append(f)
            r = pymupdf.Rect(cs[0]["rect"])
            for c in cs[1:]:
                r |= pymupdf.Rect(c["rect"])
            r = (r + (-pad, -pad, pad, pad)) & pg.rect
            f = out_dir / f"p{p:02d}_zoom.png"
            pg.get_pixmap(dpi=zoom_dpi, annots=True, clip=r).save(f)
            files.append(f)
    return files


# ----------------------------------------------------------------------- DWG edits
def dwg_to_dxf(dwg, dxf, timeout=300):
    """DXFOUT a DWG with the AutoCAD Core Console; the script is written beside the DXF with an absolute path"""
    from drafter import acad
    dwg, dxf = Path(dwg).resolve(), Path(dxf).resolve()
    dxf.parent.mkdir(parents=True, exist_ok=True)
    if dxf.exists():
        dxf.unlink()
    scr = dxf.with_suffix(".scr")
    lines = ["FILEDIA 0", "CMDDIA 0", "DXFOUT", acad.q(dxf), "16", "QUIT", "Y"]
    scr.write_bytes(("\r\n".join(lines) + "\r\n").encode("ascii"))
    subprocess.run([acad.ACC, "/i", str(dwg), "/s", str(scr), "/l", "en-US"], capture_output=True, timeout=timeout)
    if not dxf.exists():
        raise RuntimeError(f"DXFOUT failed for {dwg}")
    return dxf


def _geom(e):
    """(type, layer, text or None, points) of a model-space entity"""
    t, lay = e.dxftype(), e.dxf.get("layer", "")
    txt, pts = None, []
    if t == "LINE":
        pts = [e.dxf.start, e.dxf.end]
    elif t == "LWPOLYLINE":
        pts = [(x, y) for x, y, *_ in e.get_points()]
    elif t in ("CIRCLE", "ARC"):
        pts = [e.dxf.center, (e.dxf.radius, 0.0)]
    elif t == "TEXT":                                                 # AutoCAD rewrites the insert of an aligned
        txt = e.dxf.text                                              # text on save: compare its alignment point
        aligned = e.dxf.get("halign", 0) or e.dxf.get("valign", 0)
        pts = [e.dxf.get("align_point", e.dxf.insert) if aligned else e.dxf.insert]
    elif t == "MTEXT":
        txt = e.text
        pts = [e.dxf.insert]
    elif t == "INSERT":
        txt = e.dxf.name if not e.dxf.name.startswith("*") else "*"
        pts = [e.dxf.insert]
    elif t == "HATCH":
        txt = e.dxf.pattern_name
        try:
            from ezdxf import bbox
            b = bbox.extents([e])
            pts = [b.extmin, b.extmax] if b.has_data else []
        except Exception:
            pts = []
    else:
        return None
    return t, lay, txt, [(float(p[0]), float(p[1])) for p in pts]


def dxf_diff(orig, user, tol=1.5):
    """entities removed from and added to the model space of `orig` in `user` (ezdxf documents or paths): two lists of
    (type, layer, text, points); a removed and an added entity of the same type, layer and text whose points agree
    within tol are the same entity (DWG rounding) and are dropped"""
    import ezdxf
    docs = [ezdxf.readfile(str(x)) if not hasattr(x, "modelspace") else x for x in (orig, user)]
    sets = []
    for d in docs:
        sets.append([g for g in (_geom(e) for e in d.modelspace()) if g is not None])
    a, b = sets
    key = lambda g: (g[0], g[1], g[2], len(g[3]))                    # noqa: E731
    pool = {}
    for g in b:
        pool.setdefault(key(g), []).append(g)
    removed = []
    for g in a:
        cands = pool.get(key(g), [])
        hit = next((c for c in cands if all(abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol
                                            for p, q in zip(g[3], c[3]))), None)
        if hit is None:
            removed.append(g)
        else:
            cands.remove(hit)
    added = [g for cs in pool.values() for g in cs]
    return removed, added


def _short(g):
    t, lay, txt, pts = g
    s = f"{t:10s} {lay:22s}"
    if txt:
        s += f" '{str(txt)[:60]}'"
    return s + " " + " ".join(f"({p[0]:.0f},{p[1]:.0f})" for p in pts[:6]) + (" ..." if len(pts) > 6 else "")


def main(argv):
    if len(argv) >= 2 and argv[0] == "pdf":
        cs = pdf_comments(argv[1])
        for c in cs:
            print(f"p{c['page']:>3} {c['type']:10s} {c['rect']} {c['content']!r} ({c['author']}, {c['date']})")
        if len(argv) > 2:
            for f in render_comment_pages(argv[1], argv[2]):
                print("  ->", f)
        print(f"{len(cs)} comment(s)")
    elif len(argv) >= 3 and argv[0] == "dwg":
        dxf = dwg_to_dxf(argv[1], Path(argv[2]).resolve().parent / "_markup_user.dxf")
        removed, added = dxf_diff(argv[2], dxf)
        print(f"REMOVED {len(removed)}")
        for g in removed:
            print("  -", _short(g))
        print(f"ADDED {len(added)}")
        for g in added:
            print("  +", _short(g))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
