"""
portal.frame: the 2-D analytical model of a steel frame made of columns and rafters (beams), the basis of the
rafter / column section finder (user, 2026-12-01: "we will focus for rafter and column first ... make analytical
model show me"; "AISC LRFD SS400 with load combination prescribe in TH").

Model (units N, mm)
    plane   X horizontal, Y up; every node held out of plane (DZ, RX, RY), so the 3-D solver works as a plane frame
    members work lines on the member centre lines, each cut into n_seg elements (P-delta along the member, smooth
            diagrams); joints rigid unless stated
    sections per member group: a TIS / JIS rolled H by name, or a built-up section (portal.sections.stacked: two H
            bolted flange to flange, engineer's markup 01/12/2026); strong axis in the frame plane
Load cases (unfactored)
    D   self-weight of the frame (77.0 kN/m3, MOI notification B.E. 2567 Table 2) + superimposed dead loads on the
        roof surface (kPa x frame spacing, per rafter length)
    L   roof live load on plan (kPa x spacing x cos(slope), per rafter length): MR B.E. 2566 cl. 11 roof 50 kg/m2
    W*  wind on the canopies, normal to the roof: qh G CN x spacing (portal.wind; positive CN = toward the top surface)
Combinations
    strength  MR B.E. 2566 cl. 7: U1 = 1.4D + 1.7L; U2 = 0.75(1.4D + 1.7L) + 1.6W; U3 = 0.9D + 1.6W (each W case)
    service   L, D + L, W (MOI notification B.E. 2567 cl. 8 Table 1 deflection limits)

    from portal.frame import carport, gable, analyse
    res = analyse(carport())            # the RRACKS carport frame (drawing pack Rev A, S-201 / S-203)
"""
from dataclasses import dataclass, field
import math

from Pynite import FEModel3D

from portal import sections as S

E = 200_000.0                          # MPa, AISC 360-16
G = 77_200.0
NU = 0.3
GAMMA = 77.0e-6                        # N/mm3: steel 77.0 kN/m3 (MOI notification B.E. 2567 Table 2, item 14)
KG = 9.80665e-3                        # kg/m2 -> kPa (and kg -> kN)
ROOF_LL_KPA = 50 * KG                  # MR B.E. 2566 cl. 11 (5) roof 50 kg/m2 = 0.490 kPa

STRENGTH = {"U1 = 1.4D + 1.7L": {"D": 1.4, "L": 1.7}}             # MR B.E. 2566 cl. 7(1)
SERVICE = {"D": {"D": 1.0}, "L": {"L": 1.0}, "D + L": {"D": 1.0, "L": 1.0}}


@dataclass
class FrameModel:
    """geometry, sections, supports and loads of one frame"""
    title: str
    nodes: dict                        # name -> (x, y) mm, work points
    members: dict                      # name -> (i, j, group)
    sections: dict                     # group -> section name or section dict (portal.sections)
    supports: dict                     # node -> "fixed" | "pinned"
    spacing: float                     # mm, frame spacing (tributary width)
    sdl: dict = field(default_factory=dict)     # name -> kPa on the roof surface (case D)
    ll_kpa: float = ROOF_LL_KPA        # on plan (case L)
    source: str = ""
    assumed: list = field(default_factory=list)  # assumptions to show and list as open items
    marks: dict = field(default_factory=dict)    # node -> label shown on the page (grid, ridge, tip)
    roof_groups: tuple = ("beam",)     # member groups that carry the roof loads
    canopies: list = field(default_factory=list)  # [(x0, x1, name)] plan extents of the roof planes, left to right
    wind_split: dict = field(default_factory=dict)  # canopy name -> plan x between its windward / leeward halves
                                                    # (default: the middle of the canopy)
    wind: dict = field(default_factory=dict)     # {"qhG_kpa": .., "cases": portal.wind.free_roof_cases(), "basis": ..}
    ties: list = field(default_factory=list)     # [(member, member)]: parallel members tied by rigid links at every
                                                 # pair of element nodes (built-up beam + stiffener, markup of A2)
    extra_links: list = field(default_factory=list)  # [(node i, node j, pin at j)]: single rigid arms (stiffener end
                                                     # to the post top joint, markup of Rev B), named LX1, LX2 ...

    @property
    def sdl_kpa(self):
        return sum(self.sdl.values())

    def section(self, group):
        return S.get(self.sections[group])


def gable(span=26_000.0, eave=6_000.0, slope=0.325, spacing=10_000.0, column="H 450x200x9x14",
          rafter="H 400x200x8x13", bases="pinned"):
    """single-span gable portal (the SPF example of jobs/steel_portal_frame README §2); trial sections"""
    rise = span / 2 * slope
    return FrameModel(
        title="Gable portal frame (SPF example)",
        nodes={"1": (0.0, 0.0), "2": (0.0, eave), "3": (span / 2, eave + rise), "4": (span, eave), "5": (span, 0.0)},
        members={"C1": ("1", "2", "column"), "R1": ("2", "3", "beam"), "R2": ("3", "4", "beam"),
                 "C2": ("5", "4", "column")},
        sections={"column": column, "beam": rafter}, supports={"1": bases, "5": bases}, spacing=spacing,
        sdl={"roofing (SPF)": 0.20}, ll_kpa=0.50,
        source="SPF example geometry and loads (jobs/steel_portal_frame README §2); trial sections")


ALIAS = {"HW300x300x10x15": "H 300x300x10x15", "HM440x300x11x18": "H 440x300x11x18"}


def carport(column="HW300x300x10x15", beam="HM440x300x11x18", stiffener="H 200x200x8x12", *, cant=5_068.64,
            span=15_564.55, ridge=7_762.0, ext=338.71, slope_deg=5.0, us_a=3_034.0, base=30.0, spacing=7_500.0,
            stiff_len=None, sdl=None, bases="fixed", wind=True, province="Chonburi", stiffener_model="links",
            post_b="face", purlins=("purlins C300, S-501", 13_365.0), wind_areas="canopies"):
    """the RRACKS solar carport frame (drawing pack Rev A, S-201 key levels, S-203 frame elevation):
    post A under the valley, post B at the right edge, one beam down-up-down at slope_deg on a single work line
    through the main beam centre. us_a = underside of the main beam at post A (mm above finished ground), base =
    underside of the base plate (30 grout on the footing top at +-0.000).
    stiffener: the second H bolted under the main beam over stiff_len (default span / 8, rounded to 50 mm) each side
    of post A and on the span side of post B (engineer's markup of proposal A1); None = no stiffener (the pack's
    haunch brackets are not modelled).
    purlins: (label, total kg) of the purlins in the dead load (default the pack's S-501 C300 runs).
    wind_areas: "canopies" = three monoslope canopies split at the valley and the ridge, each with its own
    windward / leeward halves (proposals A1 - A5, Rev B prints 1 - 6); "fig27.3-5" = the engineer's markup of print 6
    (01/12/2026: "for rafter we have to check 2 area from 2 fig reference"): the cantilever as a monoslope free roof
    (Fig. 27.3-4) and post A - ridge - right edge as one pitched free roof (Fig. 27.3-5; theta < 7.5 deg uses the
    monoslope coefficients, note 3), its halves the two slopes either side of the ridge."""
    if wind_areas not in ("canopies", "fig27.3-5"):
        raise ValueError(f"wind_areas {wind_areas!r}: 'canopies' or 'fig27.3-5'")
    column, beam = ALIAS.get(column, column), ALIAS.get(beam, beam)
    from drafter.tis_sections import section
    d = section(beam)["dims"][0]
    t = math.tan(math.radians(slope_deg))
    ya = us_a + d / 2 / math.cos(math.radians(slope_deg))             # main beam centre line over post A
    yr = ya + ridge * t
    yb = yr - (span - ridge) * t

    def y_at(x):
        return ya + (-x) * t if x <= 0 else (ya + x * t if x <= ridge else yr - (x - ridge) * t)

    nodes = {"A0": (0.0, base), "B0": (span, base), "TL": (-cant, y_at(-cant)), "A": (0.0, ya),
             "R": (ridge, yr), "B": (span, yb), "TR": (span + ext, yb - ext * t)}
    ties, extra_links = [], []
    if stiffener and stiffener_model == "links":
        # engineer's markup of A2: "how stiffener model and link to main rafter? rigid link applied?" -> the stiffener
        # is its own member on its centroid line, e below the main beam work line (measured vertically: the links
        # are vertical, 5 deg off the bolt axis), tied to the main beam by rigid links at every element node (~ the
        # bolt pitch); the posts frame into the stiffener's centroid line
        ls = stiff_len or round(span / 8 / 50) * 50
        e = (d + section(stiffener)["dims"][0]) / 2 / math.cos(math.radians(slope_deg))
        nodes.update({"SA1": (-ls, y_at(-ls)), "SA2": (ls, y_at(ls)), "SB1": (span - ls, y_at(span - ls)),
                      "SA1s": (-ls, y_at(-ls) - e), "AS": (0.0, ya - e), "SA2s": (ls, y_at(ls) - e),
                      "SB1s": (span - ls, y_at(span - ls) - e)})
        members = {"PA": ("A0", "AS", "column"),
                   "BL1": ("TL", "SA1", "beam"), "BL2": ("SA1", "A", "beam"),
                   "BM1": ("A", "SA2", "beam"), "BM2": ("SA2", "R", "beam"),
                   "BM3": ("R", "SB1", "beam"), "BR": ("B", "TR", "beam"),
                   "SL": ("SA1s", "AS", "stiffener"), "SR": ("AS", "SA2s", "stiffener")}
        if post_b == "face":
            # engineer's markup of Rev B S-203 (01/12/2026): "extent column top end under and cut under rafter then
            # stiffener cut and end at column face": post B runs up to the rafter (node B); the stiffener stops at the
            # post's face, its end tied to the post top joint by a rigid arm, PINNED at the stiffener end (end plate /
            # bearing: axial + shear, no moment - ASSUMED); the rafter is split at the face for the ties
            xf = span - section(column)["dims"][0] / 2
            nodes.update({"SBf": (xf, y_at(xf)), "SBe": (xf, y_at(xf) - e)})
            members.update({"PB": ("B0", "B", "column"), "BM4": ("SB1", "SBf", "beam"), "BM5": ("SBf", "B", "beam"),
                            "SB": ("SB1s", "SBe", "stiffener")})
            extra_links.append(("B", "SBe", True))
        else:
            nodes["BS"] = (span, yb - e)
            members.update({"PB": ("B0", "BS", "column"), "BM4": ("SB1", "B", "beam"),
                            "SB": ("SB1s", "BS", "stiffener")})
        secs = {"column": column, "beam": beam, "stiffener": stiffener}
        ties = [("BL2", "SL"), ("BM1", "SR"), ("BM4", "SB")]
    elif stiffener:
        # proposal A2: one member with the combined section on the main beam work line (no offset, no links)
        ls = stiff_len or round(span / 8 / 50) * 50
        nodes.update({"SA1": (-ls, y_at(-ls)), "SA2": (ls, y_at(ls)), "SB1": (span - ls, y_at(span - ls))})
        members = {"PA": ("A0", "A", "column"), "PB": ("B0", "B", "column"),
                   "BL1": ("TL", "SA1", "beam"), "BL2": ("SA1", "A", "built-up"),
                   "BM1": ("A", "SA2", "built-up"), "BM2": ("SA2", "R", "beam"),
                   "BM3": ("R", "SB1", "beam"), "BM4": ("SB1", "B", "built-up"), "BR": ("B", "TR", "beam")}
        secs = {"column": column, "beam": beam, "built-up": S.stacked(beam, stiffener)}
    else:
        members = {"PA": ("A0", "A", "column"), "PB": ("B0", "B", "column"), "BL": ("TL", "A", "beam"),
                   "BM1": ("A", "R", "beam"), "BM2": ("R", "B", "beam"), "BR": ("B", "TR", "beam")}
        secs = {"column": column, "beam": beam}
    if sdl is None:
        # secondary steel from the pack's material schedule S-501 over the canopy 45.4 x 21.05 m (955.7 m2 along the
        # slope); modules 0.15 kPa (engineer's markup of proposal A1, 01/12/2026)
        area = 45_400 * 21_052 / 1e6
        sdl = {f"{purlins[0]} {purlins[1]:,.0f} kg": purlins[1] * KG / area,
               "M-rails, S-501 2 588 kg": 2_588 * KG / area,
               "gutters, S-501 2 299 kg": 2_299 * KG / area,
               "modules 735 W (engineer 01/12/2026)": 0.15}
    w = {}
    if wind:
        from portal import wind as W
        v = W.gust_speed(province)
        q = W.qh_kpa(v)
        w = {"qhG_kpa": q * W.G, "qh_kpa": q, "V": v, "cases": W.free_roof_cases(),
             "basis": f"DPT 1311-50 {province} group {W.PROVINCE_GROUP[province]}: V50 "
                      f"{W.DPT_GROUPS[W.PROVINCE_GROUP[province]][0]:g} m/s x TF "
                      f"{W.DPT_GROUPS[W.PROVINCE_GROUP[province]][1]:g} x 1.52 = {v:.1f} m/s gust; ASCE 7-16 27.3.2: "
                      f"qh = 0.613 Kz Kzt Kd Ke V2 = {q:.3f} kPa ({W.exposure_factor()[1]}, Kd {W.KD}), "
                      f"G {W.G}, CN Figs. 27.3-4 / 27.3-7"}
    assumed = ["walkways and their supports not included (material TBC)"]
    if stiffener and stiffener_model == "links":
        assumed.insert(0, f"stiffener {stiffener} TRIAL (to be sized); rigid links at the element nodes = no bolt "
                          f"slip (full interaction)")
    elif stiffener:
        assumed.insert(0, f"stiffener {stiffener} TRIAL (to be sized); full composite action")
        assumed.append("composite centroid offset not modelled (work line = main beam centre)")
    if wind:
        from portal import wind as W
        assumed.append(f"wind {W.exposure_factor()[1]}, flat site (Kzt 1.0), rigid (G 0.85): site data TBC")
    return FrameModel(
        title="RRACKS solar carport frame (drawing pack Rev A)",
        nodes=nodes, members=members, sections=secs,
        supports={"A0": bases, "B0": bases}, spacing=spacing, sdl=sdl,
        source="RRACKS solar carport drawing pack Rev A (30-11-2026), S-201 / S-203 geometry; engineer's markup of "
               "proposal A1 (01/12/2026)",
        assumed=assumed,
        marks={"A": "post A (valley)", "B": "post B", "R": "ridge", "TL": "cantilever tip"},
        roof_groups=("beam", "built-up"),
        canopies=([(-cant, 0.0, "left canopy"), (0.0, ridge, "middle canopy"), (ridge, span + ext, "right canopy")]
                  if wind_areas == "canopies" else
                  [(-cant, 0.0, "cantilever (monoslope, Fig. 27.3-4)"),
                   (0.0, span + ext, "post A - ridge - edge (pitched, Fig. 27.3-5)")]),
        wind_split={} if wind_areas == "canopies" else {"post A - ridge - edge (pitched, Fig. 27.3-5)": ridge},
        wind=w, ties=ties, extra_links=extra_links)


W_SDL = {                              # RRACKS W version pack Rev A (02-12-2026) W-501 take-off, kg
    "purlins C250x75x20x2.5, W-501": 11_761.0,
    "M-rails, W-501": 3_901.0,
    "walkways + seats, W-501": 1_457.0 + 623.0 + 190.0,
    "gutters, W-501": 2_359.0}


def carport_w(column="H 300x300x10x15", beam="H 440x300x11x18", stiffener="H 200x200x8x12", *, wing=7_463.49,
              span=15_524.70, slope_deg=5.0, us_valley=3_000.0, base=30.0, spacing=7_500.0, stiff_len=1_500.0,
              bases="fixed", wind=True, province="Chonburi", sdl=None, run_length=45_400.0, purlins=None):
    """the RRACKS solar carport W version (drawing pack W Rev A, 02-12-2026, W-201 / W-203): edge - valley A - ridge -
    valley B - edge at slope_deg on one work line through the main beam centre; posts under both valleys, a wing
    cantilever beyond each post, the ridge in the middle of A - B. us_valley = underside of the main beam at the
    valleys (W-201: +3.000, held for any beam depth), base = underside of the base plate (30 grout).
    stiffener: a second H bolted under the beam over stiff_len (plan) each side of both posts, its own member tied to
    the beam by rigid links (the Rev B detail at post A, engineer's markup of proposal A2); None = no stiffener. The
    posts frame into the stiffener's centroid line.
    Wind: three areas, the engineer's method of 01/12/2026 (markup of the Rev B print 6): each wing a monoslope free
    roof (Fig. 27.3-4, halves at its middle), valley A - ridge - valley B a pitched free roof (Fig. 27.3-5; theta < 7.5
    deg: monoslope CN, note 3; halves at the ridge).
    sdl None = the W-501 take-off (purlins, M-rails, walkways, gutters) over the canopy run_length x beam length along
    the slope, plus modules 0.15 kPa (engineer 01/12/2026); purlins = (label, total kg) replaces the W-501 purlins
    (engineer 02/12/2026: C 200x90x20x2.3 instead of the pack's C250)."""
    from drafter.tis_sections import section
    beam = ALIAS.get(beam, beam)
    column = ALIAS.get(column, column)
    d = section(beam)["dims"][0]
    th = math.radians(slope_deg)
    t, c = math.tan(th), math.cos(th)
    ridge = span / 2
    yv = us_valley + d / 2 / c                                        # beam centre line over the valleys

    def y_at(x):                                                      # A at x = 0, B at x = span
        if x <= 0:
            return yv - x * t                                         # left wing rises to the tip
        if x <= ridge:
            return yv + x * t
        if x <= span:
            return yv + (span - x) * t
        return yv + (x - span) * t                                    # right wing rises to the tip

    nodes = {"A0": (0.0, base), "B0": (span, base), "TL": (-wing, y_at(-wing)), "A": (0.0, yv), "R": (ridge, y_at(ridge)),
             "B": (span, yv), "TR": (span + wing, y_at(span + wing))}
    ties = []
    if stiffener:
        ls = stiff_len
        e = (d + section(stiffener)["dims"][0]) / 2 / c
        for tag, x0 in (("A", 0.0), ("B", span)):
            nodes.update({f"S{tag}1": (x0 - ls, y_at(x0 - ls)), f"S{tag}2": (x0 + ls, y_at(x0 + ls)),
                          f"S{tag}1s": (x0 - ls, y_at(x0 - ls) - e), f"{tag}S": (x0, yv - e),
                          f"S{tag}2s": (x0 + ls, y_at(x0 + ls) - e)})
        members = {"PA": ("A0", "AS", "column"), "PB": ("B0", "BS", "column"),
                   "WL1": ("TL", "SA1", "beam"), "WL2": ("SA1", "A", "beam"),
                   "BM1": ("A", "SA2", "beam"), "BM2": ("SA2", "R", "beam"),
                   "BM3": ("R", "SB1", "beam"), "BM4": ("SB1", "B", "beam"),
                   "WR1": ("B", "SB2", "beam"), "WR2": ("SB2", "TR", "beam"),
                   "SAL": ("SA1s", "AS", "stiffener"), "SAR": ("AS", "SA2s", "stiffener"),
                   "SBL": ("SB1s", "BS", "stiffener"), "SBR": ("BS", "SB2s", "stiffener")}
        ties = [("WL2", "SAL"), ("BM1", "SAR"), ("BM4", "SBL"), ("WR1", "SBR")]
        secs = {"column": column, "beam": beam, "stiffener": stiffener}
    else:
        members = {"PA": ("A0", "A", "column"), "PB": ("B0", "B", "column"), "WL": ("TL", "A", "beam"),
                   "BM1": ("A", "R", "beam"), "BM2": ("R", "B", "beam"), "WR": ("B", "TR", "beam")}
        secs = {"column": column, "beam": beam}
    if sdl is None:
        area = run_length * (2 * wing + span) / c / 1e6               # canopy along the slope (W-201: 30,568 beam)
        items = dict(W_SDL)
        if purlins:
            items.pop("purlins C250x75x20x2.5, W-501")
            items = {purlins[0]: purlins[1], **items}
        sdl = {f"{k} {v:,.0f} kg": v * KG / area for k, v in items.items()}
        sdl["modules 735 W (engineer 01/12/2026)"] = 0.15
    w = {}
    if wind:
        from portal import wind as W
        v = W.gust_speed(province)
        q = W.qh_kpa(v)
        w = {"qhG_kpa": q * W.G, "qh_kpa": q, "V": v, "cases": W.free_roof_cases(),
             "basis": f"DPT 1311-50 {province}: {v:.1f} m/s gust; ASCE 7-16 27.3.2 qh {q:.3f} kPa, G {W.G}; "
                      f"wings Fig. 27.3-4, valley A - ridge - valley B Fig. 27.3-5 (monoslope CN, note 3); "
                      f"gamma 90 Fig. 27.3-7"}
    mid = "valley A - ridge - valley B (pitched, Fig. 27.3-5)"
    return FrameModel(
        title="RRACKS solar carport W version frame (drawing pack W Rev A)",
        nodes=nodes, members=members, sections=secs, supports={"A0": bases, "B0": bases}, spacing=spacing, sdl=sdl,
        source="RRACKS solar carport W version drawing pack Rev A (02-12-2026), W-201 / W-203 geometry",
        assumed=["walkway, gutter and purlin masses spread over the canopy (W-501)",
                 "wind exposure C, flat site (Kzt 1.0), rigid (G 0.85): site data TBC"],
        marks={"A": "post A (valley A)", "B": "post B (valley B)", "R": "ridge", "TL": "wing tip", "TR": "wing tip"},
        roof_groups=("beam", "built-up"),
        canopies=[(-wing, 0.0, "left wing (monoslope, Fig. 27.3-4)"), (0.0, span, mid),
                  (span, span + wing, "right wing (monoslope, Fig. 27.3-4)")],
        wind_split={mid: ridge}, wind=w, ties=ties)


def carport_bays(posts, ridges, column, column_edge, beam, beam_end=None, stiffener=None, stiff_len=1_500.0, *,
                 sdl, us=3_034.0, base=55.0, slope_deg=5.0, spacing=7_500.0, edge_base="fixed", edge_stiffener="face", end_bays=(), wind=True,
                 province="Chonburi", title="multi-bay carport frame", source=""):
    """a multi-bay carport frame: posts under the low edges and the valleys, a ridge in every bay, one slope
    (RRACKS Big Building pack Rev D, 02-12-2026: six posts A - F, spans 16.3 / 16.4 / 21.2 m).
    posts {name: x}, ridges [x] one per bay; column_edge for the first and last post; beam_end for the bays listed in
    end_bays (index, 0 = first). us = underside of the beam at the posts; base = underside of the post (top of base plate).
    stiffener: the second H bolted under the beam: both sides of the inner posts; at the edge posts the post runs up to the
    beam and the stiffener stops at its face (engineer's markup of the RPC pack Rev B, 01/12/2026), or with edge_stiffener
    "over" the stiffener runs over the edge post as over the inner ones (engineer 03/12/2026, Big Building).
    Wind: each bay a pitched free roof with its halves at the ridge (the engineer's method of 01/12/2026)."""
    from drafter.tis_sections import section
    th = math.radians(slope_deg)
    t, c = math.tan(th), math.cos(th)
    names, px = list(posts), list(posts.values())
    d0 = section(beam)["dims"][0]
    yv = us + d0 / 2 / c

    def y_at(x):
        for a, r, b in zip(px, ridges, px[1:]):
            if a - 1e-6 <= x <= b + 1e-6:
                return yv + ((x - a) if x <= r else (r - a) * (b - x) / (b - r)) * t
        raise ValueError(x)

    nodes, members, ties, extra = {}, {}, [], []
    for n, x in posts.items():
        nodes[f"{n}0"], nodes[n] = (x, base), (x, yv)
    for k, x in enumerate(ridges):
        nodes[f"R{k + 1}"] = (x, y_at(x))
    e = (d0 + section(stiffener)["dims"][0]) / 2 / c if stiffener else 0.0
    half = section(column_edge)["dims"][0] / 2

    def e_of(k):                                                      # the stiffener hangs under its own bay's beam
        bm = beam_end if beam_end and k in end_bays else beam
        return (section(bm)["dims"][0] + section(stiffener)["dims"][0]) / 2 / c
    for k, n in enumerate(names):
        edge = k in (0, len(names) - 1)
        top = n if not stiffener or (edge and edge_stiffener == "face") else f"{n}S"
        if top != n:
            nodes[top] = (posts[n], yv - e)
        members[f"P{n}"] = (f"{n}0", top, "column edge" if edge else "column")
    for k, (a, b) in enumerate(zip(names, names[1:])):
        g = "beam end" if k in end_bays and beam_end else "beam"
        xa, xb, r = posts[a], posts[b], f"R{k + 1}"
        if not stiffener:
            members[f"B{k + 1}a"], members[f"B{k + 1}b"] = (a, r, g), (r, b, g)
            continue
        for end, n, x, sgn in (("l", a, xa, 1), ("r", b, xb, -1)):
            xs = x + sgn * stiff_len
            on, below = f"S{k + 1}{end}", f"S{k + 1}{end}s"
            nodes[on], nodes[below] = (xs, y_at(xs)), (xs, y_at(xs) - e_of(k))
            first, start = n, f"{n}S"
            if n in (names[0], names[-1]) and edge_stiffener == "face":                            # edge post: stiffener stops at the post face
                xf = x + sgn * half
                first, start = f"{n}f", f"{n}e"
                nodes[first], nodes[start] = (xf, y_at(xf)), (xf, y_at(xf) - e_of(k))
                members[f"B{k + 1}{end}0"] = (n, first, g) if sgn > 0 else (first, n, g)
                extra.append((n, start, True))
            bm, st = f"B{k + 1}{end}1", f"T{k + 1}{end}"
            members[bm] = (first, on, g) if sgn > 0 else (on, first, g)
            members[st] = (start, below, "stiffener") if sgn > 0 else (below, start, "stiffener")
            ties.append((bm, st))
        members[f"B{k + 1}l2"], members[f"B{k + 1}r2"] = (f"S{k + 1}l", r, g), (r, f"S{k + 1}r", g)
    secs = {"column": column, "column edge": column_edge, "beam": beam}
    if beam_end and end_bays:
        secs["beam end"] = beam_end
    if stiffener:
        secs["stiffener"] = stiffener
    w = {}
    if wind:
        from portal import wind as W
        v = W.gust_speed(province)
        q = W.qh_kpa(v)
        w = {"qhG_kpa": q * W.G, "qh_kpa": q, "V": v, "cases": W.free_roof_cases(), "basis": ""}
    bays = [(a, b, f"bay {m}-{n}") for (m, a), (n, b) in zip(posts.items(), list(posts.items())[1:])]
    return FrameModel(
        title=title, nodes=nodes, members=members, sections=secs,
        supports={f"{n}0": (edge_base if n in (names[0], names[-1]) else "fixed") for n in names},
        spacing=spacing, sdl=sdl, source=source, marks={}, roof_groups=("beam", "beam end"), canopies=bays,
        wind_split={b[2]: r for b, r in zip(bays, ridges)}, wind=w, ties=ties, extra_links=extra)


def combinations(f: FrameModel):
    """MR B.E. 2566 cl. 7 strength combinations and the service cases, for the load cases the frame has"""
    strength = dict(STRENGTH)
    service = dict(SERVICE)
    for wc in f.wind.get("cases", {}):
        strength[f"U2 {wc}"] = {"D": 1.05, "L": 1.275, wc: 1.6}    # 0.75(1.4D + 1.7L) + 1.6W
        strength[f"U3 {wc}"] = {"D": 0.9, wc: 1.6}                 # 0.9D + 1.6W
        service[wc] = {wc: 1.0}
    return strength, service


def _segments(f, n_seg):
    """element list: (element, member, i, j) with intermediate nodes"""
    out, extra = [], {}
    for name, (i, j, _) in f.members.items():
        (x0, y0), (x1, y1) = f.nodes[i], f.nodes[j]
        prev = i
        for k in range(1, n_seg + 1):
            if k < n_seg:
                nn = f"{name}.{k}"
                extra[nn] = (x0 + (x1 - x0) * k / n_seg, y0 + (y1 - y0) * k / n_seg)
            else:
                nn = j
            out.append((f"{name}#{k}", name, prev, nn))
            prev = nn
    return out, extra


def _member_nodes(f, name, n_seg):
    """the end and element nodes of a member, i to j (names as _segments makes them)"""
    i, j, _ = f.members[name]
    return [i] + [f"{name}.{k}" for k in range(1, n_seg)] + [j]


def links(f, n_seg=8):
    """the rigid links of the ties as node pairs (for drawing and reports)"""
    out, done = [], set()
    for a, b in f.ties:
        for p, q in zip(_member_nodes(f, a, n_seg), _member_nodes(f, b, n_seg)):
            if frozenset((p, q)) not in done:
                done.add(frozenset((p, q)))
                out.append((p, q))
    return out


def node_xy(f, name, n_seg=8):
    """coordinates of an end or element node"""
    if name in f.nodes:
        return f.nodes[name]
    mem, k = name.rsplit(".", 1)
    (x0, y0), (x1, y1) = f.nodes[f.members[mem][0]], f.nodes[f.members[mem][1]]
    t = int(k) / n_seg
    return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)


def _wind_on_element(f, case, xa, xb):
    """CN pieces [(x_from, x_to, CN)] in plan over [xa, xb] for one wind case"""
    kind, data, _ = f.wind["cases"][case]
    out = []
    for c0, c1, cname in f.canopies:
        lo, hi = max(xa, c0), min(xb, c1)
        if hi <= lo:
            continue
        if kind == "uniform":
            out.append((lo, hi, data))
            continue
        mid = f.wind_split.get(cname, (c0 + c1) / 2)
        for p0, p1, cn in ((c0, mid, data[0]), (mid, c1, data[1])):
            a, b = max(lo, p0), min(hi, p1)
            if b > a:
                out.append((a, b, cn))
    return out


def build(f: FrameModel, n_seg=8, stiffness=1.0):
    """PyNite model; stiffness scales E (0.8 for the AISC direct analysis method)"""
    m = FEModel3D()
    segs, extra = _segments(f, n_seg)
    for n, (x, y) in {**f.nodes, **extra}.items():
        m.add_node(n, x, y, 0.0)
    m.add_material("steel", E * stiffness, G * stiffness, NU, GAMMA)
    for grp in set(g for _, _, g in f.members.values()):
        p = f.section(grp)
        m.add_section(grp, p["area_cm2"] * 1e2, p["Iy_cm4"] * 1e4, p["Ix_cm4"] * 1e4, p["J_cm4"] * 1e4)
    for el, mem, i, j in segs:
        m.add_member(el, i, j, "steel", f.members[mem][2])
    if f.ties or f.extra_links:
        # rigid links (massless), sized relative to the members they join: A = 10 x, I = 200 x the larger tied
        # member's (01/12/2026, carport D + L / U1 with HM440: I 54 x -> 180 x changed the moment at post A by 0.4 %;
        # fixed values far above that, e.g. I 1e11 with an H 300x150, trip PyNite's singularity check).
        # Without ties, the extra links are sized on the members meeting their nodes (10/12/2026: before, a frame
        # without ties lost its extra links, i.e. the post there was left unconnected).
        if f.ties:
            tied = [f.section(f.members[x][2]) for pair in f.ties for x in pair]
        else:
            ends = {n for e in f.extra_links for n in e[:2]}
            tied = [f.section(g) for i, j, g in f.members.values() if i in ends or j in ends]
        a_l = 10 * max(p["area_cm2"] * 1e2 for p in tied)
        i_l = 200 * max(p["Ix_cm4"] * 1e4 for p in tied)
        m.add_material("rigid", E, G, NU, 0.0)
        m.add_section("rigid link", a_l, i_l, i_l, i_l / 10)
        done = set()
        for a, b in f.ties:
            for p, q in zip(_member_nodes(f, a, n_seg), _member_nodes(f, b, n_seg)):
                if frozenset((p, q)) not in done:
                    done.add(frozenset((p, q)))
                    m.add_member(f"LK{len(done)}", p, q, "rigid", "rigid link")
        for k, (p, q, pin_j) in enumerate(f.extra_links, 1):
            m.add_member(f"LX{k}", p, q, "rigid", "rigid link")
            if pin_j:
                m.def_releases(f"LX{k}", Rzj=True)
    for n in {**f.nodes, **extra}:
        sup = f.supports.get(n)
        m.def_support(n, support_DX=bool(sup), support_DY=bool(sup), support_DZ=True, support_RX=True, support_RY=True,
                      support_RZ=sup == "fixed")
    m.add_member_self_weight("FY", -1.0, case="D")                    # all elements, once
    w_sdl = f.sdl_kpa * 1e-3 * f.spacing                               # N/mm along the rafter
    for el, mem, i, j in segs:
        if f.members[mem][2] not in f.roof_groups:
            continue
        x0, y0 = m.nodes[i].X, m.nodes[i].Y
        x1, y1 = m.nodes[j].X, m.nodes[j].Y
        ln = math.hypot(x1 - x0, y1 - y0)
        cos = abs(x1 - x0) / ln
        m.add_member_dist_load(el, "FY", -w_sdl, -w_sdl, case="D")
        w_ll = f.ll_kpa * 1e-3 * f.spacing * cos                       # plan load per rafter length
        m.add_member_dist_load(el, "FY", -w_ll, -w_ll, case="L")
        for wc in f.wind.get("cases", {}):
            xa, xb = sorted((x0, x1))
            for a, b, cn in _wind_on_element(f, wc, xa, xb):
                # local x along the element from node i; elements run left to right (x1 > x0)
                la, lb = (a - x0) / (x1 - x0) * ln, (b - x0) / (x1 - x0) * ln
                w = -cn * f.wind["qhG_kpa"] * 1e-3 * f.spacing           # N/mm normal; + CN = toward the top surface
                m.add_member_dist_load(el, "Fy", w, w, min(la, lb), max(la, lb), case=wc)
    strength, service = combinations(f)
    for name, fac in {**service, **strength}.items():
        m.add_load_combo(name, fac)
    return m, segs


def analyse(f: FrameModel, n_seg=8, n_points=11):
    """linear first-order analysis; per combination: member diagrams along each physical member (x mm from its i
    node, M kN.m, V kN, N kN, local deflection mm, global displacement gx / gy mm), node displacements (mm), support
    reactions (kN, kN.m)"""
    m, segs = build(f, n_seg)
    m.analyze_linear(check_statics=False, sparse=False)   # dense: rigid links make the sparse solve fail
                                                           # PyNite's residual check (01/12/2026)
    out = {}
    for combo in m.load_combos:
        mem = {name: dict(x=[], M=[], V=[], N=[], d=[]) for name in f.members}
        off = {name: 0.0 for name in f.members}
        for el, name, i, j in segs:
            mb = m.members[el]
            xs, mz = mb.moment_array("Mz", n_points, combo)
            _, fy = mb.shear_array("Fy", n_points, combo)
            _, dy = mb.deflection_array("dy", n_points, combo)
            r = mem[name]
            start = 1 if r["x"] else 0                                 # shared node with the previous element
            r["x"] += [off[name] + float(x) for x in xs[start:]]
            r["M"] += [float(v) / 1e6 for v in mz[start:]]
            r["V"] += [float(v) / 1e3 for v in fy[start:]]
            r["N"] += [float(mb.axial(x, combo)) / 1e3 for x in xs[start:]]
            r["d"] += [float(v) for v in dy[start:]]
            off[name] += float(mb.L())
        nodes = {n: (float(m.nodes[n].DX[combo]), float(m.nodes[n].DY[combo])) for n in f.nodes}
        for name, (i, j, _) in f.members.items():
            r = mem[name]
            r["L"] = off[name]
            # global displacement along the member: axial interpolated between the end nodes + local deflection
            (x0, y0), (x1, y1) = f.nodes[i], f.nodes[j]
            ln = math.hypot(x1 - x0, y1 - y0)
            d = ((x1 - x0) / ln, (y1 - y0) / ln)
            nrm = (-d[1], d[0])
            ui = nodes[i][0] * d[0] + nodes[i][1] * d[1]
            uj = nodes[j][0] * d[0] + nodes[j][1] * d[1]
            ux = [ui + (uj - ui) * x / r["L"] for x in r["x"]]
            r["gx"] = [a * d[0] + b * nrm[0] for a, b in zip(ux, r["d"])]
            r["gy"] = [a * d[1] + b * nrm[1] for a, b in zip(ux, r["d"])]
        reac = {n: (float(m.nodes[n].RxnFX[combo]) / 1e3, float(m.nodes[n].RxnFY[combo]) / 1e3,
                    float(m.nodes[n].RxnMZ[combo]) / 1e6) for n in f.supports}
        # rigid links: force across the contact plane at each link (the bolt row there): shear along the beam and
        # the normal force (+ compression, i.e. bearing; - tension, i.e. the bolts pull)
        lk = []
        for k, (p, q) in enumerate(links(f, n_seg), 1):
            mb = m.members[f"LK{k}"]
            lk.append(dict(nodes=(p, q), x=node_xy(f, p, n_seg)[0], shear=float(mb.shear("Fy", 0, combo)) / 1e3,
                           normal=float(mb.axial(0, combo)) / 1e3))
        out[combo] = dict(members=mem, nodes=nodes, reactions=reac, links=lk)
    loads = dict(w_sdl=f.sdl_kpa * f.spacing / 1e3, w_ll_plan=f.ll_kpa * f.spacing / 1e3,
                 sw={g: f.section(g)["area_cm2"] * 1e-4 * 77.0 for g in f.sections})
    return dict(frame=f, combos=out, loads=loads)
