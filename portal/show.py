"""
portal.show: one page of a frame's analytical model - the model, the load cases, the bending moment of the strength
combination and the deflected shape under service loads - for the engineer to look at (user, 2026-12-01: "make
anylytical model show me").

    python -m portal.show [carport|gable] [out.png]          # default carport, portal/out/<name>_model.png
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Poly, Rectangle

from portal.frame import analyse, carport, gable, STRENGTH

INK, GREY, COL, RAF, MOM, DEF, LIVE = "#1f2328", "#8c959f", "#0b6bcb", "#c4570c", "#b3261e", "#2b8a3e", "#6639ba"
STF = "#8a3ffc"                                                       # stiffener (built-up zones)


def _dir(p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    return dx / L, dy / L


def _bounds(f):
    xs = [p[0] / 1e3 for p in f.nodes.values()]
    ys = [p[1] / 1e3 for p in f.nodes.values()]
    return min(xs), max(xs), min(ys), max(ys)


def _base(ax, f, title):
    x0, x1, y0, y1 = _bounds(f)
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold", color=INK)
    ax.set_aspect("equal")
    w = x1 - x0
    ax.set_xlim(x0 - 0.12 * w, x1 + 0.12 * w)
    ax.set_ylim(y0 - 2.4, y1 + 2.6)
    ax.axis("off")


def _frame(ax, f, lw=3.0, alpha=1.0):
    for name, (i, j, g) in f.members.items():
        (x0, y0), (x1, y1) = f.nodes[i], f.nodes[j]
        colr = COL if g.startswith("column") else STF if g.startswith("stiffener") else RAF
        ax.plot([x0 / 1e3, x1 / 1e3], [y0 / 1e3, y1 / 1e3], color=colr, lw=lw * (0.8 if g.startswith("stiffener") else 1.0),
                alpha=alpha, solid_capstyle="round", zorder=3)


def _supports(ax, f, s=0.5):
    for n, kind in f.supports.items():
        x, y = [v / 1e3 for v in f.nodes[n]]
        if kind == "pinned":
            ax.add_patch(Poly([(x, y), (x - s / 2, y - s * 0.8), (x + s / 2, y - s * 0.8)], closed=True, fc="white",
                              ec=INK, lw=1.2, zorder=4))
            yb = y - s * 0.8
        else:
            ax.plot([x - s * 0.6, x + s * 0.6], [y, y], color=INK, lw=2.0, zorder=4)
            yb = y
        for k in range(6):
            xx = x - s * 0.6 + k * s * 0.24
            ax.plot([xx, xx - 0.14], [yb, yb - 0.22], color=INK, lw=0.8)


def panel_model(ax, f):
    _base(ax, f, "1  Analytical model (plane frame, work points on member centre lines)")
    _frame(ax, f)
    _supports(ax, f)
    x0, x1, y0, y1 = _bounds(f)
    for name, (i, j, g) in f.members.items():
        (a, b), (c, d) = f.nodes[i], f.nodes[j]
        xm, ym = (a + c) / 2e3, (b + d) / 2e3
        if g.startswith("column"):
            ax.text(xm + 0.35, ym, name, fontsize=8, color=COL, va="center")
        else:
            ax.text(xm, ym + 0.35, name, fontsize=8, color=RAF, ha="center", va="bottom")
    for n, (x, y) in f.nodes.items():
        ax.plot(x / 1e3, y / 1e3, "o", ms=5, mfc="white", mec=INK, zorder=5)
        lab = f.marks.get(n)
        if lab and n not in f.supports:
            ax.text(x / 1e3, y / 1e3 + 0.95, f"{lab}\nCL {y / 1e3:+.3f}", fontsize=7.4, color=INK, ha="center",
                    va="bottom")
    # chain dimension of the node x positions along the bottom
    xs = sorted({round(p[0]) for p in f.nodes.values()})
    yd = y0 - 1.5
    for a, b in zip(xs, xs[1:]):
        ax.annotate("", xy=(a / 1e3, yd), xytext=(b / 1e3, yd),
                    arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8, shrinkA=0, shrinkB=0))
        ax.text((a + b) / 2e3, yd + 0.18, f"{(b - a):,.0f}", fontsize=7.4, color=INK, ha="center", va="bottom")
    for a in xs:
        ax.plot([a / 1e3] * 2, [yd - 0.15, yd + 0.15], color=GREY, lw=0.8)
    sec = "; ".join(f"{g}s {s}" for g, s in f.sections.items())
    bases = ", ".join(sorted(set(f.supports.values())))
    ax.text((x0 + x1) / 2, y0 - 2.25, f"{sec}; bases {bases}; joints rigid; frames at {f.spacing:,.0f} mm",
            fontsize=8, color=INK, ha="center")


def panel_loads(ax, f, loads):
    _base(ax, f, "2  Load cases (unfactored)")
    _frame(ax, f, lw=2.0, alpha=0.5)
    _supports(ax, f)
    x0, x1, y0, y1 = _bounds(f)
    sw = loads["sw"]
    rows = [("D", INK, f"D: self-weight ({sw['beam']:.2f} / {sw['column']:.2f} kN/m beam / column) + SDL "
             f"{f.sdl_kpa:.3f} kPa x {f.spacing / 1e3:g} m = {loads['w_sdl']:.2f} kN/m on the beam"),
            ("L", LIVE, f"L: roof {f.ll_kpa:.3f} kPa on plan (MR B.E. 2566 cl. 11: 50 kg/m2) x {f.spacing / 1e3:g} m "
             f"= {loads['w_ll_plan']:.2f} kN/m on plan")]
    for k, (case, c, txt) in enumerate(rows):
        off = 0.7 + k * 1.0
        for name, (i, j, g) in f.members.items():
            if g not in f.roof_groups:
                continue
            (a, b), (cc, d) = f.nodes[i], f.nodes[j]
            n = max(2, int(math.hypot(cc - a, d - b) / 1300))
            for t in [q / n for q in range(n + 1)]:
                x, y = (a + (cc - a) * t) / 1e3, (b + (d - b) * t) / 1e3
                ax.annotate("", xy=(x, y + 0.05), xytext=(x, y + off),
                            arrowprops=dict(arrowstyle="-|>", color=c, lw=0.6, mutation_scale=5))
            ax.plot([a / 1e3, cc / 1e3], [b / 1e3 + off, d / 1e3 + off], color=c, lw=0.9)
        ax.text(x0 - 0.3, f.nodes[next(iter(n for n in f.nodes if n not in f.supports))][1] / 1e3 + off, case,
                fontsize=9, color=c, fontweight="bold", ha="right")
        ax.text((x0 + x1) / 2, y0 - 1.2 - k * 0.55, txt, fontsize=7.4, ha="center", color=c)
    if f.sdl:
        parts = "; ".join(f"{k} {v:.3f}" for k, v in f.sdl.items())
        ax.text((x0 + x1) / 2, y0 - 2.3, f"SDL (kPa): {parts}", fontsize=6.6, ha="center", color=GREY, wrap=True)


def panel_moment(ax, f, res, combo):
    _base(ax, f, f"3  Bending moment, {combo} (kN·m, on the tension side)")
    _frame(ax, f, lw=1.6, alpha=0.6)
    _supports(ax, f)
    mem = res["combos"][combo]["members"]
    mmax = max(max(abs(v) for v in m["M"]) for m in mem.values())
    sc = 2.2 / mmax
    done = set()
    for name, (i, j, _) in f.members.items():
        p, q = f.nodes[i], f.nodes[j]
        d = _dir(p, q)
        n = (-d[1], d[0])
        m = mem[name]
        base = [((p[0] + d[0] * x) / 1e3, (p[1] + d[1] * x) / 1e3) for x in m["x"]]
        pts = [(bx + n[0] * M * sc, by + n[1] * M * sc) for (bx, by), M in zip(base, m["M"])]
        ax.add_patch(Poly(base + pts[::-1], closed=True, fc=MOM, alpha=0.13, ec="none"))
        ax.plot([pt[0] for pt in pts], [pt[1] for pt in pts], color=MOM, lw=1.2)
        idx = {0, len(m["M"]) - 1, max(range(len(m["M"])), key=lambda t: m["M"][t]),
               min(range(len(m["M"])), key=lambda t: m["M"][t])}
        last = len(m["M"]) - 1
        for t in sorted(idx):
            v = m["M"][t]
            key = (round(v), round(base[t][0], 1), round(base[t][1], 1))   # one label per value at a shared node
            if abs(v) < 1.0 or key in done:
                continue
            done.add(key)
            x, y = pts[t]
            s = 1 if v >= 0 else -1
            inward = 0.45 if t == 0 else -0.45 if t == last else 0.0     # member-end values just inside the member
            ax.text(x + d[0] * inward + n[0] * 0.3 * s, y + d[1] * inward + n[1] * 0.3 * s, f"{abs(v):.0f}",
                    fontsize=8, color=MOM, ha="center", va="center")
    for nn, (rx, ry, mz) in res["combos"][combo]["reactions"].items():
        x, y = [v / 1e3 for v in f.nodes[nn]]
        txt = f"H {rx:+.1f} kN\nV {ry:.1f} kN" + (f"\nM {mz:+.1f} kN·m" if f.supports[nn] == "fixed" else "")
        ax.text(x, y - 0.45, txt, fontsize=7.4, ha="center", va="top", color=INK)


def panel_deflection(ax, f, res, combo):
    c = res["combos"][combo]
    dmax = max(math.hypot(*v) for v in c["nodes"].values())
    for m in c["members"].values():
        dmax = max(dmax, max(abs(v) for v in m["d"]))
    mag = max(1.0, round(1.2e3 / dmax / 5) * 5)                       # ~1.2 m on the page for the largest
    _base(ax, f, f"4  Deflected shape, {combo} (x {mag:g})")
    _frame(ax, f, lw=1.4, alpha=0.35)
    _supports(ax, f)
    disp = c["nodes"]
    for name, (i, j, _) in f.members.items():
        p, q = f.nodes[i], f.nodes[j]
        d = _dir(p, q)
        n = (-d[1], d[0])
        m = c["members"][name]
        ui = disp[i][0] * d[0] + disp[i][1] * d[1]
        uj = disp[j][0] * d[0] + disp[j][1] * d[1]
        xs, ys = [], []
        for x, dy in zip(m["x"], m["d"]):
            ux = ui + (uj - ui) * x / m["L"]
            xs.append((p[0] + d[0] * x + mag * (d[0] * ux + n[0] * dy)) / 1e3)
            ys.append((p[1] + d[1] * x + mag * (d[1] * ux + n[1] * dy)) / 1e3)
        ax.plot(xs, ys, color=DEF, lw=2.0)
        for t, nn in ((0, i), (-1, j)):                                # ends land on the node displacements
            gx = (f.nodes[nn][0] + mag * disp[nn][0]) / 1e3
            gy = (f.nodes[nn][1] + mag * disp[nn][1]) / 1e3
            assert abs(xs[t] - gx) < 2e-3 and abs(ys[t] - gy) < 2e-3, (name, nn)
    for nn, lab in f.marks.items():
        if nn in f.supports:
            continue
        dx, dy = disp[nn]
        x, y = f.nodes[nn]
        ax.text((x + mag * dx) / 1e3, (y + mag * dy) / 1e3 - 0.45, f"{lab}\ndy {dy:+.1f}, dx {dx:+.1f} mm",
                fontsize=7.2, color=DEF, ha="center", va="top")


def page(f=None, out=None):
    f = f or carport()
    res = analyse(f)
    fig, axs = plt.subplots(2, 2, figsize=(17, 9.0))
    combo = next(iter(STRENGTH))
    panel_model(axs[0][0], f)
    panel_loads(axs[0][1], f, res["loads"])
    panel_moment(axs[1][0], f, res, combo)
    panel_deflection(axs[1][1], f, res, "D + L")
    fig.suptitle(f"{f.title}: analytical model", x=0.012, ha="left", fontsize=14, fontweight="bold", color=INK)
    note = f"Basis: {f.source}. Linear elastic first order, E 200 000 MPa, PyNite (portal/frame.py)."
    if f.assumed:
        note += "  ASSUMED / open: " + "; ".join(f.assumed) + "."
    fig.text(0.012, 0.935, note, fontsize=8.6, color=GREY, wrap=True)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    name = "carport" if "carport" in f.title.lower() else "gable"
    out = Path(out or Path(__file__).resolve().parent / "out" / f"{name}_model.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130)
    plt.close(fig)
    return out, res


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "carport"
    f = {"carport": carport, "gable": gable}[which]()
    print(page(f, out=sys.argv[2] if len(sys.argv) > 2 else None)[0])
