"""
portal.wind: wind on an open free-roof canopy (carport, solar canopy) by the engineer's method (markup of the RPC
proposal A1, 01/12/2026): "use V50 for Chonburi provinces then multiply by 1.52 convert to gust wind speed then use
GCp from ASCE 7".

1. DPT 1311-50 Appendix A (p. 50, Table A-1 p. 52): reference wind speed V50 (50-year, mean hourly, 10 m, open
   terrain) and typhoon factor TF by province group; Chonburi = group 1: V50 25 m/s, TF 1.0.
2. 3-second gust: V = 1.52 x TF x V50 (engineer's factor) -> 38.0 m/s for group 1.
3. ASCE 7-16 Section 27.3.2 (open buildings, free roofs): p = qh G CN, qh = 0.613 Kz Kzt Kd Ke V^2 (N/m2, eq. 26.10-1),
   G = 0.85 (rigid, 26.11.1), CN from Figs. 27.3-4 (monoslope), 27.3-6 (troughed: theta < 7.5 deg uses the monoslope
   values), 27.3-7 (gamma = 90 deg, along the ridge).
   The 50-year gust with MR B.E. 2566's 1.6 W pairs as in ASCE 7-05 (50-year wind, 1.6 W).
"""
DPT_GROUPS = {"1": (25.0, 1.0), "2": (27.0, 1.0), "3": (29.0, 1.0), "4A": (25.0, 1.2), "4B": (25.0, 1.08)}
PROVINCE_GROUP = {"Chonburi": "1"}                                    # DPT 1311-50 Table A-1 (eastern region)
GUST_FACTOR = 1.52                                                    # engineer, 01/12/2026

# ASCE 7-16 Fig. 27.3-4, theta = 0 deg row (theta < 7.5 deg, note 3), gamma = 0 and 180 deg: (CNW, CNL)
CN_MONO_0 = {("clear", "A"): (1.2, 0.3), ("clear", "B"): (-1.1, -0.1),
             ("obstructed", "A"): (-0.5, -1.2), ("obstructed", "B"): (-1.1, -0.6)}
# ASCE 7-16 Fig. 27.3-7, gamma = 90 deg, all shapes theta < 45 deg: CN by distance from the windward edge
CN_90 = {"<h": {("clear", "A"): -0.8, ("clear", "B"): 0.8, ("obstructed", "A"): -1.2, ("obstructed", "B"): 0.5},
         "h-2h": {("clear", "A"): -0.6, ("clear", "B"): 0.5, ("obstructed", "A"): -0.9, ("obstructed", "B"): 0.5},
         ">2h": {("clear", "A"): -0.3, ("clear", "B"): 0.3, ("obstructed", "A"): -0.6, ("obstructed", "B"): 0.3}}

KZ_C_LOW = 0.85      # ASCE 7-16 Table 26.10-1, exposure C, z <= 4.6 m (15 ft)
KD = 0.85            # Table 26.6-1, MWFRS
KE = 1.0             # Table 26.9-1, at sea level
KZT = 1.0            # flat site (26.8)
G = 0.85             # 26.11.1 rigid


def gust_speed(province="Chonburi"):
    v50, tf = DPT_GROUPS[PROVINCE_GROUP[province]]
    return GUST_FACTOR * tf * v50


EXPOSURE = None      # None = ASCE 7-16 Kz, exposure C (default); ("DPT", "A" | "B", z_m) = DPT 1311-50 Ce in its place (opt-in)


def ce_dpt(z, terrain):
    """DPT 1311-50 2.4.1 (simple method) exposure factor: terrain A Ce = (z/10)^0.2 >= 0.9 (eq. 2-5); B Ce = 0.7 (z/12)^0.3 >= 0.7 (eq. 2-6)"""
    if terrain == "A":
        return max(0.9, (z / 10.0) ** 0.2)
    if terrain == "B":
        return max(0.7, 0.7 * (z / 12.0) ** 0.3)
    raise ValueError(f"DPT 1311-50 simple method has terrain A or B, not {terrain!r}")


def use_dpt_ce(terrain, z=6.0):
    """opt in: qh with the DPT 1311-50 exposure factor Ce of the terrain at height z (m) instead of ASCE Kz (engineer's choice per project)"""
    global EXPOSURE
    EXPOSURE = ("DPT", terrain, z)


def exposure_factor():
    """(value, description) of the exposure factor qh_kpa uses by default"""
    if EXPOSURE is None:
        return KZ_C_LOW, f"Kz {KZ_C_LOW} (ASCE 7-16 Table 26.10-1, exposure C, z <= 4.6 m)"
    _, terrain, z = EXPOSURE
    ce = ce_dpt(z, terrain)
    return ce, f"Ce {ce:.2f} (DPT 1311-50 2.4.1, terrain {terrain}, z {z:g} m)"


def qh_kpa(v, kz=None, kzt=KZT, kd=KD, ke=KE):
    """ASCE 7-16 eq. 26.10-1 form; kz None = the exposure factor in force (Kz exposure C, or DPT Ce if opted in)"""
    if kz is None:
        kz = exposure_factor()[0]
    return 0.613 * kz * kzt * kd * ke * v * v / 1e3


def free_roof_cases(flows=("clear", "obstructed"), zone_90="h-2h"):
    """wind cases for a frame across several canopies: name -> (kind, data)
       kind "halves": per canopy (CN on the left half, CN on the right half) for wind along the frame (gamma 0 / 180)
       kind "uniform": one CN over the roof (gamma 90, along the carport, at the typical frame's distance zone)
    Positive CN acts toward the top surface (down on the roof)."""
    out = {}
    for flow in flows:
        for case in ("A", "B"):
            cnw, cnl = CN_MONO_0[(flow, case)]
            tag = flow[0].upper() + case
            out[f"W0-{tag}"] = ("halves", (cnw, cnl), f"gamma 0 (from the left), {flow} flow, case {case}")
            out[f"W180-{tag}"] = ("halves", (cnl, cnw), f"gamma 180 (from the right), {flow} flow, case {case}")
            out[f"W90-{tag}"] = ("uniform", CN_90[zone_90][(flow, case)],
                                 f"gamma 90 (along the carport, zone {zone_90}), {flow} flow, case {case}")
    return out
