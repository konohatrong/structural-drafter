"""
portal.extrude: the frame model drawn as an extruded 3-D model - each member's true section outline
(drafter.tis_sections.outline, root radii included) swept along its work line, built-up members as their parts at
their offsets (user, 2026-12-01: "add extrude model also").

Frame plane = X (across) / Z (up); Y = along the carport. A member's section: depth along the in-plane normal of
the member (strong axis in the frame plane), flange width along Y.

    from portal.extrude import draw
    draw(ax3d, frame_model, frames=[0], purlins=None)
"""
import math
from pathlib import Path

import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from drafter.tis_sections import outline, section

COLOURS = {"column": "#0b6bcb", "beam": "#c4570c", "built-up": "#c4570c", "stiffener": "#8a3ffc"}
LIGHT = np.array([0.35, -0.55, 0.75])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def _rgb(hexcol):
    return np.array([int(hexcol[k:k + 2], 16) / 255 for k in (1, 3, 5)])


def _shade(col, normal):
    n = normal / (np.linalg.norm(normal) or 1.0)
    k = 0.45 + 0.55 * abs(float(n @ LIGHT))
    return tuple(np.clip(_rgb(col) * k + 0.08, 0, 1))


def _clip(p0, p1, window):
    """the part of the line p0 - p1 inside the x / z box of window (or None)"""
    if not window:
        return p0, p1
    (x0, z0), (x1, z1) = p0, p1
    t0, t1 = 0.0, 1.0
    for a, b, (lo, hi) in ((x0, x1, window[0]), (z0, z1, window[2])):
        if abs(b - a) < 1e-9:
            if not lo <= a <= hi:
                return None
            continue
        ta, tb = sorted(((lo - a) / (b - a), (hi - a) / (b - a)))
        t0, t1 = max(t0, ta), min(t1, tb)
    if t1 <= t0:
        return None
    return (x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0), (x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1)


def _sweep(p0, p1, prof, off_n, yf, col, polys, colours, skip=2):
    """sweep the outline prof [(u, v)] (u across the flange -> Y, v along the depth -> in-plane normal) from p0 to
    p1 (x, z in mm, frame at Y = yf); off_n shifts the outline along the normal (built-up parts)"""
    (x0, z0), (x1, z1) = p0, p1
    L = math.hypot(x1 - x0, z1 - z0)
    d = np.array([(x1 - x0) / L, 0.0, (z1 - z0) / L])
    n = np.array([-d[2], 0.0, d[0]])                                  # in-plane normal (up for a beam)
    if n[2] < 0 or (abs(n[2]) < 1e-9 and n[0] < 0):
        n = -n
    e_y = np.array([0.0, 1.0, 0.0])
    pts = prof[::skip] if len(prof) > 80 else prof
    a = [np.array([x0, yf, z0]) + u * e_y + (v + off_n) * n for u, v in pts]
    b = [p + d * L for p in a]
    m = len(a)
    for k in range(m):
        q = [a[k], a[(k + 1) % m], b[(k + 1) % m], b[k]]
        nrm = np.cross(q[1] - q[0], q[3] - q[0])
        polys.append(q)
        colours.append(_shade(col, nrm))
    for cap in (a, b):
        polys.append(cap)
        colours.append(_shade(col, d))


def draw(ax, f, frames=(0.0,), purlins=None, alpha=1.0, window=None):
    """extruded members of the frame model f at each frame position Y (mm) in frames; purlins: list of
    (x, z) positions drawn as thin lines along Y between the first and last frame; window = ((x0, x1), (y0, y1),
    (z0, z1)) mm for a close-up"""
    polys, colours = [], []
    soffit = _soffits(f)
    for yf in frames:
        for name, (i, j, grp) in f.members.items():
            sec = f.section(grp)
            p0, p1 = f.nodes[i], f.nodes[j]
            if grp.startswith("column") and j in soffit:                       # a post stops under the beam it carries
                p1 = (p1[0], p1[1] - soffit[j])
            for k, (part, off) in enumerate(sec["parts"]):
                prof = outline(part)[0]
                col = COLOURS["stiffener"] if k > 0 or grp.startswith("stiffener") else COLOURS.get(grp.split(" ")[0], "#888888")
                seg = _clip(p0, p1, window)
                if seg:
                    _sweep(*seg, prof, off, yf, col, polys, colours)
    pc = Poly3DCollection(polys, facecolors=colours, edgecolors="none", linewidths=0, alpha=alpha)
    pc.n_faces = len(polys)                                           # faces swept (3-D paths exist only once drawn)
    ax.add_collection3d(pc)
    if purlins and len(frames) > 1:
        for x, z in purlins:
            ax.plot([x, x], [min(frames) - 200, max(frames) + 200], [z, z], color="#6e7781", lw=0.6)
    xs = [p[0] for p in f.nodes.values()]
    zs = [p[1] for p in f.nodes.values()]
    lim = window or ((min(xs) - 400, max(xs) + 400), (min(frames) - 500, max(frames) + 500), (0.0, max(zs) + 600))
    ax.set_xlim(*lim[0])
    ax.set_ylim(*lim[1])
    ax.set_zlim(*lim[2])
    ax.set_box_aspect(tuple(b - a for a, b in lim))                  # equal scale on the three axes
    ax.set_axis_off()
    return pc


def _rings(p0, p1, prof, off_n, yf, y_shift=0.0):
    """start and end rings (m x 3, mm) of an outline swept from p0 to p1; same axes as _sweep"""
    (x0, z0), (x1, z1) = p0, p1
    L = math.hypot(x1 - x0, z1 - z0)
    d = np.array([(x1 - x0) / L, 0.0, (z1 - z0) / L])
    n = np.array([-d[2], 0.0, d[0]])
    if n[2] < 0 or (abs(n[2]) < 1e-9 and n[0] < 0):
        n = -n
    e_y = np.array([0.0, 1.0, 0.0])
    a = np.array([np.array([x0, yf + y_shift, z0]) + u * e_y + (v + off_n) * n for u, v in prof])
    return a, a + d * L


def html(path, models, purlins=None, title="", n_frames=1, spacing=7500.0, gap=6000.0, logo=None,
         purlin_spacing=1200.0, run_overhang=300.0):
    """an interactive 3-D view (plotly, self-contained HTML) of one or more frame models side by side along X.
    models: [(label, FrameModel)]; n_frames: frames per model at `spacing` along Y; purlins drawn as lines at
    purlin_spacing along the slope, run_overhang beyond the end frames."""
    import plotly.graph_objects as go
    from shapely.geometry import Polygon
    from shapely.ops import triangulate

    traces, x_off, notes = [], 0.0, []
    for label, f in models:
        xs = [p[0] for p in f.nodes.values()]
        shift = x_off - min(xs)
        soffit = _soffits(f)
        for k in range(n_frames):
            yf = k * spacing
            for name, (i, j, grp) in f.members.items():
                p0, p1 = f.nodes[i], f.nodes[j]
                if grp.startswith("column") and j in soffit:
                    p1 = (p1[0], p1[1] - soffit[j])
                p0, p1 = (p0[0] + shift, p0[1]), (p1[0] + shift, p1[1])
                for kk, (part, off) in enumerate(f.section(grp)["parts"]):
                    prof = outline(part)[0]
                    prof = prof[::2] if len(prof) > 80 else prof
                    a, b = _rings(p0, p1, prof, off, yf)
                    m = len(prof)
                    verts = np.vstack([a, b])
                    I, J, K = [], [], []
                    for q in range(m):
                        r = (q + 1) % m
                        I += [q, q]
                        J += [r, m + r]
                        K += [m + r, m + q]
                    poly = Polygon(prof)
                    base = len(verts)
                    cap = []
                    for tri in triangulate(poly):
                        if poly.contains(tri.centroid):
                            cap.append(list(tri.exterior.coords)[:3])
                    extra = []
                    for ring_i, ring in enumerate((a, b)):
                        for t3 in cap:
                            for (u, v) in t3:
                                # nearest outline point index for (u, v) (cap vertices are outline vertices)
                                idx = min(range(m), key=lambda s: (prof[s][0] - u) ** 2 + (prof[s][1] - v) ** 2)
                                extra.append(idx + ring_i * m)
                    for t in range(0, len(extra), 3):
                        I.append(extra[t])
                        J.append(extra[t + 1])
                        K.append(extra[t + 2])
                    col = COLOURS["stiffener"] if kk > 0 or grp.startswith("stiffener") else COLOURS.get(grp.split(" ")[0], "#888888")
                    traces.append(go.Mesh3d(x=verts[:, 0], y=verts[:, 1], z=verts[:, 2], i=I, j=J, k=K, color=col,
                                            flatshading=True, name=f"{label}: {name} {part}", showlegend=False,
                                            hovertext=f"{label}<br>{name}: {part}", hoverinfo="text",
                                            lighting=dict(ambient=0.45, diffuse=0.8, specular=0.15, roughness=0.6)))
        if purlins and n_frames > 1:
            for x, z in purlin_points(f, purlin_spacing):
                traces.append(go.Scatter3d(x=[x + shift] * 2, y=[-run_overhang, (n_frames - 1) * spacing + run_overhang],
                                           z=[z, z],
                                           mode="lines", line=dict(color="#8c959f", width=2), hoverinfo="skip",
                                           showlegend=False))
        zmax = max(p[1] for p in f.nodes.values())
        traces.append(go.Scatter3d(x=[x_off + (max(xs) - min(xs)) / 2], y=[-1500], z=[zmax + 1200], mode="text",
                                   text=[label], textfont=dict(size=14, color="#1f2328"), showlegend=False,
                                   hoverinfo="skip"))
        x_off += max(xs) - min(xs) + gap
    fig = go.Figure(traces)
    if logo:                                                          # e.g. the client's logo for their format
        import base64
        uri = "data:image/png;base64," + base64.b64encode(Path(logo).read_bytes()).decode()
        fig.add_layout_image(dict(source=uri, xref="paper", yref="paper", x=1.0, y=1.0, sizex=0.18, sizey=0.12,
                                  xanchor="right", yanchor="top", layer="above"))
    fig.update_layout(title=title, scene=dict(aspectmode="data", xaxis=dict(visible=False),
                                              yaxis=dict(visible=False), zaxis=dict(visible=False),
                                              camera=dict(eye=dict(x=-0.9, y=-1.6, z=0.7))),
                      margin=dict(l=0, r=0, t=50, b=0), paper_bgcolor="white")
    fig.write_html(str(path), include_plotlyjs=True, full_html=True)
    return path


def _soffits(f):
    """node -> vertical distance from the work point down to the underside of the deepest roof member there"""
    out = {}
    for name, (i, j, grp) in f.members.items():
        if grp.startswith("column"):
            continue
        (x0, z0), (x1, z1) = f.nodes[i], f.nodes[j]
        cos = abs(x1 - x0) / math.hypot(x1 - x0, z1 - z0)
        sec = f.section(grp)
        below = max(-off + section(p)["dims"][0] / 2 for p, off in sec["parts"])
        for n in (i, j):
            out[n] = max(out.get(n, 0.0), below / cos)
    return out


def purlin_points(f, spacing=1200.0):
    """purlin positions (x, z top of the main beam) at <= spacing along each roof member (drawing pack S-102)"""
    from drafter.tis_sections import section as sec
    out = []
    for name, (i, j, grp) in f.members.items():
        if grp not in f.roof_groups:
            continue
        (x0, z0), (x1, z1) = f.nodes[i], f.nodes[j]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, math.ceil(L / spacing))
        top = sec(f.section(grp)["parts"][0][0])["dims"][0] / 2
        for k in range(n):
            t = k / n
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t + top + 150))
    return out
