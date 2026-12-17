"""
portal.design: AISC 360-16 LRFD member checks on the frame model (demand / capacity ratio per element) and the
search for the lightest main rafter, stiffener and stiffener length (user, 2026-12-01: "optimize stiffener length and
stiffener size and main runner rafter / add page showing DCR these member").

Strength analysis (AISC direct analysis method, C2)
    stiffness 0.8 EI / 0.8 EA (tau_b = 1, checked: Pr / Py <= 0.5 reported), notional loads 0.002 x factored gravity
    at the roof level (posts' tops), both directions, in the gravity-only combination U1 (C2.2b(4): wind cases need
    none while the second-order amplification <= 1.7); second order by PyNite P-Delta (8 elements per member also
    carry P-delta). The search screens candidates with the first-order version of the same model; the chosen set is
    verified with the second-order analysis.
Member checks per element (portal.aisc: phi of MR B.E. 2566 cl. 8)
    beam (main rafter): H1-1 with N (Lcx = beam length between posts or the cantilever, Lcy = fly-brace spacing) and
        M (Lb = purlin spacing when the top flange is in compression, fly-brace spacing when the bottom flange is),
        Cb = 1.0 (conservative); shear G2.1
    stiffener: H1-1 with its own N and M from the linked model; in plane braced by the links (Lcx = link pitch),
        out of plane at the fly braces (Lcy = Lb = fly-brace spacing; fly braces to reach the stiffener's flange)
    post: H1-1, Lcx = post length (K = 1, direct analysis), Lcy = K_post_y x length (cantilever out of plane unless
        longitudinal bracing: D-5), Lb = post length, Cb from F1-1 with the moments along the post (01/12/2026)
Service checks: MOI notification B.E. 2567 cl. 8 Table 1 (roof without ceiling, proposed D-6): span between the posts
    L/180 (L, W), L/120 (D + L) relative to the post tops; cantilever tip with L = 2 x length.
"""
from dataclasses import dataclass, field
import math

from portal import frame as F
from portal.aisc import HSection, cb_factor, interaction


@dataclass
class Restraints:
    """bracing assumed for the checks (proposal A2 / A3, decision D-5 open)"""
    purlin: float = 1_200.0            # mm, top flange of the rafter (S-102)
    fly: float = 2_400.0               # mm, fly braces at every 2nd purlin (bottom flange, and the stiffener)
    k_post_y: float = 2.1              # post out of plane: cantilever from the fixed base (no longitudinal bracing)
    stiffener: float = None            # mm, out-of-plane bracing of the stiffener (fly braces in the stiffened zone);
                                       # None = the general fly-brace spacing


def build_strength(f, n_seg=8, stiffness=0.8):
    """the strength model: reduced stiffness, notional loads in U1 (+ and -), all MR B.E. 2566 combinations"""
    m, segs = F.build(f, n_seg, stiffness=stiffness)
    # totals of D and L gravity (kN) from a quick first-order solve would cost an analysis; use the loads directly
    from portal.frame import GAMMA
    d_tot = l_tot = 0.0
    for el, mem, i, j in segs:
        g = f.members[mem][2]
        x0, y0 = m.nodes[i].X, m.nodes[i].Y
        x1, y1 = m.nodes[j].X, m.nodes[j].Y
        ln = math.hypot(x1 - x0, y1 - y0)
        d_tot += f.section(g)["area_cm2"] * 1e2 * GAMMA * ln
        if g in f.roof_groups:
            d_tot += f.sdl_kpa * 1e-3 * f.spacing * ln
            l_tot += f.ll_kpa * 1e-3 * f.spacing * abs(x1 - x0)
    tops = [j for i, j, g in f.members.values() if g.startswith("column")]
    for n in tops:
        m.add_node_load(n, "FX", 0.002 * d_tot / len(tops), case="ND")
        m.add_node_load(n, "FX", 0.002 * l_tot / len(tops), case="NL")
    strength, _ = F.combinations(f)
    for name in list(m.load_combos):
        if name not in strength:
            del m.load_combos[name]
    u1 = next(iter(F.STRENGTH))
    fac = dict(strength[u1])
    del m.load_combos[u1]
    m.add_load_combo(u1 + " +N", {**fac, "ND": fac["D"], "NL": fac["L"]})
    m.add_load_combo(u1 + " -N", {**fac, "ND": -fac["D"], "NL": -fac["L"]})
    return m, segs, dict(D=d_tot / 1e3, L=l_tot / 1e3)


def element_forces(m, segs):
    """per element and combination: N (+ compression) and M (+ = tension on the member's top / left face, the sign
    of portal.show) at both ends, |V| max (kN, kN.m)"""
    # from the local end-force vector (one call per element and combination): checked against PyNite's axial() /
    # moment() / shear() on 01/12/2026: N_i = Fx_i, N_j = -Fx_j, M_i = Mz_i, M_j = -Mz_j
    out = {}
    for combo in m.load_combos:
        rows = []
        for el, mem, i, j in segs:
            fv = m.members[el].f(combo).flatten()
            rows.append(dict(el=el, member=mem, N=(fv[0] / 1e3, -fv[6] / 1e3), M=(fv[5] / 1e6, -fv[11] / 1e6),
                             V=max(abs(fv[1]), abs(fv[7])) / 1e3))
        out[combo] = rows
    return out


def post_lines(f):
    """x of the posts, left to right"""
    return sorted({round(f.nodes[j][0], 3) for i, j, g in f.members.values() if g.startswith("column")})


def _lengths(f):
    """in-plane buckling lengths: the posts, and the beam pieces (the bay between adjacent posts, or the cantilever);
    any number of posts (03/12/2026: Big Building, six posts; two-post frames as before)"""
    xp = post_lines(f)
    cos = math.cos(math.radians(5))
    lo, hi = min(p[0] for p in f.nodes.values()), max(p[0] for p in f.nodes.values())
    out = {}
    for name, (i, j, g) in f.members.items():
        L = math.dist(f.nodes[i], f.nodes[j])
        if g in f.roof_groups:
            x0, x1 = sorted((f.nodes[i][0], f.nodes[j][0]))
            if x1 <= xp[0] + 1:
                L = (xp[0] - lo) / cos
            elif x0 >= xp[-1] - 1:
                L = (hi - xp[-1]) / cos
            else:
                L = next((b - a) / cos for a, b in zip(xp, xp[1:]) if x0 >= a - 1 and x1 <= b + 1)
        out[name] = L
    return out


def check(f, forces, rs=Restraints(), n_seg=8, grade="SS400"):
    """DCR per element (max over the combinations): list of dicts member, el, group, section, dcr, check, combo,
    N, M, detail"""
    from portal.aisc import GRADES
    from drafter.tis_sections import section as _sec

    def _h(n):                                                     # grade: portal.aisc.GRADES, Fy by thickness
        d = _sec(n)["dims"]
        return HSection(n, fy=GRADES[grade](max(d[2], d[3])))
    secs = {g: _h(F.S.get(f.sections[g])["name"]) for g in f.sections if not isinstance(f.sections[g], dict)}
    lcx = _lengths(f)
    pitch = {}
    for a, b in f.ties:
        pitch[b] = math.dist(f.nodes[f.members[b][0]], f.nodes[f.members[b][1]]) / n_seg
    res = []
    by_el = {}
    for combo, rows in forces.items():
        for r in rows:
            by_el.setdefault(r["el"], []).append((combo, r))
    # posts: one unbraced segment base to top; Cb from AISC F1-1 (Rm = 1) with the moments along the post per
    # combination (01/12/2026: double curvature gives Cb ~ 2.2). Rafter and stiffener segments keep Cb = 1.0.
    cb_post = {}
    for combo, rows in forces.items():
        by_mem = {}
        for r in rows:
            if f.members[r["member"]][2].startswith("column"):
                by_mem.setdefault(r["member"], []).append(r)
        for mem, rr in by_mem.items():
            rr.sort(key=lambda r: int(r["el"].split("#")[1]))
            ms = [rr[0]["M"][0]] + [r["M"][1] for r in rr]
            n = len(ms) - 1

            def at(t):
                x = t * n
                k = min(int(x), n - 1)
                return ms[k] + (ms[k + 1] - ms[k]) * (x - k)
            cb_post[(mem, combo)] = cb_factor(max(abs(v) for v in ms), abs(at(0.25)), abs(at(0.5)), abs(at(0.75)))
    cache = {}
    for el, items in by_el.items():
        mem = items[0][1]["member"]
        g = f.members[mem][2]
        s = secs[g]
        if g.startswith("column"):
            Lx, Ly = lcx[mem], rs.k_post_y * lcx[mem]
        elif g.startswith("stiffener"):
            Lx, Ly = pitch.get(mem, rs.fly), rs.stiffener or rs.fly
        else:
            Lx, Ly = lcx[mem], rs.fly
        key = (s.name, round(Lx), round(Ly))
        if key not in cache:
            cache[key] = s.phi_pn(Lx, Ly)[0] / 1e3
        ppn = cache[key]
        ppt = s.phi_pt() / 1e3
        pvn = s.phi_vn() / 1e3
        worst = None
        for combo, r in items:
            for k in (0, 1):
                N, M = r["N"][k], r["M"][k]
                cb = 1.0
                if g.startswith("column"):
                    lb = lcx[mem]
                    cb = cb_post.get((mem, combo), 1.0)
                elif g.startswith("stiffener"):
                    lb = rs.stiffener or rs.fly
                else:
                    lb = rs.fly if M > 0 else rs.purlin                 # + M: bottom flange in compression
                mk = (s.name, round(lb), round(cb, 3))
                if mk not in cache:
                    cache[mk] = s.phi_mn(lb, cb)[0] / 1e6
                pmn = cache[mk]
                dcr = interaction(N, ppn, abs(M), pmn, ppt)
                cand = (dcr, "H1-1 (N + M)" + (f", Cb {cb:.2f}" if cb != 1.0 else ""), combo, N, M, lb)
                if worst is None or cand[0] > worst[0]:
                    worst = cand
            dv = r["V"] / pvn
            if dv > worst[0]:
                worst = (dv, "G2 shear", combo, r["N"][0], r["V"], None)
        res.append(dict(el=el, member=mem, group=g, section=s.name, dcr=worst[0], check=worst[1], combo=worst[2],
                        N=worst[3], M=worst[4], Lb=worst[5], phiPn=ppn, x_frac=int(el.split("#")[1])))
    return res


def service(f, n_seg=8):
    """MOI deflection checks from the first-order full-stiffness model: list of (case, where, defl, limit, ratio)"""
    m, segs = F.build(f, n_seg)
    _, service_combos = F.combinations(f)
    for name in list(m.load_combos):
        if name not in service_combos:
            del m.load_combos[name]
    m.analyze_linear(check_statics=False, sparse=False)
    # roof members' element-node displacements stand in for the deflected shape (elements <= 1/8 member)
    nodes_of = {name: F._member_nodes(f, name, n_seg) for name in f.members}
    res = {"combos": {}}
    for cb in m.load_combos:
        mem = {}
        for name, nl in nodes_of.items():
            L = math.dist(f.nodes[f.members[name][0]], f.nodes[f.members[name][1]])
            mem[name] = dict(x=[L * k / n_seg for k in range(n_seg + 1)], L=L,
                             gy=[float(m.nodes[n].DY[cb]) for n in nl])
        res["combos"][cb] = dict(members=mem, nodes={n: (float(m.nodes[n].DX[cb]), float(m.nodes[n].DY[cb]))
                                                     for n in f.nodes})
    xp = post_lines(f)
    top = {x: next(j for i, j, g in f.members.values() if g.startswith("column") and abs(f.nodes[j][0] - x) < 1)
           for x in xp}
    # cantilever tips: only real ones (> 1 m beyond the post); a short beam end past a post stays out of the check
    tips = []
    for tip, x in ((min(f.nodes, key=lambda n: f.nodes[n][0]), xp[0]), (max(f.nodes, key=lambda n: f.nodes[n][0]), xp[-1])):
        if abs(f.nodes[tip][0] - x) > 1_000.0:
            tips.append((tip, 2 * abs(f.nodes[tip][0] - x)))
    out = []
    for label, combos, lim in (("L", ["L"], 180), ("D + L", ["D + L"], 120), ("W", list(f.wind.get("cases", {})), 180)):
        ws, wt = (0.0, 0.0, 1.0, ""), (0.0, 0.0, 1.0, "")              # ratio, deflection, limit, combination
        for cb in combos:
            c = res["combos"][cb]
            for name, (i, j, g) in f.members.items():
                if g not in f.roof_groups:
                    continue
                (x0, _), (x1, _) = f.nodes[i], f.nodes[j]
                bay = next(((a, b) for a, b in zip(xp, xp[1:]) if min(x0, x1) >= a - 1 and max(x0, x1) <= b + 1), None)
                if bay is None:
                    continue
                ya, yb = c["nodes"][top[bay[0]]][1], c["nodes"][top[bay[1]]][1]
                m_ = c["members"][name]
                for x, gy in zip(m_["x"], m_["gy"]):
                    px = x0 + (x1 - x0) * x / m_["L"]
                    d = abs(gy - (ya + (yb - ya) * (px - bay[0]) / (bay[1] - bay[0])))
                    limit = (bay[1] - bay[0]) / lim
                    ws = max(ws, (d / limit, d, limit, cb))
            for tn, tl in tips:
                d = abs(c["nodes"][tn][1])
                wt = max(wt, (d / (tl / lim), d, tl / lim, cb))
        rows = [("span between the posts", ws)] + ([("cantilever tip", wt)] if tips else [])
        for where, (ratio, d, limit, cb) in rows:
            out.append((label + (f" ({cb})" if label == "W" else ""), where, d, limit, ratio))
    return out, res


def evaluate(f, rs=Restraints(), second_order=False, n_seg=8, grade="SS400"):
    """strength DCRs (max per element) and service ratios of a frame"""
    m, segs, tot = build_strength(f, n_seg)
    if second_order:
        m.analyze_PDelta(check_stability=False, sparse=False)
    else:
        m.analyze_linear(check_statics=False, sparse=False)
    forces = element_forces(m, segs)
    dcr = check(f, forces, rs, n_seg, grade)
    srv, res = service(f, n_seg)
    return dict(dcr=dcr, service=srv, forces=forces, totals=tot, model=m, segs=segs, res=res)


def governing(ev):
    """max DCR per member group and the max service ratio"""
    g = {}
    for r in ev["dcr"]:
        if r["dcr"] > g.get(r["group"], (0,))[0]:
            g[r["group"]] = (r["dcr"], r)
    return g, max(s[4] for s in ev["service"])


def candidates(kind="H", d_min=0.0, d_max=1e9, bf_max=1e9):
    """TIS / JIS rolled H names by mass, within depth / flange limits"""
    from drafter.tis_sections import catalogue
    out = [s for s in catalogue().values() if s["kind"] == kind and d_min <= s["dims"][0] <= d_max
           and s["dims"][1] <= bf_max]
    return [s["name"] for s in sorted(out, key=lambda s: s["mass_kg_m"])]


def optimize(make, beams, stiffeners, lengths, rs=Restraints(), log=print, limit=1.0, grade="SS400"):
    """lightest (beam, stiffener, length) by steel mass per frame (beam + stiffeners; posts as given) with every
    element DCR <= limit and every service ratio <= limit (first-order screen).
    make(beam, stiffener, length) -> FrameModel (stiffener None = no stiffener).
    A beam is dropped when it fails away from the stiffened zones (no stiffener can help there); a stiffener that
    fails moves to the next heavier one; the beam failing next to a zone end moves to the next longer zone."""
    from drafter.tis_sections import section
    best, tried = None, []

    def run(beam, stf, ls):
        f = make(beam, stf, ls)
        ev = evaluate(f, rs, grade=grade)
        g, sv = governing(ev)
        mass = frame_mass(f)
        tot = mass.get("beam", 0) + mass.get("stiffener", 0)
        ok = all(d <= limit for d, _ in g.values()) and sv <= limit
        rec = dict(beam=beam, stiffener=stf, length=ls, mass=tot, ok=ok, service=sv,
                   dcr={k: (round(d, 3), r["member"], r["el"], r["check"], r["combo"]) for k, (d, r) in g.items()})
        tried.append(rec)
        log(f"{'PASS' if ok else 'fail'} {beam:18s} {str(stf):18s} L {ls:5.0f}  {tot:7.1f} kg  "
            + "  ".join(f"{k} {d:.2f}" for k, (d, *_ ) in rec["dcr"].items()) + f"  defl {sv:.2f}")
        return rec, ev, f

    for beam in beams:
        bm = section(beam)
        if best and frame_mass(make(beam, None, 0)).get("beam", 0) >= best["mass"]:
            log(f"stop: {beam} alone is heavier than the best ({best['mass']:.1f} kg)")
            break
        rec, ev, f = run(beam, None, 0)
        if rec["ok"]:
            if not best or rec["mass"] < best["mass"]:
                best = rec
            continue
        # upper bound: the longest zone with the heaviest stiffener that fits; if the beam (or a post, or the
        # deflection) still fails, no stiffener can save this beam
        # 2 mm tolerance: H 346x174 takes an H 175x175 (03/12/2026: the exact limit had dropped it from the W search)
        fits = [s for s in stiffeners if section(s)["dims"][1] <= bm["dims"][1] + 2]
        if not fits:
            continue
        rec, ev, f = run(beam, fits[-1], lengths[-1])
        g_ub = {k: v[0] for k, v in rec["dcr"].items()}
        if g_ub.get("beam", 0) > limit or g_ub.get("column", 0) > limit or rec["service"] > limit:
            log(f"drop {beam}: fails even with {fits[-1]} over {lengths[-1]:g} (beam / post / deflection)")
            continue
        if not rec["ok"]:
            log(f"drop {beam}: the heaviest stiffener {fits[-1]} itself fails")
            continue
        if not best or rec["mass"] < best["mass"]:
            best = rec
        for ls in lengths:
            moved = False
            for stf in fits:
                if stf == fits[-1] and ls == lengths[-1]:
                    continue                                          # the upper bound, already run
                fm = frame_mass(make(beam, stf, ls))
                if best and fm.get("beam", 0) + fm.get("stiffener", 0) >= best["mass"]:
                    break
                rec, ev, f = run(beam, stf, ls)
                if rec["ok"]:
                    best = rec
                    moved = True
                    break
                worst = max(ev["dcr"], key=lambda r: r["dcr"])
                if worst["group"] != "stiffener" and worst["dcr"] > limit:
                    break                                             # the beam / post governs: a longer zone
            if moved:
                break
    return best, tried


def frame_mass(f):
    """kg of one frame by member group"""
    out = {}
    for name, (i, j, g) in f.members.items():
        out[g] = out.get(g, 0.0) + F.S.get(f.sections[g])["mass_kg_m"] * math.dist(f.nodes[i], f.nodes[j]) / 1e3
    return out
