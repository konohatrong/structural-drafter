"""
portal.sections: member sections of the frame model - a TIS / JIS rolled H by name, or a built-up section of two H
shapes stacked flange to flange (engineer's markup of proposal A1, 01/12/2026: "approx. L/8 region we use compose
section between 2 H shape shear transfer by snug tight bolt along connecting plan / one beam will go along span /
another will stiffen where high -ve moment around support").

A section is a dict: name, area_cm2, Ix_cm4 (strong axis, in the frame plane), Iy_cm4, J_cm4, mass_kg_m, parts
(list of (TIS name, offset_mm of the part centroid from the section's reference axis, down negative)).
The reference axis of a built-up section is the centroid of the TOP (main) beam: the frame work line stays on the
main beam; the composite centroid lies e_mm below it (reported, not modelled as an offset in model A2).
Full composite action (plane sections) is assumed, as the engineer's markup says; the snug-tight bolts must carry
the shear flow V Q / I without the slip that would break it (bolt design: next step).
"""
from drafter.tis_sections import properties, section


def rolled(name):
    p = properties(name)
    return {"name": name, "area_cm2": p["area_cm2"], "Ix_cm4": p["Ix_cm4"], "Iy_cm4": p["Iy_cm4"],
            "J_cm4": p["J_cm4"], "mass_kg_m": p["mass_kg_m"], "parts": [(name, 0.0)], "e_mm": 0.0,
            "depth_mm": section(name)["dims"][0]}


def stacked(top, bottom):
    """two rolled H stacked: bottom flange of `top` on the top flange of `bottom`, fully composite"""
    pt, pb = properties(top), properties(bottom)
    dt, db = section(top)["dims"][0], section(bottom)["dims"][0]
    yt, yb = 0.0, -(dt + db) / 2 / 10                                 # cm, from the top beam centroid
    a = pt["area_cm2"] + pb["area_cm2"]
    yc = (pt["area_cm2"] * yt + pb["area_cm2"] * yb) / a
    ix = pt["Ix_cm4"] + pt["area_cm2"] * (yt - yc) ** 2 + pb["Ix_cm4"] + pb["area_cm2"] * (yb - yc) ** 2
    return {"name": f"{top} + {bottom}", "area_cm2": a, "Ix_cm4": ix, "Iy_cm4": pt["Iy_cm4"] + pb["Iy_cm4"],
            "J_cm4": pt["J_cm4"] + pb["J_cm4"], "mass_kg_m": pt["mass_kg_m"] + pb["mass_kg_m"],
            "parts": [(top, 0.0), (bottom, yb * 10)], "e_mm": yc * 10, "depth_mm": dt + db,
            "ybar_top_mm": yc * 10}


def get(sec):
    """a section dict from a name or a dict"""
    return sec if isinstance(sec, dict) else rolled(sec)
