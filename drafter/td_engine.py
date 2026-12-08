"""
The general drafting engine (first written for the standard set R2, now shared by every current set): document,
layers, pens, dimension styles, leader engine, title-block block, detail blocks, stirrup / crosstie graphics,
table / notes helpers. Import it as `from drafter import td_engine` (one document per process: it is created at
import). Project data and options (PROJ, REVS, KEYPLAN_2, TABLES, LEADER_ORTH, WRAP_UNITS) are set by the job's
own engine or content module. Steel helpers: drafter/steel.py. Rules: docs/general/DRAWING_PRODUCTION.md.

Structure (reference: docs/general/DRAWING_ENGINE.md):
  * every typical detail is N.T.S. and drawn at REAL size (1 unit = 1 mm) with the typical members of
    members.py, annotated for one dummy scale 1:25 (SC): text 2.0 mm = 50 units;
  * each sheet is arranged in MODEL space at real size: sheet i occupies (i * SHEET_DX * SC, 0) ..
    + (W, H) * SC. Detail blocks are inserted at scale 1; view titles, tables, notes and keys are paper-size
    blocks inserted at SC;
  * one layout per sheet: the title block TB-A3-NRW in PAPER space and one locked viewport at 1:25;
  * linetypes from acadiso.lin (the five used are kept in ACADISO), LTSCALE = 3.75 (model), PSLTSCALE = 0, MSLTSCALE = 0 (user, 2026-09-30):
    plotted dash = pattern x 3.75 / 25 = 0.15 x the .lin value;
  * pens by COLOUR (PEN): the plot style NRW-EIT-R2.ctb maps each ACI colour to one lineweight; layer
    lineweights are generated from the same table only so the screen matches the plot.

Rule    : normal drawing rule (2.0 / 2.8 text, 2 mm arrows, standard pens) - detail sheets.
Used by : jobs/standard_set_R2 (td_columns.py, td_beams.py, td_slabs.py), jobs/steel_roof_truss (srt_engine.py).
Guides  : docs/general/ (DRAWING_ENGINE.md, annotation guide, symbols, drawing production)
"""
import math
import sys
from pathlib import Path

import ezdxf
from ezdxf import bbox
from ezdxf.path import make_path
from ezdxf.enums import TextEntityAlignment as TA, MTextEntityAlignment as MA

from .pens import PEN, LTS         # pens by colour, LTSCALE: no side effects, so plot.py can read them too
from . import i18n                 # a second language (opt-in by DRAFTER_LANG); no effect when off


# --------------------------------------------------------------------------- project data
PROJ = dict(
    code="STR",
    owner="[ OWNER NAME ]",
    project="[ PROJECT NAME ]",
    location="[ BUILDING / LOCATION ]",
    office="[ DESIGN OFFICE NAME ]",
    office2="[ ADDRESS / TEL. / E-MAIL ]",
    date="29/09/2026",
    stage="D", rev="A",
)
SHEETS = []            # filled by the content module: (series, title lines, scale text)
EXT = {}               # model extents per view key, filled by the content module (capture)
WARNINGS = []          # layout problems found while building: build.py exits non-zero when there are any
AN_B = r"\fArial Narrow|b1|i0|c0|p34;"   # MTEXT inline bold Arial Narrow


def dwg_no(series):
    return f"{PROJ['code']}-ST-{series}-{PROJ['stage']}-{PROJ['rev']}"


def hdr(s):
    """MTEXT paragraph header: bold, 2.8 mm."""
    return "{" + AN_B + r"\H2.8;" + s + "}"


def warn(msg):
    """report a layout problem: printed as '!! msg' and collected in WARNINGS so the build fails"""
    WARNINGS.append(msg)
    print(f"  !! {msg}")


# --------------------------------------------------------------------------- document setup
doc = ezdxf.new("R2018", setup=False, units=4)
doc.header["$MEASUREMENT"] = 1
SC = 25.0                          # dummy arranging scale: every typical detail is N.T.S., placed at 1:25
doc.header["$LTSCALE"] = LTS                       # LTSCALE: pens.py
doc.header["$PSLTSCALE"] = 0
# MSLTSCALE 0 is set by plot.py (not a DXF header variable) and saved into the DWG
doc.header["$LWDISPLAY"] = 1
doc.header["$CELTSCALE"] = 1.0
doc.header["$TEXTSTYLE"] = "AN"
doc.header["$PLINEGEN"] = 1        # dash pattern runs continuously along polylines

# family name as well: AutoCAD resolves a TrueType font through the Windows font registry, where the file name
# differs between installs (ARIALN.TTF / ARIALN_0.TTF); without it, it substitutes an SHX font
doc.styles.add("AN", font="ARIALN.TTF").set_extended_font_data(family="Arial Narrow")
doc.styles.add("ANB", font="ARIALNB.TTF").set_extended_font_data(family="Arial Narrow", bold=True)

# Linetypes: AutoCAD's own acadiso.lin definitions, verbatim (user, 2026-09-30), kept here so a build needs no
# AutoCAD profile. Same in the 2024 and 2026 acadiso.lin, in file order. Plotted = pattern x LTS / SC.
ACADISO = """\
*CENTER,Center ____ _ ____ _ ____ _ ____ _ ____ _ ____
A, 31.75, -6.35, 6.35, -6.35
*DASHED,Dashed __ __ __ __ __ __ __ __ __ __ __ __ __ _
A, 12.7, -6.35
*HIDDEN,Hidden __ __ __ __ __ __ __ __ __ __ __ __ __ __
A, 6.35, -3.175
*HIDDENX2,Hidden (2x) ____ ____ ____ ____ ____ ____ ____
A, 12.7, -6.35
*PHANTOM,Phantom ______  __  __  ______  __  __  ______
A, 31.75, -6.35, 6.35, -6.35, 6.35, -6.35
"""
LT_USED = ("HIDDEN", "HIDDENX2", "CENTER", "PHANTOM", "DASHED")


def _load_lin(lin, names):
    txt = lin.splitlines()
    for k, ln in enumerate(txt):
        if ln.startswith("*"):
            name, desc = (ln[1:].split(",", 1) + [""])[:2]
            if name.strip() in names:
                pat = [float(v) for v in txt[k + 1].split(",")[1:] if v.strip()]
                doc.linetypes.add(name.strip(), pattern=[sum(abs(x) for x in pat)] + pat, description=desc.strip())


_load_lin(ACADISO, LT_USED)
HID, HID_FINE, CEN, PHAN = "HIDDENX2", "HIDDEN", "CENTER", "PHANTOM"   # plotted 1.9/0.95, 0.95/0.48, 4.8/1/1/1

# name, ACI colour, linetype, plot. The lineweight is the colour's pen (PEN) - never set per layer by hand.
GREY = 8
LAYERS = [
    ("S-FRAME", 10, "Continuous", True),
    ("S-TTLB", 4, "Continuous", True),
    ("S-TTLB-THIN", 8, "Continuous", True),
    ("S-ZONE", 8, "Continuous", True),
    ("S-ZONE-DASH", 8, HID_FINE, True),             # notional line: critical section, zone limit
    ("S-STIR-ELEV", 8, HID_FINE, True),             # stirrups / ties seen in ELEVATION: secondary, grey hidden (GD-01)
    ("S-TEXT", 7, "Continuous", True),
    ("S-TITLE", 4, "Continuous", True),
    ("S-DIMS", 2, "Continuous", True),
    ("S-ANNO", 3, "Continuous", True),
    ("S-SYMB", 6, "Continuous", True),
    ("S-CONC", 4, "Continuous", True),               # concrete CUT (sections, plan sections)
    ("S-CONC-VIS", 5, "Continuous", True),           # concrete SEEN (plan, elevation)
    ("S-CONC-HIDN", 252, HID, True),
    ("S-CONC-JNT", 8, "Continuous", True),           # chamfer arris
    ("S-CJOINT", 5, "Continuous", True),             # construction joint zig-zag
    ("S-LEAN", 7, "Continuous", True),
    ("S-SOIL", 5, "Continuous", True),
    ("S-EXCV", 252, HID, True),                      # excavation line (temporary cut)
    ("S-HATCH", 9, "Continuous", True),
    ("S-HATCH-SAND", 7, "Continuous", True),         # sand / fill stipple: dots need a full pen to show (user 2026-09-30)
    ("S-PROP", 6, PHAN, True),
    ("S-CENT", 3, CEN, True),                        # centre / grid / reference line
    ("S-CUTL", 6, CEN, True),                        # cutting plane
    ("S-BREAK", 8, "Continuous", True),
    ("S-REBR", 1, "Continuous", True),               # main reinforcement
    ("S-REBR-SEC", 30, "Continuous", True),          # secondary (DB10) / stirrup class
    ("S-REBR-NF", 252, "Continuous", True),          # bars of a NON-FOCUS element (the member the detail is not about): grey
    ("S-DWL", 1, "Continuous", True),
    ("S-DWL-SLV", 8, "Continuous", True),
    ("S-DRAIN", 5, "Continuous", True),
    ("S-DRAIN-HIDN", 252, HID, True),
    ("S-GEOT", 3, HID_FINE, True),
    ("S-MEMB", 3, HID_FINE, True),                  # polyethylene sheet under a slab on ground
    ("S-JOINT", 6, "Continuous", True),
    ("S-JFILL", 8, "Continuous", True),
    ("S-SURCH", 3, "Continuous", True),
    ("S-VPORT", 9, "Continuous", False),
    ("S-DET", 7, "Continuous", True),                # detail block inserts
    ("S-SHEET", 9, "Continuous", False),             # paper edge of a model-space sheet (no plot)
    ("S-TB-AREA", 9, "Continuous", False),           # drawing area of a title block (no plot)
]
LAYER_LW = {n: PEN[c][0] for n, c, lt, plot in LAYERS}
for n, c, lt, plot in LAYERS:
    lay = doc.layers.add(n, color=c, linetype=lt)
    lay.dxf.lineweight = PEN[c][0]                   # screen display only; the plot takes the pen from the CTB
    lay.dxf.plot = 1 if plot else 0


def dimstyle(name, scale):
    ds = doc.dimstyles.new(name)
    d = ds.dxf
    d.dimscale = scale
    d.dimtxt = 2.0
    d.dimtsz = 0.0          # arrowheads, not ticks
    d.dimblk = ""           # "" = closed filled arrowhead
    d.dimasz = 2.0          # arrowhead length 2.0 mm (plotted)
    d.dimexe = 2.0          # extension beyond dim line (~2 mm, EIT 3.2.2)
    d.dimexo = 1.0          # small gap from object
    d.dimgap = 0.6
    d.dimtad = 1
    d.dimtih = 0            # text aligned with dim line
    d.dimtoh = 0
    d.dimdec = 0
    d.dimtxsty = i18n.dim_style(doc)          # "AN"; TH Sarabun on the Thai edition (drafter.i18n)
    d.dimlwd = -1           # ByLayer: the pen comes from the colour (PEN / CTB)
    d.dimlwe = -1
    d.dimclrd = 2
    d.dimclre = 8           # extension lines grey (ACI 8 -> 50 % screened by NRW-EIT.ctb), like grid lines
    d.dimclrt = 7
    d.dimtofl = 1
    d.dimatfit = 3
    d.dimtmove = 1          # narrow space: text outside with leader-less move (EIT Fig 3.8)
    d.dimdli = 5.0
    d.dimzin = 8
    return name


DS = {s: dimstyle(f"EIT-{s}", s) for s in (1, 2, 5, 10, 20, 25, 40, 50, 100)}

msp = doc.modelspace()


# --------------------------------------------------------------------------- drawing helpers
def A(layer, **kw):
    kw["layer"] = layer
    return kw


def pline(sp, pts, layer, close=False):
    e = sp.add_lwpolyline(pts, close=close, dxfattribs=A(layer))
    e.dxf.flags = e.dxf.flags | 128          # PLINEGEN: continuous linetype across vertices
    return e


def line(sp, p1, p2, layer):
    return sp.add_line(p1, p2, dxfattribs=A(layer))


def text(sp, s, p, h, layer="S-TEXT", align=TA.BOTTOM_LEFT, rot=0, style="AN"):
    en = style
    s, style = i18n.draw(sp.doc, s, style)       # a second language (opt-in, drafter.i18n); unchanged when off
    if i18n.fallback(s, style):                  # a glyph the Thai font lacks: that run in Arial Narrow beside it
        return i18n.mixed_text(sp, s, p, h, A(layer), align, rot, style, en)
    if style != en:                              # Thai: on the English baseline (i18n.place)
        p, align = i18n.place(p, h, align, rot, en)
    t = sp.add_text(s, height=h, rotation=rot, dxfattribs=A(layer, style=style))
    t.set_placement(p, align=align)
    return t


def mtext(sp, s, p, h, width, layer="S-TEXT", attach=MA.TOP_LEFT, style="AN", spacing=1.0):
    en = style
    s, style = i18n.draw(sp.doc, s, style)
    if i18n.fallback(s, style):
        s = i18n.inline_fallback(s, style)
    if style != en and width:        # Thai: AutoCAD measures Thai MTEXT wider than its TEXT and re-wrapped a line
        width *= i18n.MTEXT_SLACK    # that fitted (Thai A95 markup); the lines are wrapped already (width 0 is not
                                     # measured by ezdxf: the details grew past the frame)
    m = sp.add_mtext(s, dxfattribs=A(layer, style=style, char_height=h, width=width))
    if style != en:
        m.dxf.line_spacing_style = 2                  # exactly: the tall Thai marks do not stretch the pitch
    m.dxf.line_spacing_factor = spacing
    m.set_location(insert=p, attachment_point=attach)
    return m


# hatch pattern scale per 1 mm of plotted spacing and per unit view scale
# (ezdxf ISO pattern set: ANSI31 pitch 3.175, EARTH ~6.35, GRAVEL ~25)
PAT_K = {"ANSI31": 1 / 3.175, "EARTH": 1 / 6.35, "GRAVEL": 1 / 5.0, "AR-CONC": 0.005, "AR-SAND": 1 / 40.0}


def pscale(pattern, S, paper_mm):
    """pattern scale giving ~paper_mm plotted pitch in a 1:S view"""
    return PAT_K[pattern] * S * paper_mm


# ---- drawn reinforcement and hatching conventions (user rule, 2026-11-28; RC §19.4.1, EIT §19.2.1). Opt-in: a set
# turns them on with drawn_conventions(); the issued standard sets keep their output until their next revision.
DRAW_COVER = None      # mm (model): a bar drawn as a line sits this far from the concrete face it runs along (35),
                       # whatever the true cover - the cover is in the notes / TABLE; helper bar_line()
BAR_FILLET = None      # mm (model): every bend and hook of a bar drawn at this radius (20) in place of 3.5 db
DOT_PAPER = None       # mm plotted: every bar dot this radius (0.55 = a 1.1 mm dot) whatever the bar; the size is in
                       # the text
HATCH_EDGE = False     # every pattern hatch grey, with its boundary drawn as a grey polyline on the hatch's layer,
                       # both put behind the other entities of their layout
GREYS = (8, 9, 252, 253, 254)
_HATCH_FRONT = {}      # layout -> number of hatch entities put at the front of its entity space (drawn first)
_HATCH_WARNED = set()


def drawn_conventions(cover=35.0, fillet=20.0, dot_paper=0.55, hatch_edge=True):
    """turn on the drawn-bar and hatch conventions (user rule, 2026-11-28): bar lines 35 mm from the face they run
    along, bends and hooks at R 20 mm, dots one size, pattern hatches grey with a grey boundary"""
    global DRAW_COVER, BAR_FILLET, DOT_PAPER, HATCH_EDGE
    DRAW_COVER, BAR_FILLET, DOT_PAPER, HATCH_EDGE = cover, fillet, dot_paper, hatch_edge


def bar_line(true_offset):
    """offset of a bar LINE from the concrete face it runs along: DRAW_COVER when set (a drawing convention), else
    the true offset (cover + links + db / 2) the caller computed"""
    return DRAW_COVER if DRAW_COVER is not None else true_offset


def _to_back(sp, ents):
    """put ents at the front of sp's entity space (in their order, after the hatches already there): drawn first,
    under outlines, bars and text - the order survives a copy into another drawing (scale DWGs)"""
    es = sp.entity_space
    k = _HATCH_FRONT.get(id(sp), 0)
    for e in ents:
        es.remove(e)
        es.insert(k, e)
        k += 1
    _HATCH_FRONT[id(sp)] = k


def hatch(sp, pts, pattern, scale, layer="S-HATCH", angle=0.0, islands=()):
    h = sp.add_hatch(color=256, dxfattribs=A(layer))
    h.paths.add_polyline_path(pts, is_closed=True, flags=1)
    for isl in islands:
        h.paths.add_polyline_path(isl, is_closed=True, flags=16)   # BOUNDARY_PATH_OUTERMOST = island
    if pattern == "SOLID":
        h.set_solid_fill(color=256)
    else:
        h.set_pattern_fill(pattern, scale=scale, angle=angle, color=256)
        if HATCH_EDGE:                                              # user rule, 2026-11-28 (RC 19.4.1)
            col = doc.layers.get(layer).color if layer in doc.layers else None
            if col not in GREYS and layer not in _HATCH_WARNED:
                _HATCH_WARNED.add(layer)
                warn(f"hatch on layer {layer} (colour {col}): HATCH_EDGE needs a grey hatch layer (RC 19.4.1)")
            edges = [sp.add_lwpolyline([(p[0], p[1]) for p in q], close=True, dxfattribs=A(layer))
                     for q in (pts, *islands)]
            _to_back(sp, [*edges, h])
    return h


def circle_pts(c, r, n=32):
    return [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def dot(sp, c, r, layer="S-REBR"):
    h = sp.add_hatch(color=256, dxfattribs=A(layer))
    ep = h.paths.add_edge_path()
    ep.add_arc(c, r, 0, 360)
    h.set_solid_fill(color=256)
    sp.add_circle(c, r, dxfattribs=A(layer))


def arrowhead(sp, tip, frm, size, layer="S-ANNO"):
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    bx, by = tip[0] - ux * size, tip[1] - uy * size
    w = size * 0.3
    sp.add_solid([tip, (bx - uy * w, by + ux * w), (bx + uy * w, by - ux * w)], dxfattribs=A(layer))


# --------------------------------------------------------------------------- annotation engine
# See ANNOTATION_ALIGNMENT_GUIDE.md. Views register notes with leader(); capture() then lays them out:
#  * COLUMN mode (sides "L"/"R"): all notes of a side share one knee x, so text edges align on one line
#    (L = right-justified, R = left-justified). Notes are stacked top-down in the order of their targets,
#    at a uniform pitch, as close as possible to their target height, avoiding reserved y-bands.
#  * ROW mode (sides "T"/"B"): notes share one knee y above / below the view, ordered by target x.
#  * One straight leader segment + 3 mm horizontal shelf. Crossing leaders are swapped.
from .fonts import text_w, wrap as _wrap                         # noqa: E402  widths from the Arial Narrow TTFs

WRAP_UNITS = False     # True: a number and its unit stay on one line (a project opts in; the R2 sets keep their wrap)


def wrap(s, h, width):
    return _wrap(s, h, width, keep_units=WRAP_UNITS)


TXT_H = 2.0            # note text height, paper mm
PITCH = TXT_H * 5 / 3  # MTEXT line pitch at spacing factor 1.0
SHELF = 3.0            # horizontal shelf, paper mm
TGAP = 1.0             # shelf end -> text / bubble
BUB_R = 2.0            # bar-mark bubble radius (4 mm dia)
NGAP = 1.6             # clear gap between stacked notes, paper mm
ARROW = 2.0            # filled leader arrowhead length, paper mm
RING_K = 2.0           # open-circle terminator: Ø = 2 x drawn bar diameter (bars cut in section)
RISE = 3.0             # rise of a note above a HORIZONTAL target (a leader cannot run along the line it points at)
ORTH_RISE = 5.0        # orthogonal mode: a note sits this far off a HORIZONTAL target, on the free side, so its L has
ORTH_LEG_MIN = 3.0     # a real vertical leg; an L whose leg would be shorter than this is not used (user 2026-10-03)
BOLT_RING_K = 1.25     # open circle on a bolt / hole seen end-on: diameter 1.25 x the HOLE size, centred
# Leader form by target (user 2026-09-30): a vertical line, a point / bar dot or an area is reached by ONE horizontal
# segment (note at the target height, no leg, no angle at the arrow); a horizontal line gets the inclined leg. The two
# forms mix freely within a detail.
LEG_ANGLES = (45.0, 60.0)   # inclined leg angles (from horizontal), in order of preference
HLINE_CLEAR = 1.5      # a leader's horizontal run keeps this clear of horizontal drawing lines (paper mm)
_HSEGS = []            # horizontal drawing segments of the current view: (x0, x1, y)
_VSEGS = []            # vertical drawing segments of the current view: (x, y0, y1)
SNAP_DY = 2.0          # a note this close (paper mm) to its target's height gets ONE straight leader, no leg (user
                       # 2026-09-30: "no need angle for leader if single leader used")
_SOLIDS = []           # solid-filled regions of the view: ("p", pts) polygons / ("c", cx, cy, r) circles
_BARS = []             # bar / dowel centre-line segments: (x0, y0, x1, y1, half plotted pen mm)
_DIMSEGS = []          # dimension + extension lines of the current view: (x0, y0, x1, y1) - leaders never cross them
DIM_CLEAR = 1.2        # a leader's horizontal run keeps this clear of a dimension / extension line end (paper mm)
EDGE_GAP = 0.05        # arrow tip stops this far outside a filled object's edge (paper mm)

_NOTES = None
_CFG = {}
LEADER_ORTH = False    # True: route leaders as single straight segments (0 / 90 / 180 / 270 deg) or two-segment
                       # orthogonal L-shapes where they fit, inclined legs only as the fallback, and pick for each
                       # note the shape that crosses no other leader, dimension or note text (a project opts in)
_BOXES = []          # true note text boxes (ezdxf under-measures multi-line MTEXT)
_TBOXES = []         # note text (+ bar-mark bubble) boxes of the current view: (x0, y0, x1, y1, S, text)
NOTE_CLEAR = 0.5     # two note texts of one view keep at least this clear of each other (paper mm)


def note_cfg(**kw):
    """per-view layout settings (model units): xL / xR = knee x of the columns, yT / yB = knee y of rows,
    avoidL / avoidR = list of (y0, y1) bands the notes must not occupy; free=True draws notes as given."""
    _CFG.update(kw)


def leader(sp, tip, knee, s, S, side="R", width=48, layer="S-ANNO", dot_tip=False, mark=None, ring=0, fixed=False,
           bolt=0):
    """ring=db: bar cut in section -> open circle of 2 x the drawn bar diameter round the bar dot.
    bolt=dh: a bolt or hole seen end-on, tip at its centre, dh = HOLE diameter -> open circle of BOLT_RING_K x dh
    (model size, user rule 2026-10-03).
    fixed=True: drawn at the given knee (not packed), but after the view is collected so the edge rule applies."""
    n = dict(sp=sp, tip=tip, knee=knee, s=s, S=S, side=side, width=width, layer=layer,
             dot=dot_tip and not (ring or bolt), mark=mark, ring=ring or (1 if bolt else 0),
             ring_r=BOLT_RING_K * bolt / 2 if bolt else None, fixed=fixed or _CFG.get("free", False))
    if _NOTES is None:
        n["lines"] = wrap(s, TXT_H, width - (2 * BUB_R + TGAP if mark else 0))
        _draw_note(n, knee)
    else:
        _NOTES.append(n)


def leader_path(tip, knee, S, angles=LEG_ANGLES, xmin=None):
    """target -> inclined leg at a standard angle (45 / 60 deg) -> horizontal run -> knee.
    Falls back to one straight line only if no standard leg fits (steeper than 60 deg)."""
    tx, ty = tip
    kx, ky = knee
    dx, dy = kx - tx, ky - ty
    if abs(dy) < 0.3 * S or abs(dx) < 0.3 * S:
        return [tip, knee]
    for a in angles:
        run = abs(dy) / math.tan(math.radians(a))
        if run <= abs(dx) - 1.0 * S:
            lx = tx + math.copysign(run, dx)
            if xmin is not None and lx < xmin:
                continue
            return [tip, (lx, ky), knee]
    return [tip, knee]


def _pip(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _seg_d(x, y, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
    return math.hypot(x - x0 - t * dx, y - y0 - t * dy)


def _in_filled(q, S):
    x, y = q
    for f in _SOLIDS:
        if f[0] == "c":
            if math.hypot(x - f[1], y - f[2]) <= f[3]:
                return True
        elif _pip(x, y, f[1]):
            return True
    for x0, y0, x1, y1, hw in _BARS:
        if _seg_d(x, y, x0, y0, x1, y1) <= hw * S:
            return True
    return False


def edge_tip(tip, toward, S):
    """slide an arrow tip along the leader until it sits just outside the filled object it touches,
    so the arrowhead never disappears into a black bar, strip or sealant fill"""
    if not _in_filled(tip, S):
        return tip
    dx, dy = toward[0] - tip[0], toward[1] - tip[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    t, step = 0.0, 0.02 * S
    while t < 10 * S and _in_filled((tip[0] + ux * t, tip[1] + uy * t), S):
        t += step
    t += EDGE_GAP * S
    return (tip[0] + ux * t, tip[1] + uy * t)


def _target_kind(n):
    """'H' when the tip sits on a horizontal drawing line only (needs an inclined leg), else 'V' (a vertical line, a
    corner, a dot, a ring or an area: one horizontal leader)"""
    if n["ring"] or n["dot"]:
        return "V"
    S = n["S"]
    tx, ty = n["tip"]
    tol = 0.6 * S
    on_h = any(x0 - tol <= tx <= x1 + tol and abs(y - ty) < tol for x0, x1, y in _HSEGS)
    on_v = any(abs(x - tx) < tol and y0 - tol <= ty <= y1 + tol for x, y0, y1 in _VSEGS)
    return "H" if on_h and not on_v else "V"


def _rise(n):
    if _target_kind(n) != "H":
        return 0.0
    if not LEADER_ORTH:
        return RISE
    # orthogonal mode: away from the object - the side with fewer drawing lines just beyond the edge
    S = n["S"]
    tx, ty = n["tip"]
    near = lambda sg: sum(1 for x0, x1, y in _HSEGS if x0 <= tx <= x1 and 0.1 * S < sg * (y - ty) <= 4.0 * S)
    return ORTH_RISE if near(1) <= near(-1) else -ORTH_RISE


def _snap_tip(n, knee):
    """a target within SNAP_DY of the note's height: slide the tip along a vertical target line to the knee height
    (one horizontal leader), else mark the leader straight (one line, no inclined leg)"""
    S = n["S"]
    tx, ty = n["tip"]
    kx, ky = knee
    if n["ring"] or n["dot"] or n["side"] not in ("L", "R") or not (1e-6 < abs(ky - ty) < SNAP_DY * S):
        return
    for x, y0, y1 in _VSEGS:
        if abs(x - tx) < 0.6 * S and y0 - 1e-6 <= min(ty, ky) and max(ty, ky) <= y1 + 1e-6:
            n["tip"] = (tx, ky)
            return
    tol = 0.6 * S
    on_line = any(x0 - tol <= tx <= x1 + tol and abs(y - ty) < tol for x0, x1, y in _HSEGS) or         any(abs(x - tx) < tol and y0 - tol <= ty <= y1 + tol for x, y0, y1 in _VSEGS)
    if not on_line and not _in_filled((tx, ky), S) and not _in_filled((tx, ty), S):
        n["tip"] = (tx, ky)                             # an area target: move the arrow point up / down inside it
        return
    n["straight"] = True


def _path_of(n, knee):
    if n.get("path") and n["path"][-1] == knee:
        return n["path"]
    if n.get("straight"):
        return [n["tip"], knee]
    row = n["side"] in ("T", "B")
    sgn = -1 if n["side"] == "L" else 1
    if (knee[0] - n["tip"][0]) * sgn < 0:          # run would double back over the text -> direct leg
        return [n["tip"], knee]
    return leader_path(n["tip"], knee, n["S"], angles=(60.0, 45.0) if row else LEG_ANGLES,
                       xmin=n.get("xmin"))


def _draw_note(n, knee):
    sp, S, side = n["sp"], n["S"], n["side"]
    h = TXT_H * S
    sgn = -1 if side == "L" else 1
    kx, ky = knee
    ex = kx + sgn * SHELF * S
    _snap_tip(n, knee)
    path = _path_of(n, knee)
    tip = n["tip"]
    if n["ring"]:                                     # open circle, leader starts on its edge
        rr = n.get("ring_r") or RING_K * rdot(n["ring"], S)
        sp.add_circle(tip, rr, dxfattribs=A(n["layer"]))
        dx, dy = path[1][0] - tip[0], path[1][1] - tip[1]
        L = math.hypot(dx, dy) or 1.0
        tip = (tip[0] + dx / L * rr, tip[1] + dy / L * rr)
    if not n["ring"] and not n["dot"]:
        tip = edge_tip(tip, path[1], S)
    pline(sp, [tip] + path[1:] + [(ex, ky)], n["layer"])
    pts = [tip] + path[1:] + [(ex, ky)]
    for (x0, y0, x1, y1) in _DIMSEGS:                 # a leader crossing a dimension reads as part of it
        if any(_cross(p, q, (x0, y0), (x1, y1)) for p, q in zip(pts[:-1], pts[1:])):
            warn(f"leader crosses a dimension: '{n['s'][:40]}'")
            break
    if n["dot"]:
        dot(sp, tip, 0.35 * S, n["layer"])
    elif not n["ring"]:
        arrowhead(sp, tip, path[1], ARROW * S, n["layer"])
    tx = ex + sgn * TGAP * S
    bx = tx                                           # near edge of the bubble / text
    if n["mark"]:
        cx = tx + sgn * BUB_R * S
        sp.add_circle((cx, ky), BUB_R * S, dxfattribs=A("S-SYMB"))
        text(sp, str(n["mark"]), (cx, ky), (TXT_H if len(str(n["mark"])) < 2 else 1.7) * S, "S-TEXT",
             TA.MIDDLE_CENTER, style="ANB")
        tx = cx + sgn * (BUB_R + TGAP) * S
    body = "\\P".join(n["lines"])
    if side == "T":          # text grows upward; leader on the line nearest the view (last line)
        att, ty = MA.BOTTOM_LEFT, ky - h / 2
    elif side == "L":
        att, ty = MA.TOP_RIGHT, ky + h / 2
    else:                    # R and B: leader on the first line
        att, ty = MA.TOP_LEFT, ky + h / 2
    wmax = max(text_w(l, TXT_H) for l in n["lines"]) * 1.04 + 0.5      # box = measured lines, no re-wrap
    if i18n.ACTIVE and any(i18n.has_thai(l) for l in n["lines"]):
        # Thai: one TEXT per line where the MTEXT lines would be (AutoCAD re-wraps Thai MTEXT at its own word breaks
        # and ezdxf mis-measures its box; markup of the Thai A95, 07/12/2026)
        ta = {MA.BOTTOM_LEFT: TA.BOTTOM_LEFT, MA.TOP_RIGHT: TA.TOP_RIGHT}.get(att, TA.TOP_LEFT)
        nl = len(n["lines"])
        for k, ln in enumerate(n["lines"]):
            dy = (nl - 1 - k) * PITCH * S if att == MA.BOTTOM_LEFT else -k * PITCH * S
            text(sp, ln, (tx, ty + dy), h, "S-TEXT", ta)
    else:
        mtext(sp, body, (tx, ty), h, wmax * S, attach=att)
    hbox = (len(n["lines"]) - 1) * PITCH * S + h
    x0, x1 = (tx - wmax * S, tx) if side == "L" else (tx, tx + wmax * S)
    y1 = ty + hbox if side == "T" else ty
    _BOXES.append((min(x0, kx), y1 - hbox - 0.6 * S, max(x1, kx), y1))
    y0 = y1 - hbox
    if n["mark"]:
        x0, x1 = min(x0, bx), max(x1, bx)
        y0, y1 = min(y0, ky - BUB_R * S), max(y1, ky + BUB_R * S)
    _TBOXES.append((x0, y0, x1, y1, S, n["s"]))


def _check_note_overlap():
    """a view's notes are finished: no two note texts (fixed or packed) overlap or come closer than NOTE_CLEAR"""
    for i, (a0, b0, a1, b1, Sa, s) in enumerate(_TBOXES):
        for c0, d0, c1, d1, Sb, _ in _TBOXES[i + 1:]:
            g = NOTE_CLEAR * min(Sa, Sb)
            if a0 < c1 + g and c0 < a1 + g and b0 < d1 + g and d0 < b1 + g:
                warn(f"note overlaps another note: '{s[:40]}'")


def _pack(lens, desired, bands=(), item_bands=None):
    """1-D packing along u (increasing). Items keep their order and are shifted as little as possible
    from their desired start (cluster averaging), then pushed out of reserved bands."""
    blocks = []
    for i in range(len(lens)):
        blocks.append([desired[i], [i]])
        while len(blocks) > 1:
            (s0, ids0), (s1, ids1) = blocks[-2], blocks[-1]
            if s0 + sum(lens[k] for k in ids0) <= s1:
                break
            ids = ids0 + ids1
            cum, acc = [], 0.0
            for k in ids:
                cum.append(acc)
                acc += lens[k]
            blocks[-2:] = [[sum(desired[k] - c for k, c in zip(ids, cum)) / len(ids), ids]]
    starts = [0.0] * len(lens)
    for st, ids in blocks:
        acc = st
        for k in ids:
            starts[k] = acc
            acc += lens[k]
    prev_end = -1e18
    for k in range(len(lens)):
        u = max(starts[k], prev_end)
        moved = True
        while moved:
            moved = False
            for b0, b1 in bands:
                if u < b1 and u + lens[k] > b0:
                    u = b1
                    moved = True
            for b0, b1 in (item_bands[k] if item_bands else ()):
                if b0 < u < b1:                       # start (= leader run) inside a forbidden strip
                    u = b1
                    moved = True
        starts[k] = u
        prev_end = u + lens[k]
    return starts


def _cross(p1, p2, q1, q2):
    def o(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (o(p1, p2, q1) * o(p1, p2, q2) < 0) and (o(q1, q2, p1) * o(q1, q2, p2) < 0)


# ----------------------------------------------------------------------- clean dimensioning check
# Every drawing: (1) no extension line crosses another dimension's dimension line, (2) no dimension line
# crosses another, (3) nothing (geometry, centre lines, other dimensions) passes through a dimension text.
TXT_CLEAR = 0.3        # paper mm kept around a dimension text box


def _seg_hits_box(a, b, box):
    """segment a-b passes through the rectangle box = (x0, y0, x1, y1) (Liang-Barsky clip)"""
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, x0 - box[0]), (dx, box[2] - x0), (-dy, y0 - box[1]), (dy, box[3] - y0)):
        if abs(pp) < 1e-12:
            if qq < 0:
                return False
            continue
        r = qq / pp
        if pp < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return False
    return t1 - t0 > 1e-6


def _dim_parts(e):
    """split a rendered linear DIMENSION into dimension-line segments, extension-line segments, text box"""
    ang = math.radians(e.dxf.get("angle", 0.0) or 0.0)
    ux, uy = math.cos(ang), math.sin(ang)
    try:
        S = float(e.dxf.dimstyle.split("-")[-1])
    except ValueError:
        S = 1.0
    dl, ext, box = [], [], None
    for v in e.virtual_entities():
        if v.dxftype() == "LINE":
            a, b = (v.dxf.start.x, v.dxf.start.y), (v.dxf.end.x, v.dxf.end.y)
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 1e-6:
                continue
            par = abs(((b[0] - a[0]) * ux + (b[1] - a[1]) * uy) / L) > 0.99
            (dl if par else ext).append((a, b))
        elif v.dxftype() == "MTEXT":
            txt = v.plain_text().strip()
            h = v.dxf.char_height
            w = text_w(txt, h / S, "AN") * S
            ins = v.dxf.insert
            rot = math.radians(v.dxf.get("rotation", 0.0) or 0.0)
            if v.dxf.hasattr("text_direction"):
                td = v.dxf.text_direction
                rot = math.atan2(td.y, td.x)
            ap = v.dxf.get("attachment_point", 5)
            fx = {1: 0, 2: -0.5, 3: -1, 4: 0, 5: -0.5, 6: -1, 7: 0, 8: -0.5, 9: -1}[ap]
            fy = {1: -1, 2: -1, 3: -1, 4: -0.5, 5: -0.5, 6: -0.5, 7: 0, 8: 0, 9: 0}[ap]
            c, sn = math.cos(rot), math.sin(rot)
            pts = []
            for lx, ly in ((fx * w, fy * h), ((fx + 1) * w, fy * h), ((fx + 1) * w, (fy + 1) * h), (fx * w, (fy + 1) * h)):
                pts.append((ins.x + lx * c - ly * sn, ins.y + lx * sn + ly * c))
            g = TXT_CLEAR * S
            box = (min(q[0] for q in pts) + g, min(q[1] for q in pts) + g,
                   max(q[0] for q in pts) - g, max(q[1] for q in pts) - g)
            box = (box, txt)
    return dict(S=S, dl=dl, ext=ext, box=box, name=(box[1] if box else "?"))


def check_dims(view, new):
    """print every unclean dimension crossing in one view (called by capture)"""
    dims = [_dim_parts(e) for e in new if e.dxftype() == "DIMENSION"]
    if not dims:
        return
    geo = []                                          # drawing segments (lines, polylines; not hatch fill)
    for e in new:
        if e.dxftype() in ("LINE", "LWPOLYLINE") and e.dxf.layer not in ("S-HATCH", "S-HATCH-SAND", "S-WELD", "Defpoints"):
            pts = [(v.x, v.y) for v in make_path(e).flattening(1.0)]
            geo += [(a, b, e.dxf.layer) for a, b in zip(pts[:-1], pts[1:])]
    seen = set()

    def once(msg):
        if msg not in seen:
            seen.add(msg)
            warn(f"{view}: {msg}")
    for i, A in enumerate(dims):
        for j, B in enumerate(dims):
            if i == j:
                continue
            tip = 2.5 * B["S"]                             # arrow length + 0.5 mm: a chain's shared end is fine
            for ea, eb in A["ext"]:
                for da, db in B["dl"]:
                    if _cross(ea, eb, da, db):
                        # intersection distance from the dim-line ends
                        L = math.hypot(db[0] - da[0], db[1] - da[1])
                        ux, uy = (db[0] - da[0]) / L, (db[1] - da[1]) / L
                        t = ((ea[0] - da[0]) * ux + (ea[1] - da[1]) * uy) if abs(ux) < 0.5 else \
                            ((ea[0] - da[0]) * ux + (ea[1] - da[1]) * uy)
                        if tip < t < L - tip:
                            once(f"extension line of '{A['name']}' crosses dimension line '{B['name']}'")
            if i < j:
                for pa, pb in A["dl"]:
                    for qa, qb in B["dl"]:
                        par = abs((pb[0] - pa[0]) * (qb[1] - qa[1]) - (pb[1] - pa[1]) * (qb[0] - qa[0]))
                        if par < 1e-6 * math.hypot(pb[0] - pa[0], pb[1] - pa[1]) * math.hypot(qb[0] - qa[0],
                                                                                           qb[1] - qa[1]):
                            continue                       # collinear chain (inclined): round-off, not a cross
                        if _cross(pa, pb, qa, qb):
                            once(f"dimension lines '{A['name']}' and '{B['name']}' cross")
            if B["box"]:
                for sa, sb in A["ext"] + A["dl"]:
                    if _seg_hits_box(sa, sb, B["box"][0]):
                        once(f"dimension '{A['name']}' runs through the text '{B['name']}'")
    for B in dims:
        if B["box"]:
            for a, b, lay in geo:
                if _seg_hits_box(a, b, B["box"][0]):
                    once(f"{lay} line runs through the dimension text '{B['name']}'")


def _layout_notes():
    by = {}
    routed = []
    for n in _NOTES:
        if n["fixed"]:
            n["lines"] = wrap(n["s"], TXT_H, n["width"] - (2 * BUB_R + TGAP if n["mark"] else 0))
            if LEADER_ORTH:
                routed.append((n, n["knee"]))
            else:
                _draw_note(n, n["knee"])
            continue
        by.setdefault(n["side"], []).append(n)
    for side, ns in by.items():
        S = ns[0]["S"]
        for n in ns:
            n["lines"] = wrap(n["s"], TXT_H, n["width"] - (2 * BUB_R + TGAP if n["mark"] else 0))
        if side in ("L", "R"):
            kx = _CFG.get("x" + side, (min if side == "L" else max)(n["knee"][0] for n in ns))
            lens = [(len(n["lines"]) * PITCH + NGAP) * S for n in ns]
            bands = [(-b1, -b0) for b0, b1 in _CFG.get("avoid" + side, [])]      # u = -y

            def run_bands(k):
                """forbidden starts u so the horizontal run never lies on a horizontal drawing line"""
                tx, ty = ns[k]["tip"]
                a, b = min(tx, kx), max(tx, kx)
                d = HLINE_CLEAR * S
                out = []
                for x0, x1, yl in _HSEGS:
                    if x1 > a + 0.5 * S and x0 < b - 0.5 * S:
                        out.append((-(yl + d) - 0.5 * PITCH * S, -(yl - d) - 0.5 * PITCH * S))
                dd = DIM_CLEAR * S
                for x0, y0, x1, y1 in _DIMSEGS:               # the run must not cross a dimension / extension line
                    if max(x0, x1) > a and min(x0, x1) < b:
                        ylo, yhi = min(y0, y1), max(y0, y1)
                        out.append((-(yhi + dd) - 0.5 * PITCH * S, -(ylo - dd) - 0.5 * PITCH * S))
                return sorted(out)

            RB = {k: run_bands(k) for k in range(len(ns))}
            RS = {k: _rise(ns[k]) * S for k in range(len(ns))}

            def place_up(order):
                """upward packing (note_cfg(up<side>=True)): lowest tip first, each note at or above its desired
                knee and above the previous one, stepping UP past forbidden run heights - never below ymin"""
                half = 0.5 * PITCH * S
                cur = _CFG.get("ymin" + side, -1e18)
                res = {}
                for k in order:
                    ln = lens[k]
                    top = max(ns[k]["tip"][1] + RS[k] + half, cur + ln)         # top of the note text box
                    moved = True
                    while moved:
                        moved = False
                        for u0, u1 in RB[k]:                                    # forbidden knee heights
                            y_lo, y_hi = -u1 - half, -u0 - half
                            if y_lo < top - half < y_hi:
                                top = y_hi + half
                                moved = True
                    res[k] = (kx, top - half)
                    cur = top
                return res

            def place(order):
                if _CFG.get("up" + side):
                    return place_up(order)
                des = [-(ns[k]["tip"][1] + RS[k] + 0.5 * PITCH * S) for k in order]
                st = _pack([lens[k] for k in order], des, bands, [RB[k] for k in order])
                res = {k: (kx, -u - 0.5 * PITCH * S) for k, u in zip(order, st)}
                lo = min(y - (len(ns[k]["lines"]) - 0.5) * PITCH * S for k, (x, y) in res.items())
                hi = max(y + 0.5 * PITCH * S for x, y in res.values())
                dy = 0.0
                if "ymin" + side in _CFG and lo < _CFG["ymin" + side]:
                    dy = _CFG["ymin" + side] - lo
                if "ymax" + side in _CFG and hi + dy > _CFG["ymax" + side]:
                    dy = _CFG["ymax" + side] - hi
                return {k: (x, y + dy) for k, (x, y) in res.items()}
            order = sorted(range(len(ns)), key=lambda k: (1 if _CFG.get("up" + side) else -1) * ns[k]["tip"][1])
        else:
            ky = _CFG.get("y" + side, (max if side == "T" else min)(n["knee"][1] for n in ns))
            lens = [(SHELF + TGAP + (2 * BUB_R + TGAP if n["mark"] else 0) + 3.0) * S
                    + max(text_w(l, TXT_H) for l in n["lines"]) * S for n in ns]

            def place_tiers(order):
                """orthogonal mode: every note keeps its knee right above / below its target (one vertical
                leader). From the right, a note goes to the first tier (nearest the view first) where its text
                fits; a leader then passes only LEFT of the texts of the tiers it crosses, never through them"""
                sg_ = 1 if side == "T" else -1
                pitch = (max(len(n["lines"]) for n in ns) * PITCH + NGAP + 1.0) * S
                xmax = _CFG.get("xmax" + side)
                tiers, res = [], {}
                for k in sorted(range(len(ns)), key=lambda k: -ns[k]["tip"][0]):
                    x0 = ns[k]["tip"][0]
                    if xmax is not None:
                        x0 = min(x0, xmax - lens[k])
                    t = 0
                    while t < len(tiers) and any(x0 < b and x0 + lens[k] > a for a, b in tiers[t]):
                        t += 1
                    if t == len(tiers):
                        tiers.append([])
                    tiers[t].append((x0, x0 + lens[k]))
                    res[k] = (x0, ky + sg_ * t * pitch)
                return res

            def place(order):
                if LEADER_ORTH:
                    return place_tiers(order)
                des = [ns[k]["tip"][0] + abs(ky - ns[k]["tip"][1]) * 0.577 for k in order]      # 60 deg leg
                st = _pack([lens[k] for k in order], des)
                xmax = _CFG.get("xmax" + side)
                if xmax is not None and st:                 # keep the row inside the view width
                    over = st[-1] + lens[order[-1]] - xmax
                    if over > 0:
                        st = [u - over for u in st]
                res = {k: (u, ky) for k, u in zip(order, st)}
                prev_end = -1e18
                for k in order:                       # a leg must not end under the left neighbour's text
                    ns[k]["xmin"] = prev_end
                    prev_end = res[k][0] + lens[k]
                return res
            order = sorted(range(len(ns)), key=lambda k: ns[k]["tip"][0])
        pos = place(order)
        for _ in range(3 * len(ns)):
            swapped = False
            for a in range(len(order) - 1):
                i, j = order[a], order[a + 1]
                pi, pj = (_preview(ns[i], pos[i]), _preview(ns[j], pos[j])) if LEADER_ORTH else                     (_path_of(ns[i], pos[i]), _path_of(ns[j], pos[j]))
                if any(_cross(pi[a1], pi[a1 + 1], pj[b1], pj[b1 + 1])
                       for a1 in range(len(pi) - 1) for b1 in range(len(pj) - 1)):
                    order[a], order[a + 1] = j, i
                    pos = place(order)
                    swapped = True
            if not swapped:
                break
        if LEADER_ORTH:
            routed += [(n, pos[k]) for k, n in enumerate(ns)]
        else:
            for k, n in enumerate(ns):
                _draw_note(n, pos[k])
    if LEADER_ORTH:
        _route(routed)
        for n, knee in routed:
            _draw_note(n, knee)


def _preview(n, knee):
    """the shape the orthogonal router will prefer (no side effects): straight when aligned, else the L"""
    S, t = n["S"], n["tip"]
    tol = 0.05 * S
    if abs(t[1] - knee[1]) < tol or abs(t[0] - knee[0]) < tol:
        return [t, knee]
    sgn = -1 if n["side"] == "L" else 1
    if n["side"] in ("T", "B") or (knee[0] - t[0]) * sgn > 1.0 * S:
        return [t, (t[0], knee[1]), knee]
    return _path_of(n, knee)


def _note_box(n, knee):
    """text box of a note placed at knee (as _draw_note will draw it)"""
    S, side = n["S"], n["side"]
    sgn = -1 if side == "L" else 1
    kx, ky = knee
    tx = kx + sgn * (SHELF + TGAP) * S + (sgn * (2 * BUB_R + TGAP) * S if n["mark"] else 0.0)
    wmax = (max(text_w(l, TXT_H) for l in n["lines"]) * 1.04 + 0.5) * S
    h = TXT_H * S
    hbox = (len(n["lines"]) - 1) * PITCH * S + h
    y0, y1 = (ky - h / 2, ky - h / 2 + hbox) if side == "T" else (ky + h / 2 - hbox, ky + h / 2)
    x0, x1 = (tx - wmax, tx) if side == "L" else (tx, tx + wmax)
    return (x0, y0, x1, y1)


def _seg_box(a, b, box, pad=0.0):
    """segment a-b passes through the inside of box (Liang-Barsky clip)"""
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for pq, qq in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(pq) < 1e-12:
            if qq < 0:
                return False
            continue
        r = qq / pq
        if pq < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return False
    return t1 - t0 > 1e-6


def _along(a, b, S):
    """a leader segment that would run along a drawing line (it would read as part of the drawing)"""
    tol = 0.6 * S
    if abs(a[0] - b[0]) < 1e-6:                                  # vertical
        lo, hi = sorted((a[1], b[1]))
        return any(abs(x - a[0]) < tol and min(hi, y1) - max(lo, y0) > 0.5 * S for x, y0, y1 in _VSEGS)
    if abs(a[1] - b[1]) < 1e-6:                                  # horizontal
        lo, hi = sorted((a[0], b[0]))
        return any(abs(y - a[1]) < tol and min(hi, x1) - max(lo, x0) > 0.5 * S for x0, x1, y in _HSEGS)
    return False


def _shapes(n, knee):
    """candidate leader paths, best first: one straight segment (0 / 180 / 90 / 270 deg), the orthogonal
    L-shape (vertical leg + horizontal run), the standard inclined leg, the direct line"""
    S, side = n["S"], n["side"]
    _snap_tip(n, knee)
    t = n["tip"]
    kx, ky = knee
    tol = 0.05 * S
    out = []
    if abs(t[1] - ky) < tol or abs(t[0] - kx) < tol:
        out.append([t, knee])
    if side in ("L", "R"):
        sgn = -1 if side == "L" else 1
        if (kx - t[0]) * sgn > 1.0 * S and abs(t[1] - ky) >= ORTH_LEG_MIN * S:   # a real second segment
            out.append([t, (t[0], ky), knee])
    elif abs(t[0] - kx) >= ORTH_LEG_MIN * S and abs(t[1] - ky) >= tol:
        out.append([t, (t[0], ky), knee])                        # vertical to the row, short run to the shelf
    n.pop("path", None)
    n.pop("straight", None)
    legacy = _path_of(n, knee)
    if legacy not in out:
        out.append(legacy)
    if [t, knee] not in out:
        out.append([t, knee])
    return [pth for pth in out if not any(_along(a, b, S) for a, b in zip(pth[:-1], pth[1:]))] or out


def _route(items):
    """give every note the first path shape that crosses no leader already routed, no dimension and no other
    note's text; otherwise the one with the fewest conflicts (reported)"""
    boxes = [_note_box(n, k) for n, k in items]
    order = sorted(range(len(items)), key=lambda i: abs(items[i][0]["tip"][1] - items[i][1][1])
                   + abs(items[i][0]["tip"][0] - items[i][1][0]))           # shortest leaders first
    done = []
    for i in order:
        n, knee = items[i]
        S = n["S"]
        sgn = -1 if n["side"] == "L" else 1
        best, bc = None, None
        for pth in _shapes(n, knee):
            full = pth + [(knee[0] + sgn * SHELF * S, knee[1])]
            segs = list(zip(full[:-1], full[1:]))
            c_lead = sum(1 for a, b in segs for q in done if _cross(a, b, q[0], q[1]))
            c_dim = sum(1 for a, b in segs for d in _DIMSEGS if _cross(a, b, (d[0], d[1]), (d[2], d[3])))
            c_box = sum(1 for a, b in segs for j, bx in enumerate(boxes) if j != i and _seg_box(a, b, bx, 0.3 * S))
            c_box += sum(1 for a, b in segs[:-1] if _seg_box(a, b, boxes[i], 0.3 * S))     # own text: not crossed
            c = (c_lead + c_dim + c_box, len(pth))
            if bc is None or c < bc:
                best, bc = pth, c
            if c[0] == 0:
                break
        n["path"] = best
        full = best + [(knee[0] + sgn * SHELF * S, knee[1])]
        done += list(zip(full[:-1], full[1:]))
        if bc[0]:
            warn(f"leader crosses another leader or a note: '{n['s'][:40]}'")


# --------------------------------------------------------------------------- reinforcement drawing
def rdot(db, S):
    """bar-in-section dot radius: true size, but never below 1.1 mm plotted diameter; with DOT_PAPER (user rule,
    2026-11-28) one size for every bar, DOT_PAPER mm plotted - the bar size is in the text"""
    if DOT_PAPER is not None:
        return DOT_PAPER * S
    return max(db / 2, 0.55 * S)


def bend_r(db):
    """drawn centreline bend radius of a bar: BAR_FILLET when set (user rule, 2026-11-28), else 3.5 db"""
    return BAR_FILLET if BAR_FILLET is not None else 3.5 * db


def dot_off(r, d_line):
    """offset of a dot centre from the bar or stirrup line it sits on: with BAR_FILLET the line of the hook fillet
    centres, BAR_FILLET (user rule, 2026-11-28: "dot rebar need to align same alignment as horizontal rebar hook fillet
    or 20 mm"); else touching (dot radius r + half the line's bar d_line) - also the stirrup corner radius"""
    return BAR_FILLET if BAR_FILLET is not None else r + d_line / 2


def bar(sp, pts, db, layer="S-REBR"):
    """Bar on its centreline; every bend filleted at the centreline radius 3.5 db
    (inside bend dia 6 db, ACI 318-19 Table 25.3.1 / EIT 1008-38; EIT 011006-19 Table 3.2 item 1); with BAR_FILLET
    (user rule, 2026-11-28) every bend and hook at that radius (20 mm), a drawing convention - the bend diameter is
    in the general notes"""
    R = bend_r(db)
    out = [(pts[0][0], pts[0][1], 0.0)]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        ux, uy = p1[0] - p0[0], p1[1] - p0[1]
        lu = math.hypot(ux, uy)
        vx, vy = p2[0] - p1[0], p2[1] - p1[1]
        lv = math.hypot(vx, vy)
        ux, uy, vx, vy = ux / lu, uy / lu, vx / lv, vy / lv
        th = math.acos(max(-1.0, min(1.0, ux * vx + uy * vy)))
        if th < 1e-6:
            out.append((p1[0], p1[1], 0.0))
            continue
        t = min(R * math.tan(th / 2), 0.5 * lu, 0.5 * lv)
        sgn = 1 if ux * vy - uy * vx > 0 else -1
        out.append((p1[0] - ux * t, p1[1] - uy * t, sgn * math.tan(th / 4)))
        out.append((p1[0] + vx * t, p1[1] + vy * t, 0.0))
    out.append((pts[-1][0], pts[-1][1], 0.0))
    e = sp.add_lwpolyline(out, format="xyb", dxfattribs=A(layer))
    e.dxf.flags = e.dxf.flags | 128
    return e


def strip(sp, p1, p2, db, layer="S-REBR"):
    """straight bar along its length at true width (1:5 and larger), solid"""
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1)
    nx, ny = -(y2 - y1) / L * db / 2, (x2 - x1) / L * db / 2
    pts = [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)]
    hatch(sp, pts, "SOLID", 1, layer=layer)
    pline(sp, pts, layer, close=True)


def zigzag(sp, p1, p2, S, layer="S-CJOINT", amp=0.8, pitch=2.0):
    """construction joint symbol: zig-zag (roughened / keyed surface) between p1 and p2,
    amplitude and tooth pitch in paper mm"""
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    nx, ny = -uy, ux
    n = max(2, int(round(L / (pitch * S))))
    step = L / n
    pts = [p1]
    for i in range(n):
        t = (i + 0.5) * step
        a = amp * S * (1 if i % 2 == 0 else -1)
        pts.append((x1 + ux * t + nx * a, y1 + uy * t + ny * a))
    pts.append(p2)
    pline(sp, pts, layer)


def dowel_end(sp, c, r, layer="S-DWL"):
    """plain round bar seen end-on: open circle with cross (distinct from filled deformed-bar dots)"""
    sp.add_circle(c, r, dxfattribs=A(layer))
    line(sp, (c[0] - r, c[1]), (c[0] + r, c[1]), layer)
    line(sp, (c[0], c[1] - r), (c[0], c[1] + r), layer)


def dist_line(sp, p1, p2, cross_pt, S, layer="S-ANNO"):
    """EIT Table 3.2 item 4: thin distribution line with 45 deg end ticks and a circle where it
    crosses the one representative (very thick) bar of the set."""
    line(sp, p1, p2, layer)
    (x1, y1), (x2, y2) = p1, p2
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    a = 1.0 * S
    for (px, py) in (p1, p2):
        line(sp, (px - (ux - uy) * a * 0.7, py - (uy + ux) * a * 0.7),
             (px + (ux - uy) * a * 0.7, py + (uy + ux) * a * 0.7), layer)
    sp.add_circle(cross_pt, 1.0 * S, dxfattribs=A(layer))


def level(sp, x, y, value, desc, S, ext=(-6, 30)):
    """EIT Fig 3.12 datum triangle (open, apex on line) with value above the line."""
    line(sp, (x + ext[0] * S, y), (x + ext[1] * S, y), "S-ANNO")
    tri = [(x, y), (x - 1.2 * S, y + 2.0 * S), (x + 1.2 * S, y + 2.0 * S)]
    pline(sp, tri, "S-ANNO", close=True)
    lab = f"{value}  {desc}" if desc else value
    text(sp, lab, (x + 2.0 * S, y + 0.6 * S), 2.0 * S, "S-TEXT")


def dim(sp, p1, p2, base, S, angle=0, override=None, text="<>", tside=None):
    """linear dimension. tside = "L" / "R": text outside the extension lines, on the start (-) / end (+) side
    along the measuring direction (vertical dims: "L" = below, "R" = above), in line with the dimension line
    beyond the arrow tail - for small dimensions whose text would otherwise sit on the drawing."""
    loc = None
    if tside:
        a = math.radians(angle)
        ux, uy = math.cos(a), math.sin(a)
        s1, s2 = sorted((p1[0] * ux + p1[1] * uy, p2[0] * ux + p2[1] * uy))
        w = text_w(text if text != "<>" else str(round(abs(s2 - s1))), 2.0) * S
        off = 3.0 * S + w / 2                       # arrow tail 2 mm + 1 mm gap + half the text
        sb = base[0] * ux + base[1] * uy
        bx, by = base[0] - sb * ux, base[1] - sb * uy   # foot of the dimension line
        st = s1 - off if tside == "L" else s2 + off
        loc = (bx + st * ux, by + st * uy)
    d = sp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, dimstyle=DS[S], text=text, location=loc,
                          override=override or {}, dxfattribs=A("S-DIMS"))
    d.render()
    return d


def zbreak(sp, p1, p2, S, layer="S-BREAK"):
    """EIT break line: straight with a single Z in the middle (Table 2.3)."""
    x1, y1 = p1
    x2, y2 = p2
    L = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    nx, ny = -uy, ux
    m = L / 2
    a = 1.5 * S
    pts = [p1,
           (x1 + ux * (m - a), y1 + uy * (m - a)),
           (x1 + ux * (m - a / 2) + nx * a * 1.5, y1 + uy * (m - a / 2) + ny * a * 1.5),
           (x1 + ux * (m + a / 2) - nx * a * 1.5, y1 + uy * (m + a / 2) - ny * a * 1.5),
           (x1 + ux * (m + a), y1 + uy * (m + a)),
           p2]
    pline(sp, pts, layer)


def earth_band(sp, pts_line, depth, S, below=True):
    """Thin earth-hatch band under (or above) a ground polyline."""
    sgn = -1 if below else 1
    poly = list(pts_line) + [(x, y + sgn * depth) for x, y in reversed(pts_line)]
    hatch(sp, poly, "EARTH", pscale("EARTH", S, 1.6), angle=45)


def capture(fn, *args):
    """Run a view builder, return model extents of everything it created (plus margin)."""
    global _NOTES
    before = {e.dxf.handle for e in msp}
    _NOTES = []
    _CFG.clear()
    _BOXES.clear()
    _TBOXES.clear()
    fn(*args)
    check_dims(fn.__name__ + (f"{args[2:]}" if len(args) > 2 else ""),
               [e for e in msp if e.dxf.handle not in before])
    _HSEGS.clear()
    _VSEGS.clear()
    _SOLIDS.clear()
    _BARS.clear()
    _DIMSEGS.clear()
    for e in msp:
        if e.dxf.handle in before:
            continue
        if e.dxftype() == "DIMENSION":
            for ve in e.virtual_entities():
                if ve.dxftype() == "LINE":
                    _DIMSEGS.append((ve.dxf.start.x, ve.dxf.start.y, ve.dxf.end.x, ve.dxf.end.y))
            continue
        if e.dxftype() == "HATCH" and e.dxf.solid_fill:
            for pth in e.paths:
                if hasattr(pth, "vertices"):
                    _SOLIDS.append(("p", [(v[0], v[1]) for v in pth.vertices]))
                else:
                    for ed in pth.edges:
                        if ed.EDGE_TYPE == "ArcEdge":
                            _SOLIDS.append(("c", ed.center.x, ed.center.y, ed.radius))
            continue
        if e.dxf.layer in ("S-REBR", "S-REBR-SEC", "S-DWL") and e.dxftype() in ("LINE", "LWPOLYLINE"):
            hw = LAYER_LW[e.dxf.layer] / 200.0
            pts = [(v.x, v.y) for v in make_path(e).flattening(1.0)]
            for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
                _BARS.append((x0, y0, x1, y1, hw))
        if e.dxf.layer in ("S-HATCH", "S-HATCH-SAND", "S-VPORT", "S-WELD", "Defpoints"):   # hatch boundaries too
            continue
        if e.dxftype() == "LINE":
            (x0, y0), (x1, y1) = (e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)
            if abs(y1 - y0) < 1e-6 and abs(x1 - x0) > 1e-6:
                _HSEGS.append((min(x0, x1), max(x0, x1), y0))
            elif abs(x1 - x0) < 1e-6 and abs(y1 - y0) > 1e-6:
                _VSEGS.append((x0, min(y0, y1), max(y0, y1)))
        elif e.dxftype() == "LWPOLYLINE":
            pts = list(e.get_points("xyb"))
            if e.closed:
                pts.append(pts[0])
            for (x0, y0, b), (x1, y1, _) in zip(pts[:-1], pts[1:]):
                if b == 0 and abs(y1 - y0) < 1e-6 and abs(x1 - x0) > 1e-6:
                    _HSEGS.append((min(x0, x1), max(x0, x1), y0))
                elif b == 0 and abs(x1 - x0) < 1e-6 and abs(y1 - y0) > 1e-6:
                    _VSEGS.append((x0, min(y0, y1), max(y0, y1)))
    _layout_notes()
    _check_note_overlap()
    _NOTES = None
    _DIMSEGS.clear()
    new = [e for e in msp if e.dxf.handle not in before]
    ext = bbox.extents(new)
    x0, y0, x1, y1 = ext.extmin.x, ext.extmin.y, ext.extmax.x, ext.extmax.y
    for a, b, c, d in _BOXES:
        x0, y0, x1, y1 = min(x0, a), min(y0, b), max(x1, c), max(y1, d)
    ext = (x0, y0, x1, y1)
    name = _uniq("DET-TMP")                         # renamed DET-<sheet>-<id> by view_title
    blk = doc.blocks.new(name, base_point=(x0, y0, 0))
    for e in new:
        msp.move_to_layout(e, blk)
    _BLK[ext] = name
    return ext


# ======================================================================= paper space
W, H = 420.0, 297.0
FX0, FY0, FX1, FY1 = 20.0, 10.0, 410.0, 287.0      # frame (EIT A2-A4: 10, left 20)
TBW = 70.0                                           # title strip width (EIT 100 mm x 0.7 for A3)
TBX = FX1 - TBW                                      # 340
PAD = 2.0
PAPER = "A3"                                         # use_paper() switches the set to another sheet size
ZONES = (8, 6)                                       # zone grid: numbers along x, letters along y
CTB_NAME = "NRW-EIT-R2.ctb"                          # plot style named in every layout's page setup
COLOUR_MAP = {}                                      # engine colour -> plot-style colour, applied by finish()
_A3_STRIP = (340.0, 410.0, 10.0, 287.0, 70.0)        # the A3 title strip every paper size is drawn from
# paper: (W, H, frame x0, y0, x1, y1, title strip width, zones, page setup name). EIT §3.2: A0/A1 margins 15, left 30;
# §3.4: vertical title block <= 100 mm wide on A1/A2
PAPERS = {
    "A3": (420.0, 297.0, 20.0, 10.0, 410.0, 287.0, 70.0, (8, 6), "ISO_full_bleed_A3_(420.00_x_297.00_MM)"),
    "A1": (841.0, 594.0, 30.0, 15.0, 826.0, 579.0, 100.0, (12, 8), "ISO_full_bleed_A1_(841.00_x_594.00_MM)"),
}
PAGE_NAME = PAPERS["A3"][8]
# Office A1 project sheets (EIT §19.2, user 2026-10-04): plot style STRUCT-A1-A2.ctb, whose pens differ from the
# engine's (pens.py). Each engine colour is moved to the office colour of the nearest pen, keeping the greys.
STRUCT_A1_A2 = {
    1: 3,       # 0.50 main bars -> 0.45
    4: 2,       # 0.35 steel / concrete cut, title text -> 0.35
    5: 1,       # 0.25 seen beyond -> 0.25
    6: 1,       # 0.25 bolts, symbols, cutting planes, callouts -> 0.25
    3: 7,       # 0.18 leaders, centre lines -> 0.20
    2: 7,       # 0.18 dimensions -> 0.20
    7: 7,       # 0.18 text -> 0.20
    252: 8,     # 0.25 grey hidden -> grey 0.18
    8: 8,       # grey 0.18
    9: 9,       # light grey 0.13 (the plot style keeps the object colour)
    # 10 (frame 0.70) and 30 (0.35) stay: colours 10 - 254 plot with the object (layer) lineweight
}
STRUCT_PEN = {1: 25, 2: 35, 3: 45, 4: 20, 5: 40, 6: 35, 7: 20, 8: 18, 9: 13}   # STRUCT-A1-A2.ctb, 1/100 mm


def use_paper(size, ctb=None, colour_map=None, ltscale_equiv=None):
    """Switch the set to another sheet size (opt-in; the default A3 sets never call it). Call it right after
    `from drafter import td_engine` and BEFORE `from drafter.td_engine import *` and `from drafter.steel import *`:
    the job's sheet code reads FX0, TBX ... through the star import, and steel.py builds its grid linetype from LTS.

    size          : "A1" or "A3" (PAPERS)
    ctb           : plot style named in the page setups (A1 office sheets: "STRUCT-A1-A2.ctb")
    colour_map    : engine colour -> plot-style colour (STRUCT_A1_A2 for STRUCT-A1-A2.ctb); finish() applies it
    ltscale_equiv : the office LTSCALE for a 1:100 viewport (45 on A1, 30 on A2, user 2026-10-04). The sheets here
                    are composed at 1:SC, so the model LTSCALE becomes ltscale_equiv x SC / 100 and a dash plots at
                    pattern x ltscale_equiv / 100, as on the office plans."""
    global W, H, FX0, FY0, FX1, FY1, TBW, TBX, ZONES, PAPER, PAGE_NAME, SHEET_DX, AREA_W, CTB_NAME, COLOUR_MAP, LTS, TB_NAME
    W, H, FX0, FY0, FX1, FY1, TBW, ZONES, PAGE_NAME = PAPERS[size]
    TBX = FX1 - TBW
    AREA_W = TBX - FX0
    SHEET_DX = W + 40.0
    PAPER = size
    TB_NAME = f"TB-{size}-NRW"
    if ctb:
        CTB_NAME = ctb
    if colour_map is not None:
        COLOUR_MAP = dict(colour_map)
    if ltscale_equiv:
        LTS = ltscale_equiv * SC / 100.0
        doc.header["$LTSCALE"] = LTS


def _apply_colour_map():
    """move every layer, and the dimension-style colours, to the plot style's colours (COLOUR_MAP); the layer
    lineweight follows the new colour's pen so the screen matches the plot"""
    if not COLOUR_MAP:
        return
    for lay in doc.layers:
        c = lay.color
        if c in COLOUR_MAP:
            lay.color = COLOUR_MAP[c]
            if COLOUR_MAP[c] in STRUCT_PEN and CTB_NAME.upper().startswith("STRUCT"):
                lay.dxf.lineweight = STRUCT_PEN[COLOUR_MAP[c]]
    for ds in doc.dimstyles:
        for k in ("dimclrd", "dimclre", "dimclrt"):
            c = ds.dxf.get(k, 0)
            if c in COLOUR_MAP:
                ds.dxf.set(k, COLOUR_MAP[c])


def frame_and_zones(ps):
    pline(ps, [(FX0, FY0), (FX1, FY0), (FX1, FY1), (FX0, FY1)], "S-FRAME", close=True)
    nx, ny = ZONES
    dx, dy = (FX1 - FX0) / nx, (FY1 - FY0) / ny
    for i in range(nx + 1):
        x = FX0 + i * dx
        line(ps, (x, FY1), (x, FY1 + 4), "S-ZONE")
        line(ps, (x, FY0), (x, FY0 - 4), "S-ZONE")
        if i < nx:
            text(ps, str(i + 1), (x + dx / 2, FY1 + 4), 2.0, "S-ZONE", TA.MIDDLE_CENTER)
            text(ps, str(i + 1), (x + dx / 2, FY0 - 4), 2.0, "S-ZONE", TA.MIDDLE_CENTER)
    for j in range(ny + 1):
        y = FY1 - j * dy
        line(ps, (FX0 - 4, y), (FX0, y), "S-ZONE")
        line(ps, (FX1, y), (FX1 + 4, y), "S-ZONE")
        if j < ny:
            lab = "ABCDEFGHJK"[j]
            text(ps, lab, (FX0 - 4, y - dy / 2), 2.0, "S-ZONE", TA.MIDDLE_CENTER)
            text(ps, lab, (FX1 + 4, y - dy / 2), 2.0, "S-ZONE", TA.MIDDLE_CENTER)
    # trim / centring marks
    for x in (W / 2,):
        line(ps, (x, 0), (x, 3), "S-ZONE")
        line(ps, (x, H), (x, H - 3), "S-ZONE")


# ======================================================================= model-space sheets
SHEET_DX = 460.0                  # sheet i sits at x = i * SHEET_DX in model space (A3 420 + 40 gap)
TB_NAME = "TB-A3-NRW"             # office A3 title block; a project title block = same tags + S-TB-AREA
_SH = {"i": None, "before": set()}
_GDEPTH = [0]
_BLK = {}                          # capture extents -> detail block name
_LASTDET = [None, None, 1]         # insert, view key, scale of the last detail placed
INDEX = []                         # (block, kind, sheet, title, scale, insert scale) -> library index


def _uniq(name):
    if name not in doc.blocks:
        return name
    k = 2
    while f"{name}-{k}" in doc.blocks:
        k += 1
    return f"{name}-{k}"


def _sheet_no():
    return SHEETS[_SH["i"]][0]


def _to_block(name, ents, layer="S-TEXT"):
    """move model-space entities into a new block (base = lower-left of their extents) and insert it
    in their place: nothing moves on the sheet."""
    ext = bbox.extents(ents)
    base = (round(ext.extmin.x, 2), round(ext.extmin.y, 2))
    name = _uniq(name)
    blk = doc.blocks.new(name, base_point=(*base, 0))
    for e in ents:
        msp.move_to_layout(e, blk)
    msp.add_blockref(name, base, dxfattribs=A(layer))
    return name


def group(prefix, fn, *args, g_kind="paper", g_title="", g_scale="-", **kw):
    """run a paper-size drawing function on the open sheet and store what it drew as one block
    <prefix>-<sheet>-<n>. Nested calls go into the outer block. g_* keywords are the index entry;
    all other keywords go to fn."""
    if _GDEPTH[0] or _SH["i"] is None:
        return fn(*args, **kw)
    before = {e.dxf.handle for e in msp}
    _GDEPTH[0] += 1
    try:
        r = fn(*args, **kw)
    finally:
        _GDEPTH[0] -= 1
    new = [e for e in msp if e.dxf.handle not in before]
    if new:
        if prefix.count("-") >= 2:                 # full name given (VT-1112-2, DET-1001-COVER)
            name = _uniq(prefix)
        else:                                      # numbered per sheet: TBL-1112-1, TBL-1112-2 ...
            n = 1
            while f"{prefix}-{_sheet_no()}-{n}" in doc.blocks:
                n += 1
            name = f"{prefix}-{_sheet_no()}-{n}"
        _to_block(name, new, "S-DET" if g_kind == "detail" else "S-TEXT")
        INDEX.append((name, g_kind, _sheet_no(), g_title, g_scale, "1"))
    return r


def _grouped(prefix, fn):
    def w(*a, **k):
        return group(prefix, fn, *a, **k)
    w.__name__, w.__doc__ = fn.__name__, fn.__doc__
    return w


TB_FIELDS = {}                       # tag -> (room mm, text height, style): the title block's fields (tb_define)
TB_CLEAR = 0.5                       # mm kept clear between a title-block value and its cell line
_TB_WARNED = set()


def att(sp, tag, val, p, h, align=TA.MIDDLE_LEFT, style="AN", prompt=None, room=None):
    """attribute definition in the title block (placed exactly like the TEXT it replaces). room: the width its value
    may take (mm, at the A3 size of the strip), from the insertion point to the cell edge less a clearance, or the
    cell for a centred field; every value is measured against it at build time (tb_values, a "!!" warning)"""
    a = sp.add_attdef(tag, insert=p, text=val, height=h, dxfattribs=A("S-TEXT", style=style))
    a.dxf.prompt = prompt or tag.replace("_", " ").title()
    a.set_placement(p, align=align)
    if room is not None:
        TB_FIELDS[tag] = (room, h, style)
    return a


def tb_check(series, values):
    """a "!!" warning for each title-block value wider than its field (TB_FIELDS): RPM R3 (22/10/2026), the revision
    description "FOR SUBMISSION: F1 MID LANDING ON PILES" ran into the date column on all 29 sheets and no check saw
    it. Measured with the Arial Narrow metrics of the notes (fonts.text_w); a field in another font (a Thai office
    name) or with characters outside Latin-1 is not measured. One warning per field and value, naming the first sheet"""
    from .fonts import _FONTS
    for tag, val in values.items():
        if tag not in TB_FIELDS or not val:
            continue
        room, h, style = TB_FIELDS[tag]
        if style not in _FONTS or any(ord(c) > 255 for c in val):
            continue
        w = text_w(val, h, style)
        if w > room + 1e-6 and (tag, val) not in _TB_WARNED:
            _TB_WARNED.add((tag, val))
            warn(f"{dwg_no(series)}: title-block field {tag} '{val}' is {w:.1f} mm wide, its cell holds {room:.1f} mm "
                 "- shorten the text (every sheet with this value)")


def tb_define():
    """TB-A3-NRW: sheet frame, zones and title strip; all project / sheet data are attributes.
    Base point = lower-left paper corner (0, 0); paper edge on S-SHEET and the drawing area on S-TB-AREA
    (both no-plot). A project title block replaces this one by keeping the attribute tags and an S-TB-AREA
    rectangle."""
    tb = doc.blocks.new(TB_NAME, base_point=(0, 0, 0))
    pline(tb, [(0, 0), (W, 0), (W, H), (0, H)], "S-SHEET", close=True)
    pline(tb, [(FX0, FY0), (TBX, FY0), (TBX, FY1), (FX0, FY1)], "S-TB-AREA", close=True)
    frame_and_zones(tb)
    line(tb, (TBX, FY0), (TBX, FY1), "S-TTLB")
    before = {e.dxf.handle for e in tb}
    _tb_strip(tb, *_A3_STRIP)                      # the strip is drawn once, at A3 size ...
    if PAPER != "A3":                              # ... and scaled into another paper's strip (A1: 100 mm wide)
        from ezdxf.math import Matrix44
        x0, x1, fy0, fy1, tbw = _A3_STRIP
        k = TBW / tbw
        m = Matrix44.chain(Matrix44.translate(-x1, -fy0, 0), Matrix44.scale(k, k, k), Matrix44.translate(FX1, FY0, 0))
        for e in tb:
            if e.dxf.handle not in before:
                e.transform(m)
    INDEX.append((TB_NAME, "title block", "-", f"OFFICE {PAPER} TITLE BLOCK", "1:1", "1"))


def _tb_strip(ps, x0, x1, FY0, FY1, TBW):
    """the title strip (A3 geometry: x0 - x1 = 340 - 410, frame FY0 - FY1 = 10 - 287, width TBW = 70)"""
    xc = (x0 + x1) / 2
    tx = x0 + 1.5

    def hline(yy, lay="S-TTLB"):
        line(ps, (x0, yy), (x1, yy), lay)

    o = TB_OPTS
    sig = o.get("signatures")                      # signature table in place of the office band (opt-in)
    SIG_HDR, SIG_LH = 4.5, 3.6
    sig_n = max((max(len(ln), 2) for _, ln in sig), default=2) if sig else 2   # every party's box as the tallest
    h_off = len(sig) * (SIG_HDR + sig_n * SIG_LH + 1.5) if sig else 18.0
    extra = h_off - 18.0                           # taken from the revision table / key plan: the stamp stays put
    y_app = FY0 + 7
    y_des = y_app + 32
    y_tit = y_des + 20
    y_off = y_tit + h_off
    y_prj = y_off + 20
    y_own = y_prj + 14
    for yy in (y_app, y_des, y_tit, y_off, y_prj, y_own):
        hline(yy)
    if o.get("approved"):                          # names filled in (opt-in, TB_OPTS)
        text(ps, f"APPROVED BY : {o['approved']}", (tx, FY0 + 3.5), 2.0, align=TA.MIDDLE_LEFT)
        text(ps, f"DATE : {o.get('approved_date', '')}", (x0 + 35 + 1.5, FY0 + 3.5), 2.0, align=TA.MIDDLE_LEFT)
    else:
        text(ps, "APPROVED BY : ..........................   DATE : ............", (tx, FY0 + 3.5), 2.0,
             align=TA.MIDDLE_LEFT)
    xm = x0 + 35
    line(ps, (xm, y_app), (xm, y_des), "S-TTLB")
    ly = y_des - 3.5
    people = o.get("people") or {}
    rows = [("DESIGNED", "......................"), ("DRAWN", "..........................."),
            ("CHECKED", "......................."), ("ENGINEER", ".......................")]
    if o.get("licence_rows", True):
        rows += [("COE LICENSE NO.", ".............."), ("SIGNATURE", ".....................")]
    for lab, dots in rows:
        text(ps, f"{lab} : {people.get(lab, dots)}", (tx, ly), 2.0, align=TA.MIDDLE_LEFT)
        ly -= 4.8
    text(ps, "DRAWING NO.", (xm + 1.5, y_des - 3.5), 2.0, align=TA.MIDDLE_LEFT)
    att(ps, "DWG_NO", "STR-ST-0000-D-A", (xm + 1.5, y_des - 8.5), 2.8, style="ANB", prompt="Drawing number",
        room=x1 - xm - 1.5 - TB_CLEAR)
    att(ps, "SHEET", "SHEET 1 OF 1  |  A3", (xm + 1.5, y_des - 13.5), 2.0, prompt="Sheet x of y",
        room=x1 - xm - 1.5 - TB_CLEAR)
    line(ps, (xm, y_app + 13), (x1, y_app + 13), "S-TTLB-THIN")
    # SCALE | DATE divider 15 mm from the column line: "AS SHOWN" (Arial Narrow Bold 2.0) is 12.6 mm and needs
    # 1.5 + 12.6 + 0.5 = 14.6 mm; at 14 mm it touched the divider (tb_check, steel_roof_truss / steel_portal_frame,
    # 23/11/2026). The DATE value keeps 18 mm for "23/11/2026" (about 11 mm)
    xsd = xm + 15
    line(ps, (xsd, y_app), (xsd, y_app + 13), "S-TTLB-THIN")
    text(ps, "SCALE", (xm + 1.5, y_app + 10), 2.0, align=TA.MIDDLE_LEFT)
    att(ps, "SCALE", "AS SHOWN", (xm + 1.5, y_app + 4.5), 2.0, style="ANB", room=xsd - xm - 1.5 - TB_CLEAR)
    text(ps, "DATE", (xsd + 1.5, y_app + 10), 2.0, align=TA.MIDDLE_LEFT)
    att(ps, "DATE", PROJ["date"], (xsd + 1.5, y_app + 4.5), 2.0, room=x1 - xsd - 1.5 - TB_CLEAR)
    text(ps, "DRAWING TITLE", (tx, y_tit - 3), 2.0, align=TA.MIDDLE_LEFT)
    yy = y_tit - 9
    for k in range(3):
        att(ps, f"TITLE_{k + 1}", "", (xc, yy), 2.8, TA.MIDDLE_CENTER, "ANB", prompt=f"Drawing title line {k + 1}",
            room=x1 - x0 - 2 * TB_CLEAR)
        yy -= 4.3
    if sig:                                        # parties with a signature cell each (first: the engineer)
        sst, ssc = o.get("sig_style", "AN"), o.get("sig_scale", 1.0)
        xs = x0 + 0.72 * (x1 - x0)
        line(ps, (xs, y_tit), (xs, y_off), "S-TTLB-THIN")
        y = y_off
        for k, (lab, lines) in enumerate(sig):
            yh = y - SIG_HDR
            text(ps, lab, (tx, y - SIG_HDR / 2), 2.0, align=TA.MIDDLE_LEFT)
            if k == 0:
                text(ps, "SIGNATURE", ((xs + x1) / 2, y - SIG_HDR / 2), 2.0, align=TA.MIDDLE_CENTER)
            line(ps, (x0, yh), (x1 if k == 0 else xs, yh), "S-TTLB-THIN")
            ly = yh - 0.75 - SIG_LH / 2
            for t in lines:
                if t:
                    text(ps, t, (tx, ly), 2.0 * ssc, align=TA.MIDDLE_LEFT, style=sst)
                ly -= SIG_LH
            y = yh - (sig_n * SIG_LH + 1.5)          # same box for every party (RPM 17/10/2026: "make name box
                                                     # same size as engineer")
            if k < len(sig) - 1:
                line(ps, (x0, y), (x1, y), "S-TTLB-THIN")
    else:
        text(ps, "STRUCTURAL DESIGN OFFICE", (tx, y_off - 3), 2.0, align=TA.MIDDLE_LEFT)
        ost, ok_ = o.get("office_style", "AN"), o.get("office_scale", 1.0)    # a Thai name needs a Thai font
        att(ps, "OFFICE", PROJ["office"], (xc, y_off - 9), 2.8 * ok_, TA.MIDDLE_CENTER, ost, prompt="Design office",
            room=x1 - x0 - 2 * TB_CLEAR)
        att(ps, "OFFICE_ADDR", PROJ["office2"], (xc, y_off - 14.5), 2.0 * ok_, TA.MIDDLE_CENTER, ost,
            prompt="Office address / tel.", room=x1 - x0 - 2 * TB_CLEAR)
    text(ps, "PROJECT", (tx, y_prj - 3), 2.0, align=TA.MIDDLE_LEFT)
    att(ps, "PROJECT", PROJ["project"], (xc, y_prj - 9), 2.8, TA.MIDDLE_CENTER, "ANB", room=x1 - x0 - 2 * TB_CLEAR)
    att(ps, "LOCATION", PROJ["location"], (xc, y_prj - 15), 1.8, TA.MIDDLE_CENTER, prompt="Building / location",
        room=x1 - x0 - 2 * TB_CLEAR)
    text(ps, "OWNER", (tx, y_own - 3), 2.0, align=TA.MIDDLE_LEFT)
    att(ps, "OWNER", PROJ["owner"], (xc, y_own - 9), 2.8, TA.MIDDLE_CENTER, room=x1 - x0 - 2 * TB_CLEAR)

    freed = 0.0
    if o.get("authority", True):
        y_auth = y_own + 20
        y_cli = y_auth + 16
        hline(y_auth)
        hline(y_cli)
        text(ps, "LOCAL AUTHORITY (BUILDING CONTROL)", (tx, y_auth - 3), 2.0, align=TA.MIDDLE_LEFT, style="ANB")
        text(ps, "PERMIT NO. : ...................................", (tx, y_auth - 8), 2.0, align=TA.MIDDLE_LEFT)
        text(ps, "[ STAMP ]", (xc, y_auth - 15), 2.0, align=TA.MIDDLE_CENTER)
        text(ps, "OWNER / CLIENT APPROVAL", (tx, y_cli - 3), 2.0, align=TA.MIDDLE_LEFT, style="ANB")
        text(ps, "SIGNATURE : ...................................", (tx, y_cli - 8), 2.0, align=TA.MIDDLE_LEFT)
        text(ps, "NAME : ......................  DATE : ..........", (tx, y_cli - 13), 2.0, align=TA.MIDDLE_LEFT)
    else:                                          # no authority / client boxes: the key plan takes their 36 mm
        y_cli = y_own
        freed = 36.0

    # revision table - EIT 2.2.2.4: above title block, same width, rows >= 5 mm
    global TB_REV_ROWS
    rh = 5.0
    nrows = TB_REV_ROWS
    sy = y_cli + (nrows + 1) * rh + 6 + 32 + freed - extra + 3   # status stamp, where the key plan leaves it
    if not o.get("keyplan", True):                 # no key plan (opt-in): the revision table takes its place,
        nrows = int((sy - 3 - 6 - rh - y_cli) // rh)   # the status stamp stays where it was
        TB_REV_ROWS = nrows
    y_r0 = y_cli
    y_hdr = y_r0 + nrows * rh
    y_rt = y_hdr + rh
    for k in range(nrows + 2):
        line(ps, (x0, y_r0 + k * rh), (x1, y_r0 + k * rh), "S-TTLB-THIN" if 0 < k else "S-TTLB")
    cols = [x0, x0 + 7, x0 + 45, x0 + 60, x1]
    for cx in cols[1:-1]:
        line(ps, (cx, y_r0), (cx, y_rt), "S-TTLB-THIN")
    for cx, lab in zip(cols[:-1], ["REV", "DESCRIPTION", "DATE", "SIGN"]):
        text(ps, lab, (cx + 1, y_hdr + rh / 2), 2.0, align=TA.MIDDLE_LEFT)
    for k in range(nrows):                         # REV_1 = top row (first issue)
        yy = y_hdr - rh / 2 - k * rh
        att(ps, f"REV_{k + 1}", "", (cols[0] + 1, yy), 2.0, prompt=f"Revision {k + 1}: letter",
            room=cols[1] - cols[0] - 1 - TB_CLEAR)
        att(ps, f"REV_{k + 1}_DESC", "", (cols[1] + 1, yy), 2.0, prompt=f"Revision {k + 1}: description",
            room=cols[2] - cols[1] - 1 - TB_CLEAR)
        att(ps, f"REV_{k + 1}_DATE", "", (cols[2] + 0.6, yy), 1.9, prompt=f"Revision {k + 1}: date",
            room=cols[3] - cols[2] - 0.6 - TB_CLEAR)
    text(ps, "REVISIONS", (tx, y_rt + 3), 2.0, align=TA.MIDDLE_LEFT, style="ANB")
    hline(y_rt + 6)

    # key plan - EIT 2.2.2.5
    if o.get("keyplan", True):
        y_kp0 = y_rt + 6
        y_kp1 = y_kp0 + 32 + freed - extra
        hline(y_kp1)
        text(ps, "KEY PLAN (N.T.S.)", (tx, y_kp1 - 3), 2.0, align=TA.MIDDLE_LEFT, style="ANB")
        m_ = o.get("keyplan_margin", 10.0)
        bx0, by0, bx1, by1 = x0 + m_, y_kp0 + 5 - (3 if freed else 0), x1 - m_, y_kp1 - 7
        pline(ps, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], "S-TTLB-THIN", close=True)
        if o.get("keyplan_ground", True):          # the heavy ground line of a section key plan
            pline(ps, [(bx0, by0), (bx1, by0)], "S-FRAME")
        att(ps, "KEYPLAN_1", "NOT APPLICABLE", (xc, (by0 + by1) / 2 + 2.5), 2.0, TA.MIDDLE_CENTER,
            prompt="Key plan line 1", room=bx1 - bx0 - 2 * TB_CLEAR)
        att(ps, "KEYPLAN_2", "", (xc, (by0 + by1) / 2 - 2.5), 2.0, TA.MIDDLE_CENTER, prompt="Key plan line 2",
            room=bx1 - bx0 - 2 * TB_CLEAR)
        sy = y_kp1 + 3

    # status stamp + sheet notes (text area, EIT 2.2.2.2)
    pline(ps, [(x0 + 3, sy), (x1 - 3, sy), (x1 - 3, sy + 12), (x0 + 3, sy + 12)], "S-TITLE", close=True)
    att(ps, "STATUS_1", "FOR REVIEW", (xc, sy + 8.2), 2.8, TA.MIDDLE_CENTER, "ANB", prompt="Status line 1",
        room=x1 - x0 - 6 - 2 * TB_CLEAR)
    att(ps, "STATUS_2", "NOT FOR CONSTRUCTION", (xc, sy + 3.8), 2.8, TA.MIDDLE_CENTER, "ANB", prompt="Status line 2",
        room=x1 - x0 - 6 - 2 * TB_CLEAR)
    text(ps, "NOTES", (tx, FY1 - 3.5), 2.0, align=TA.MIDDLE_LEFT, style="ANB")
    notes = ("1. APPLIES TO ALL STRUCTURAL DRAWINGS.\\P"
             "2. DIMENSIONS IN mm; LEVELS IN m.\\P"
             "3. DO NOT SCALE FROM DRAWINGS.\\P"
             "4. DRAFTING TO EIT 011006-19.")
    if o.get("notes"):                             # the project's own sheet notes (opt-in)
        notes = "\\P".join(f"{k + 1}. {t}" for k, t in enumerate(o["notes"]))
    mtext(ps, notes, (tx, FY1 - 6.5), 2.0, TBW - 3)


KEYPLAN_2 = "(TYPICAL DETAILS)"      # set by the content module (general notes: "(GENERAL NOTES)")
REVS = [("A", "ISSUED FOR REVIEW", PROJ["date"])]
TB_REV_ROWS = 4                      # revision rows in the A3 title block (tb_define)
REVS_BY_SHEET = {}                   # series -> own revision rows (a sheet added at a later revision)
STATUS = ("FOR REVIEW", "NOT FOR CONSTRUCTION")   # title-block status stamp (2 lines); set by the project for an issue
# title-block options, all opt-in (set before tb_define): "people" {"DESIGNED": "PP", "DRAWN": ..., "CHECKED": ...,
# "ENGINEER": ...}, "approved" (name), "approved_date", "licence_rows" (False: no COE licence / signature rows),
# "authority" (False: no local authority and owner approval boxes; the key plan grows into them), "notes" (list of
# sheet notes), "office_style" / "office_scale" (a font for the office name, e.g. a Thai one), "keyplan_ground"
# (False: no heavy ground line in the key-plan box), "keyplan_margin" (mm each side of the key-plan box), "keyplan"
# (False: no key plan; the revision table grows into its place and TB_REV_ROWS is set to the rows it holds),
# "signatures" [(label, [text lines]), ...] (a table of parties, each with a signature cell, in place of the design
# office band; the band grows and the key plan or revision table gives up the height), "sig_style" / "sig_scale"
TB_OPTS = {}


def _centre_status(tb):
    """a one-line status stamp (STATUS[1] empty) is moved midway between the two status lines, so it sits centred
    in its box; a two-line stamp is left as defined"""
    if STATUS[1]:
        return
    at = {a.dxf.tag: a for a in tb.attribs}
    if "STATUS_1" in at and "STATUS_2" in at:
        y = [a.dxf.align_point.y if a.dxf.hasattr("align_point") else a.dxf.insert.y
             for a in (at["STATUS_1"], at["STATUS_2"])]
        at["STATUS_1"].translate(0, (y[1] - y[0]) / 2, 0)


def tb_values(series, title_lines, scale_txt, sheet_i):
    v = {"DWG_NO": dwg_no(series), "SHEET": f"SHEET {sheet_i} OF {len(SHEETS)}  |  {PAPER}", "SCALE": scale_txt,
         "DATE": PROJ["date"], "OFFICE": PROJ["office"], "OFFICE_ADDR": PROJ["office2"],
         "PROJECT": PROJ["project"], "LOCATION": PROJ["location"], "OWNER": PROJ["owner"],
         "KEYPLAN_1": "NOT APPLICABLE", "KEYPLAN_2": KEYPLAN_2,
         "STATUS_1": STATUS[0], "STATUS_2": STATUS[1]}
    for k, tl in enumerate(title_lines):
        v[f"TITLE_{k + 1}"] = tl
    revs = REVS_BY_SHEET.get(series, REVS)
    if len(revs) > TB_REV_ROWS:                    # the block has no attribute for the extra rows: never drop silently
        warn(f"{dwg_no(series)}: {len(revs)} revisions for {TB_REV_ROWS} title-block rows - list the latest "
             f"{TB_REV_ROWS} (REVS[-{TB_REV_ROWS}:]) or extend the block")
    for k, (r, d, dt) in enumerate(revs[:TB_REV_ROWS]):
        v[f"REV_{k + 1}"], v[f"REV_{k + 1}_DESC"], v[f"REV_{k + 1}_DATE"] = r, d, dt
    tb_check(series, v)
    return v


def _view_title(ps, x, y, name, scale_txt, bubble, triangles=False, note=None, note_w=None):
    if x is None:                     # align with the left edge of the view just placed
        x = _LASTVP[0] + PAD
    """EIT 2.10: underlined title, scale below, split bubble (ID / sheet) at right end."""
    w = text_w(name, 2.8, "ANB") + 3   # measured (fontTools)
    text(ps, name, (x, y + 0.9), 2.8, "S-TITLE", style="ANB")
    line(ps, (x, y), (x + w, y), "S-TITLE")
    text(ps, f"SCALE {scale_txt}", (x, y - 1.2), 2.0, align=TA.TOP_LEFT)
    top, bot = bubble
    r = 4.6
    if note:                          # below the bubble (bottom at y - r), never beside it
        nl = wrap_s(note, 2.0, note_w) if note_w else [note]
        for k, ln in enumerate(nl):
            text(ps, ln, (x, y - r - 1.6 - k * LPN), 2.0, align=TA.TOP_LEFT)
        if y - r - 1.6 - 2.0 - (len(nl) - 1) * LPN < FY0 + 1:
            warn(f"view-title note too low: '{note[:40]}'")
    cx, cy = x + w + r + 1.0, y
    ps.add_circle((cx, cy), r, dxfattribs=A("S-SYMB"))
    line(ps, (cx - r, cy), (cx + r, cy), "S-SYMB")
    text(ps, top, (cx, cy + 2.1), 2.8, "S-TEXT", TA.MIDDLE_CENTER, style="ANB")
    text(ps, bot, (cx, cy - 2.2), 2.0, "S-TEXT", TA.MIDDLE_CENTER)
    if triangles:                     # section bubble "hat" (EIT Fig 2.9)
        for s_ in (-1, 1):
            ps.add_solid([(cx + s_ * r, cy), (cx + s_ * (r + 2.6), cy), (cx + s_ * r * 0.5, cy + r * 0.87)],
                         dxfattribs=A("S-SYMB"))
    return w + 2 * r + 4


def view_title(ps, x, y, name, scale_txt, bubble, triangles=False, note=None, note_w=None):
    """view title as block VT-<sheet>-<id>; the detail just placed is renamed DET-<sheet>-<id>"""
    top, bot = bubble
    ins, key, sc = _LASTDET
    if ins is not None and ins.dxf.name.startswith("DET-TMP"):
        new = _uniq(f"DET-{bot}-{top}")
        doc.blocks.rename_block(ins.dxf.name, new)
        ins.dxf.name = new
        INDEX.append((new, "detail", bot, name, scale_txt, f"1/{sc}"))
    return group(f"VT-{bot}-{top}", _view_title, ps, x, y, name, scale_txt, bubble, triangles, note, note_w,
                 g_kind="view title", g_title=name)


_LASTVP = [0, 0, 0, 0]


def viewport(ps, key, scale, px, py_top, center_w=None):
    """Insert the detail block of view EXT[key] at 1/scale with its window's top-left at (px, py_top)
    (same frame the former paper-space viewport had: extents + PAD). Returns (px, w, h)."""
    x0, y0, x1, y1 = EXT[key]
    pw = (x1 - x0) / scale + 2 * PAD
    ph = (y1 - y0) / scale + 2 * PAD
    if center_w:
        px = px + (center_w - pw) / 2
    name = _BLK[EXT[key]]              # entity ltscale stays 1: AutoCAD draws a scaled block's linetypes at
                                       # world size (tested), so dashes plot at their EIT length
    ins = ps.add_blockref(name, (px + PAD, py_top - ph + PAD),
                          dxfattribs=A("S-DET", xscale=1.0 / scale, yscale=1.0 / scale))
    _LASTDET[:] = [ins, key, scale]
    _LASTVP[:] = [px, py_top - ph, pw, ph]
    if px < FX0 - 0.1 or px + pw > TBX + 0.1 or py_top - ph < FY0 - 0.1 or py_top > FY1 + 0.1:
        warn(f"detail {key} outside drawing area: x {px:.0f}-{px + pw:.0f}, y {py_top - ph:.0f}-{py_top:.0f}")
    print(f"  det {key:5s} 1:{scale:<4} {pw:6.1f} x {ph:6.1f}  at x={px:.0f} y_top={py_top:.0f}")
    return px, pw, ph


def _close_sheet():
    """scale everything composed for the open sheet (at paper coordinates) by SC about the origin and move it
    to its model-space position (i * SHEET_DX * SC, 0): detail blocks (inserted at 1/SC) end at scale 1,
    paper-size blocks at SC. A no-plot sheet edge and drawing area mark the sheet in model space."""
    from ezdxf.math import Matrix44
    i = _SH["i"]
    if i is None:
        return
    m = Matrix44.chain(Matrix44.scale(SC, SC, SC), Matrix44.translate(i * SHEET_DX * SC, 0, 0))
    for e in msp:
        if e.dxf.handle not in _SH["before"]:
            if e.dxftype() == "DIMENSION":
                warn(f"paper-level DIMENSION on sheet {i + 1}: put it inside a block")
            e.transform(m)
    x0 = i * SHEET_DX * SC
    pline(msp, [(x0, 0), (x0 + W * SC, 0), (x0 + W * SC, H * SC), (x0, H * SC)], "S-SHEET", close=True)
    pline(msp, [(x0 + FX0 * SC, FY0 * SC), (x0 + TBX * SC, FY0 * SC), (x0 + TBX * SC, FY1 * SC),
                (x0 + FX0 * SC, FY1 * SC)], "S-TB-AREA", close=True)
    _SH["i"] = None


def new_sheet(i):
    """open sheet i: insert the title block with its attributes. Returns model space; the content module
    draws at paper coordinates (0 - 420, 0 - 297) and the sheet is moved to x = i * SHEET_DX when closed."""
    _close_sheet()
    name, tl, sc = SHEETS[i]
    if TB_NAME not in doc.blocks:
        tb_define()
    _SH.update(i=i, before={e.dxf.handle for e in msp})
    TB_VALUES[i] = tb_values(name, tl, sc, i + 1)      # the title block goes to the layout (paper space)
    print(f"sheet {dwg_no(name)}")
    return msp


TB_VALUES = {}


def finish():
    """close the last sheet and add one layout per sheet: title block in paper space, one locked viewport
    at 1:SC onto the sheet's model-space area"""
    _close_sheet()
    _apply_colour_map()
    for i, (name, tl, sc) in enumerate(SHEETS):
        ps = doc.layouts.new(name)
        ps.page_setup(size=(W, H), margins=(0, 0, 0, 0), units="mm", offset=(0, 0), rotation=0, scale=1,
                      name=PAGE_NAME, device="DWG To PDF.pc3")
        ps.dxf_layout.dxf.current_style_sheet = CTB_NAME
        ps.dxf_layout.dxf.layout_flags = 0         # PSLTSCALE = 0 is PER LAYOUT (bit 1 of the layout flags); a new
                                                   # layout defaults to 1 and plotted patterns x 25 (1123, user 2026-09-30)
        vp = ps.add_viewport(center=(W / 2, H / 2), size=(W, H),
                             view_center_point=((i * SHEET_DX + W / 2) * SC, H / 2 * SC), view_height=H * SC,
                             dxfattribs=A("S-VPORT"))
        vp.dxf.flags = vp.dxf.flags | 16384        # lock display (VSF_LOCK_ZOOM)
        tb = ps.add_blockref(TB_NAME, (0, 0), dxfattribs=A("S-TTLB"))
        tb.add_auto_attribs(TB_VALUES[i])
        _centre_status(tb)
    n = len(SHEETS)
    doc.set_modelspace_vport(height=H * SC * 1.3, center=(((n - 1) * SHEET_DX + W) / 2 * SC, H / 2 * SC))
    left = [b.name for b in doc.blocks if b.name.startswith("DET-TMP")]
    if left:
        warn("detail blocks never placed on a sheet: " + ", ".join(left))


def index_csv(path):
    import csv
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["block", "kind", "sheet", "title", "scale", "insert scale"])
        w.writerows(INDEX)


AREA_W = TBX - FX0          # 320


def notes(items):
    """join note paragraphs; blank string = small gap"""
    return "\\P".join(items)

def table(ps, x, y_top, cols, heads, rows, rh=5.2, bold_first_col=False):
    """simple grid table; cols = list of column x-offsets incl. right edge"""
    xs = [x + c for c in cols]
    nr = len(rows) + 1
    for k in range(nr + 1):
        line(ps, (xs[0], y_top - k * rh), (xs[-1], y_top - k * rh), "S-TTLB-THIN" if 0 < k < nr else "S-TTLB")
    for cx in xs:
        line(ps, (cx, y_top), (cx, y_top - nr * rh), "S-TTLB-THIN")
    for cx, h_ in zip(xs, heads):
        text(ps, h_, (cx + 1.3, y_top - rh / 2), 2.0, align=TA.MIDDLE_LEFT, style="ANB")
    for r, row in enumerate(rows, start=1):
        for i, (cx, v) in enumerate(zip(xs, row)):
            text(ps, v, (cx + 1.3, y_top - r * rh - rh / 2), 2.0, align=TA.MIDDLE_LEFT,
                 style="ANB" if (bold_first_col and i == 0) else "AN")
    return y_top - nr * rh



def stirrup(ps, tl, tr, br, bl, leg, layer="S-REBR-SEC"):
    """closed stirrup on its centreline. Each corner is an arc concentric with its corner bar
    (corner = (cx, cy, R), R = bar radius + half stirrup diameter), so the stirrup wraps the bars.
    Both 135 deg hooks are at the top-left bar: one end wraps from the top edge round to 225 deg, the other
    from the left edge round to 45 deg; the two legs run into the core at 45 deg, one each side of the bar."""
    def pt(c, ang):
        return (c[0] + c[2] * math.cos(math.radians(ang)), c[1] + c[2] * math.sin(math.radians(ang)))
    b = lambda deg: math.tan(math.radians(deg) / 4)          # bulge of a CCW arc of 'deg'
    d = (0.7071, -0.7071)                                     # hook legs: 45 deg down into the core
    p45, p225 = pt(tl, 45), pt(tl, 225)
    pts = [(p45[0] + leg * d[0], p45[1] + leg * d[1], 0),    # hook end 1
           (*p45, b(135)), (*pt(tl, 180), 0),                 # wrap TL bar 45 -> 180
           (*pt(bl, 180), b(90)), (*pt(bl, 270), 0),
           (*pt(br, 270), b(90)), (*pt(br, 0), 0),
           (*pt(tr, 0), b(90)), (*pt(tr, 90), 0),
           (*pt(tl, 90), b(135)), (*p225, 0),                 # wrap TL bar 90 -> 225
           (p225[0] + leg * d[0], p225[1] + leg * d[1], 0)]  # hook end 2
    e = ps.add_lwpolyline(pts, format="xyb", dxfattribs=A(layer))
    e.dxf.flags = e.dxf.flags | 128
    return e


def rng(a, b, s):
    out, y = [], a
    while y <= b + 1e-6:
        out.append(y)
        y += s
    return out


# ----------------------------------------------------------------------- 1102: tie arrangements (sections, 1:25)
def crosstie(sp, pa, pb, r, leg, layer="S-REBR-SEC", both135=False):
    """crosstie between two bars, wrapping both (arcs concentric with the bars, radius r).
    The body runs tangent to the bars on the -n side; at pa it bends 135 deg round the bar with the
    tail back into the core, at pb 90 deg round the bar with the tail along the face (outside the hoop).
    The side (s = +/-1) is chosen so the 135 deg tail points away from the top-left corner, where the
    hoop's own 135 deg hooks are. both135: 135 deg (seismic) hooks at both ends, the pb tail also into the core."""
    (xa, ya), (xb, yb) = pa, pb
    L = math.hypot(xb - xa, yb - ya)
    ux, uy = (xb - xa) / L, (yb - ya) / L
    back = math.degrees(math.atan2(-uy, -ux))
    tail = lambda s: math.radians(back - 135 * s)               # 135 deg tail direction at pa
    toward_tl = lambda s: -math.cos(tail(s)) + math.sin(tail(s))
    s = min((1, -1), key=toward_tl)
    nx, ny = -uy * s, ux * s
    f0 = math.degrees(math.atan2(-ny, -nx))                   # body side of both bars
    on = lambda c, ang: (c[0] + r * math.cos(math.radians(ang)), c[1] + r * math.sin(math.radians(ang)))
    b = lambda deg: math.tan(math.radians(deg) / 4) * s
    a1 = on(pa, f0 - 135 * s)                                # 135 deg hook end of the arc at pa
    ta = tail(s)
    if both135:                                              # mirror of the pa hook: tail at fwd + 135 deg
        b1 = on(pb, f0 + 135 * s)
        tb = math.radians(math.degrees(math.atan2(uy, ux)) + 135 * s)
        end, bb = (b1[0] + leg * math.cos(tb), b1[1] + leg * math.sin(tb), 0), b(135)
    else:
        b1 = on(pb, f0 + 90 * s)                             # 90 deg hook end of the arc at pb
        end, bb = (b1[0] + leg * nx, b1[1] + leg * ny, 0), b(90)
    pts = [(a1[0] + leg * math.cos(ta), a1[1] + leg * math.sin(ta), 0),
           (*a1, b(135)), (*on(pa, f0), 0),
           (*on(pb, f0), bb), (*b1, 0), end]
    e = sp.add_lwpolyline(pts, format="xyb", dxfattribs=A(layer))
    return e


# ======================================================================= paper-space text helpers (normal rule)
LPN = PITCH                      # 3.33 line pitch at 2.0 text


REL = ("=", "≤", "≥", "≈", "<", ">", "×", "+", "–", "−")


def glue(words):
    """keep a relation with its operands: 'hx ≤ 350', '(R = 5)', '≥ 1.2 ΣMb' never break inside"""
    out = []
    for w in words:
        if out and (w in REL or out[-1].split()[-1] in REL):
            out[-1] += " " + w
        else:
            out.append(w)
    return out


def wrap_s(s, h, width, style="AN"):
    out, cur = [], ""
    for w in glue(i18n.para(s).split()):
        t = (cur + " " + w).strip()
        if cur and text_w(t, h, style) > width:
            out.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    return i18n.check_lines(out or [""], h, width, style)


# Every table of the standard set has a number and a name, "TABLE n - NAME", numbered in one sequence: the
# general notes hold 1 - 10 (1001 - 1003 Rev B), the typical details continue from 11 in sheet order. Text cites a
# table by its number only - "TABLE 18" - never "TABLE (1126)" or "1002 TABLE 6" (user 2026-09-30).
TABLES = {
    # general notes (cited from the typical details)
    "HOOKS": (4, "HOOKS AND BENDS"),
    "LAPS": (6, "LAP AND ANCHORAGE LENGTH"),
    "COVER": (7, "MINIMUM CLEAR COVER BY STRUCTURAL ELEMENT"),
    # typical details
    "TIES": (11, "COLUMN TIES AND SPLICES BY FRAME TYPE"),
    "TIESP": (12, "MAXIMUM TIE SPACING (mm)"),
    "CALL": (13, "COLUMN SCHEDULE CALL-UP (EXAMPLE)"),
    "BSCHED": (14, "BEAM SCHEDULE (EXAMPLE)"),
    "BFRAME": (15, "BEAM REINFORCEMENT BY FRAME TYPE"),
    "PUNCH": (16, "PUNCHING SHEAR REINFORCEMENT RULES"),
    "TRIM": (17, "MINIMUM TRIMMING BARS AT SLAB OPENINGS"),
    "SOG": (18, "SLAB-ON-GROUND JOINTS AND DOWELS"),
    "SLAB": (19, "SLAB THICKNESS AND REINFORCEMENT"),
    "FILL": (20, "SUBGRADE, FILL AND BACKFILL UNDER SLABS ON GROUND"),
}


def TAB(key):
    """citation of a table: 'TABLE n'"""
    return f"TABLE {TABLES[key][0]}"


def TABT(key):
    """title of a table: 'TABLE n - NAME'"""
    return f"TABLE {TABLES[key][0]} - {TABLES[key][1]}"


def tbl(ps, x, y_top, widths, heads, rows, align, title=None, rh=5.2):
    """grid table, text 2.0; every cell centred on its row (MIDDLE alignment); align L / C per column.
    title = TABT(key): every table carries its number and name"""
    if not (title and title.startswith("TABLE ")):
        warn(f"table without a number and name: {title!r} - register it in TABLES, pass title=TABT(key)")
    if title:
        text(ps, title, (x, y_top + 2.0), 2.8, "S-TITLE", style="ANB")
    xs = [x]
    for w in widths:
        xs.append(xs[-1] + w)
    if xs[-1] > TBX - 1.0:
        warn(f"table '{title}' runs into the title strip: right edge {xs[-1]:.1f} > {TBX - 1.0:.1f}")
    allrows = [heads] + rows
    cells = [[wrap_s(c, 2.0, w - 2.0, "ANB" if r == 0 or (i == 0) else "AN") for i, (c, w) in enumerate(zip(row, widths))]
             for r, row in enumerate(allrows)]
    y = y_top
    for r, row in enumerate(cells):
        n = max(len(c) for c in row)
        h = rh + (n - 1) * LPN
        line(ps, (xs[0], y), (xs[-1], y), "S-TTLB" if r <= 1 else "S-TTLB-THIN")
        ym = y - h / 2
        for i, (cl, cx) in enumerate(zip(row, xs)):
            cen = align[i] == "C"
            tx = cx + widths[i] / 2 if cen else cx + 1.2
            for k, ln in enumerate(cl):
                text(ps, ln, (tx, ym + ((len(cl) - 1) / 2 - k) * LPN), 2.0, "S-TEXT",
                     TA.MIDDLE_CENTER if cen else TA.MIDDLE_LEFT, style="ANB" if (r == 0 or i == 0) else "AN")
        y -= h
    line(ps, (xs[0], y), (xs[-1], y), "S-TTLB")
    for cx in xs:
        line(ps, (cx, y_top), (cx, y), "S-TTLB-THIN")
    if y < FY0 + 1.0:
        warn(f"table '{title}' runs below the frame: bottom y = {y:.1f}")
    return y


def zone(a, b, s, first=50):
    """stirrup positions from face a toward b (either direction): first at 'first', then s"""
    sg = 1 if b > a else -1
    out, x = [], a + sg * first
    while (x - b) * sg <= 1e-6:
        out.append(x)
        x += sg * s
    return out


def row_label(sp, P, rows, i, y_, S, gap=1.5, avoid=()):
    """label of dimension row i (rows = [(label, [(a, b, text), ...]), ...], nearest the object first): right-
    aligned just in front of the row's first dimension, stepped left past any extension line of an outer row
    that rises through this row (user, 2026-09-30: a row label belongs beside its dimensions, not in a margin)"""
    lab, row = rows[i]
    if not lab:
        return
    w, g = text_w(lab, 2.0) * S, gap * S
    outer = sorted({x for _, r in rows[i + 1:] for a, b, _ in r for x in (a, b)} | set(avoid), reverse=True)
    xe = min(min(a, b) for a, b, _ in row) - g
    moved = True
    while moved:
        moved = False
        for x in outer:
            if xe - w - g < x < xe + g:
                xe, moved = x - g, True
    text(sp, lab, P(xe, y_), 2.0 * S, align=TA.MIDDLE_RIGHT)


def lap_crank(x_end, x_other, y, dy, past=100.0):
    """office standard for drawing a lap splice (user, 2026-09-30): the lapped bar runs offset dy alongside the
    other bar from its own end x_end, past the other bar's end x_other by `past`, then cranks back to its main
    line y at 1:6 max. (run = 6 x offset; ACI 318-19 10.7.4.1 for offset bars, office practice for laps - GD-01
    instruction, 102 RC Beam). Returns the three points (model units, before P); the caller adds the rest of the
    bar. Bar ends carry no end mark (no slash): a plain end = the bar stops. Keep >= 150 real between collinear
    bar ends and finish the crank before the next bar on the offset line starts."""
    sg = 1 if x_other > x_end else -1
    xk = x_other + sg * past
    return [(x_end, y + dy), (xk, y + dy), (xk + sg * 6 * abs(dy), y)]


# ----------------------------------------------------------------------- GD-01 elevation symbols (102 RC Beam)
def nf_hatch(sp, pts, S):
    """non-focus element (user, 2026-09-30): every element that is not the subject of the detail - beam and slab
    stubs in a column detail, columns in a beam detail, beams in a slab detail - is hatched grey ANSI31 at 1.6 mm
    pitch (like the columns of GD-01); its bars go on S-REBR-NF (grey)"""
    return hatch(sp, pts, "ANSI31", pscale("ANSI31", S, 1.6))


def rect(P, x0, y0, x1, y1):
    return [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]


def grid_bubble(sp, P, x, y_bub, y_bot, letter, S):
    """grid bubble (7 mm circle, 2.8 mm bold letter) at y_bub, grid line (centre linetype) down to y_bot"""
    r = 3.5 * S
    line(sp, P(x, y_bot), P(x, y_bub - r), "S-CENT")
    sp.add_circle(P(x, y_bub), r, dxfattribs=A("S-SYMB"))
    text(sp, letter, P(x, y_bub), 2.8 * S, "S-TEXT", TA.MIDDLE_CENTER, style="ANB")


def callout(sp, P, n, c, tip, S):
    """numbered callout: 4 mm circle at c, thin leader from its edge to a dot on the bar / stirrup at tip"""
    r = 2.0 * S
    (cx, cy), (tx, ty) = c, tip
    L = math.hypot(tx - cx, ty - cy) or 1.0
    sp.add_circle(P(cx, cy), r, dxfattribs=A("S-ANNO"))
    text(sp, str(n), P(cx, cy), 2.0 * S, "S-TEXT", TA.MIDDLE_CENTER)
    line(sp, P(cx + (tx - cx) * r / L, cy + (ty - cy) * r / L), P(tx, ty), "S-ANNO")
    dot(sp, P(tx, ty), 0.35 * S, "S-ANNO")


def callout_list(sp, P, x, y_top, items, S, width=80.0):
    """the callout texts beside a detail: numbered 4 mm circle, wrapped text (2.0 mm); returns the bottom y"""
    y = y_top
    r = 2.0 * S
    for n, s_ in enumerate(items, 1):
        lines = wrap(s_, TXT_H, width - 7)
        sp.add_circle(P(x + r, y - r), r, dxfattribs=A("S-ANNO"))
        text(sp, str(n), P(x + r, y - r), 2.0 * S, "S-TEXT", TA.MIDDLE_CENTER)
        for k, ln in enumerate(lines):
            text(sp, ln, P(x + 7 * S, y - r - k * PITCH * S), 2.0 * S, "S-TEXT", TA.MIDDLE_LEFT)
        y -= max(2 * r, (len(lines) - 1) * PITCH * S + 2 * r) + NGAP * S
    return y


def zone_band(sp, P, zones, y_top, S, h=3.6):
    """zone boxes under the soffit (GD-01): [(x0, x1, label), ...], 3.6 mm high, grey outline, label centred"""
    hh = h * S
    for x0, x1, t in zones:
        pline(sp, [P(x0, y_top), P(x1, y_top), P(x1, y_top - hh), P(x0, y_top - hh)], "S-ZONE", close=True)
        text(sp, t, P((x0 + x1) / 2, y_top - hh / 2), 2.0 * S, "S-TEXT", TA.MIDDLE_CENTER)
    return y_top - hh


def bar_end_legend(ps, x, y_top, width, kinds=None):
    """paper-space key to the bar ends used on elevations: plain end = stops (no slash, user 2026-09-30),
    hook, break, cranked lap"""
    text(ps, "LEGEND", (x, y_top - 2.8), 2.8, "S-TITLE", style="ANB")
    rows = [
        ("END", "PLAIN BAR END, NO MARK: THE BAR STOPS HERE (END OF AN ADDITIONAL / CUT-OFF BAR OR OF A LAPPED BAR)"),
        ("HOOK", "STANDARD 90° HOOK, 12 db TAIL, BENT IN THE DIRECTION DRAWN"),
        ("BREAK", "BAR DRAWN TO A BREAK LINE: THE BAR CONTINUES"),
        ("LAP", "LAP SPLICE: THE LAPPED BAR IS CRANKED (1:6 MAX.) ALONGSIDE THE OTHER OVER THE LAP (DRAWN APART, "
                "PLACED IN CONTACT); LAP LENGTH PER TABLE 6"),
        ("STIR", "STIRRUPS AND TIES IN ELEVATION: HIDDEN LINE, GREY"),
        ("NF", "OTHER ELEMENT (NOT THE SUBJECT OF THE DETAIL): HATCHED GREY, ITS BARS GREY"),
        ("GRID", "GRID LINE AND GRID BUBBLE"),
        ("CALL", "CALLOUT: NUMBER REFERS TO THE LIST BESIDE THE DETAIL"),
    ]
    if kinds:
        rows = [r for r in rows if r[0] in kinds]
    y = y_top - 2.8 - 5.0
    for kind, s in rows:
        lines = wrap_s(s, 2.0, width - 20)
        ym = y - (len(lines) - 1) * LPN / 2 - 1.0            # symbol centred on the text block
        if kind == "END":
            line(ps, (x, ym), (x + 14, ym), "S-REBR")
        elif kind == "HOOK":
            bar(ps, [(x, ym + 1.5), (x + 13, ym + 1.5), (x + 13, ym - 2.5)], 0.4)
        elif kind == "BREAK":
            line(ps, (x, ym), (x + 13, ym), "S-REBR")
            zbreak(ps, (x + 13, ym - 3.0), (x + 13, ym + 3.0), 1)
        elif kind == "LAP":                                  # cranked lap (lap_crank, paper scale)
            line(ps, (x, ym), (x + 8, ym), "S-REBR")
            pline(ps, [(x + 2, ym + 1.0), (x + 9, ym + 1.0), (x + 15, ym), (x + 18, ym)], "S-REBR")
        elif kind == "STIR":
            line(ps, (x, ym), (x + 16, ym), "S-STIR-ELEV")
        elif kind == "NF":
            pts = [(x, ym - 2.0), (x + 16, ym - 2.0), (x + 16, ym + 2.0), (x, ym + 2.0)]
            pline(ps, pts, "S-CONC-VIS", close=True)
            hatch(ps, pts, "ANSI31", pscale("ANSI31", 1, 1.6))
            line(ps, (x + 1.5, ym), (x + 14.5, ym), "S-REBR-NF")
        elif kind == "GRID":
            line(ps, (x, ym), (x + 10, ym), "S-CENT")
            ps.add_circle((x + 13.5, ym), 3.5 * 0.6, dxfattribs=A("S-SYMB"))
        else:
            ps.add_circle((x + 8, ym), 2.0, dxfattribs=A("S-ANNO"))
            text(ps, "1", (x + 8, ym), 2.0, "S-TEXT", TA.MIDDLE_CENTER)
        for k, ln in enumerate(lines):
            text(ps, ln, (x + 20, y - k * LPN), 2.0, align=TA.TOP_LEFT)
        y -= len(lines) * LPN + 2.0
    return y


def notes_block(ps, x, y_top, width, title, items):
    text(ps, title, (x, y_top - 2.8), 2.8, "S-TITLE", style="ANB")
    y = y_top - 2.8 - 3.0
    for num, s in items:
        lines = wrap_s(s, 2.0, width - 6.0)
        for k, ln in enumerate(lines):
            if k == 0:
                text(ps, num, (x, y - 2.0), 2.0, "S-TEXT")
            text(ps, ln, (x + 6.0, y - 2.0), 2.0, "S-TEXT")
            y -= LPN
        y -= 1.0
    if y < FY0 + 1.0:
        warn(f"notes block '{title}' runs below the frame: bottom y = {y:.1f}")
    return y


# ----------------------------------------------------------------------- slab-on-ground joint header (Beca)
def pour_header(sp, P, xj, xl, xr, y, S, left="FIRST POUR", right="SECOND POUR", y_joint=None):
    """Beca joint header: a line with arrows both ends and a dot on the joint, a tick down toward the joint,
    FIRST POUR / SECOND POUR over the halves (model units via P, text sized for 1:S)."""
    line(sp, P(xl, y), P(xr, y), "S-ANNO")
    for xa, xb in ((xl, xl + 1), (xr, xr - 1)):
        arrowhead(sp, P(xa, y), P(xb, y), ARROW * S, "S-ANNO")
    dot(sp, P(xj, y), 0.5 * S, "S-ANNO")
    line(sp, P(xj, y), P(xj, y_joint if y_joint is not None else y - 6 * S), "S-ANNO")
    text(sp, left, P((xl + xj) / 2, y + 1.2 * S), 2.0 * S, "S-TEXT", TA.BOTTOM_CENTER)
    text(sp, right, P((xj + xr) / 2, y + 1.2 * S), 2.0 * S, "S-TEXT", TA.BOTTOM_CENTER)


# ----------------------------------------------------------------------- paper-size helpers -> blocks
table = _grouped("TBL", table)
tbl = _grouped("TBL", tbl)
notes_block = _grouped("NOTES", notes_block)
bar_end_legend = _grouped("KEY", bar_end_legend)
