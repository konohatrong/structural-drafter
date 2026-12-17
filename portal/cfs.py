"""
portal.cfs: cold-formed lipped channel (C) purlin check to AISI S100-16 (effective width method), with the
resistance factors capped by MR B.E. 2566 cl. 8 (user, 2026-12-01: "check for purlin size with cold formed section
C 200x80x20x2.3 with L/3 sag rod").

Section model: square-corner centre-line idealisation (AISI Cold-Formed Steel Design Manual, linear method): web
a = H - t, flanges b = B - t, lips c = D - t/2; flat widths for the element checks w = dimension - 2(r + t) at two
bends, - (r + t) at one bend, inner radius r = t (TIS 1228 gives none; RI_T of drafter.tis_sections).
Gross properties A, Ix, Iy, centroid, J = sum(l t^3 / 3), shear centre xo and Cw from the open thin-walled section
(sectorial coordinates).

Strength
    Mnx: F2 global (LTB, F2.1.1 bending about the symmetry axis x: Fcre = Cb ro A / Sf sqrt(sey st)) -> Fn;
         local (F3.1, effective width): Mn = Se(Fn) Fn, Se from the effective section at Fn in the compression flange:
         compression flange with edge stiffener (App. 1, 1.3), web under stress gradient (1.1.2), lip as an unstiffened
         element (1.2); neutral axis iterated.
         distortional buckling (F4.1, Fcrd of App. 2, 2.3.3.3): ADDED 03/12/2026, missing before - every purlin ratio
         reported on 01 - 02/12/2026 was without it. k_phi = 0 (no credit for the rails), beta = 1.
    Mny: about the web-normal axis, conservative: min over both senses of Sy,eff Fy with the flanges as unstiffened
         elements under uniform stress (k 0.43) when the lips are compressed, the web as a stiffened element (k 4)
         when the web is compressed.
    Vn:  G2.1 with kv = 5.34.
    phi: AISI 0.90 flexure, 0.95 shear -> 0.90 (MR B.E. 2566 cl. 8).
Interaction H1.2 (biaxial): Mx / phiMnx + My / phiMny <= 1.
LippedZ (10/12/2026): the point-symmetric Z of the same dimensions (see its notes); purlin_continuous(laps=...) for
nested Z purlins lapped over the interior frames.
"""
import math

import numpy as np

E = 203_000.0          # MPa, AISI S100-16 (A3)
G = 78_000.0
NU = 0.3
PHI_B = 0.90
PHI_V = 0.90           # AISI 0.95, capped by MR B.E. 2566 cl. 8


class LippedChannel:
    def __init__(self, H, B, D, t, fy, r=None, name=None):
        self.H, self.B, self.D, self.t, self.Fy = H, B, D, t, fy
        self.r = r if r is not None else t
        self.name = name or f"C {H:g}x{B:g}x{D:g}x{t:g}"
        a, b, c = H - t, B - t, D - t / 2
        self.a, self.b, self.c = a, b, c
        # centre-line chain: lip end top -> lip corner -> web top -> web bottom -> lip corner -> lip end bottom
        self.pts = [(b, a / 2 - c), (b, a / 2), (0.0, a / 2), (0.0, -a / 2), (b, -a / 2), (b, -a / 2 + c)]
        self._gross()
        # flat widths (AISI): two bends on the web and flanges, one on the lip
        self.w_web = H - 2 * (self.r + t)
        self.w_fl = B - 2 * (self.r + t)
        self.d_lip = D - (self.r + t)

    # ------------------------------------------------------------------ gross thin-walled properties
    def _gross(self):
        t = self.t
        segs = list(zip(self.pts, self.pts[1:]))
        L = [math.dist(p, q) for p, q in segs]
        A = sum(L) * t
        xc = sum(l * (p[0] + q[0]) / 2 for l, (p, q) in zip(L, segs)) * t / A
        yc = 0.0
        Ix = Iy = 0.0
        for l, (p, q) in zip(L, segs):
            x0, y0, x1, y1 = p[0] - xc, p[1] - yc, q[0] - xc, q[1] - yc
            Ix += t * l * (y0 * y0 + y0 * y1 + y1 * y1) / 3
            Iy += t * l * (x0 * x0 + x0 * x1 + x1 * x1) / 3
        J = sum(l * t ** 3 / 3 for l in L)
        # sectorial coordinate about the centroid, then the shear centre and Cw (open section)
        w = [0.0]
        for (p, q) in segs:
            x0, y0, x1, y1 = p[0] - xc, p[1], q[0] - xc, q[1]
            w.append(w[-1] + (x0 * y1 - x1 * y0))
        def integ(f):
            s = 0.0
            for k, (l, (p, q)) in enumerate(zip(L, segs)):
                s += f(k, l, p, q)
            return s
        Iwx = integ(lambda k, l, p, q: t * l * (w[k] * (2 * p[1] + q[1]) + w[k + 1] * (p[1] + 2 * q[1])) / 6)
        Iwy = integ(lambda k, l, p, q: t * l * (w[k] * (2 * (p[0] - xc) + (q[0] - xc)) + w[k + 1] * ((p[0] - xc)
                                                                                                    + 2 * (q[0] - xc))) / 6)
        ys = 0.0                                                          # symmetric about x

        def sect(xs_):
            out = [0.0]
            for (p, q) in segs:
                x0, y0, x1, y1 = p[0] - xc - xs_, p[1] - ys, q[0] - xc - xs_, q[1] - ys
                out.append(out[-1] + (x0 * y1 - x1 * y0))
            return out

        def i_wy(wv):                                                     # integral of omega y dA
            return sum(t * l * (wv[k] * (2 * p[1] + q[1]) + wv[k + 1] * (p[1] + 2 * q[1])) / 6
                       for k, (l, (p, q)) in enumerate(zip(L, segs)))
        # the shear centre is the pole for which integral(omega y dA) = 0 (01/12/2026: the sign was checked against
        # the AISI closed form m = b t (3a^2 b + c(6a^2 - 8c^2)) / (12 Ix) from the web centre line)
        cand = (-Iwx / Ix, Iwx / Ix)
        xs = min(cand, key=lambda v: abs(i_wy(sect(v))))
        w2 = sect(xs)
        w0 = integ(lambda k, l, p, q: t * l * (w2[k] + w2[k + 1]) / 2) / A
        Cw = integ(lambda k, l, p, q: t * l * ((w2[k] - w0) ** 2 + (w2[k] - w0) * (w2[k + 1] - w0)
                                               + (w2[k + 1] - w0) ** 2) / 3)
        self.A, self.xc, self.Ix, self.Iy, self.J, self.Cw = A, xc, Ix, Iy, J, Cw
        self.xo = xs                                                       # x of the shear centre from the centroid
        self.rx, self.ry = math.sqrt(Ix / A), math.sqrt(Iy / A)
        self.ro = math.sqrt(self.rx ** 2 + self.ry ** 2 + self.xo ** 2)
        self.Sx = Ix / (self.a / 2 + t / 2)
        self.mass = A * 7850e-9 * 1e3                                    # kg/m

    # ------------------------------------------------------------------ effective widths (AISI S100-16 App. 1)
    @staticmethod
    def rho(w, t, f, k):
        lam = 1.052 / math.sqrt(k) * (w / t) * math.sqrt(f / E)
        return 1.0 if lam <= 0.673 else min(1.0, (1 - 0.22 / lam) / lam)

    def flange_lip(self, f):
        """compression flange with a lip (1.3): effective b1, b2 of the flange and ds of the lip"""
        t, w, D = self.t, self.w_fl, self.d_lip
        S = 1.28 * math.sqrt(E / f)
        Is = D ** 3 * t / 12
        if w / t <= 0.328 * S:
            return w / 2, w / 2, D, 1.0
        Ia = min(399 * t ** 4 * ((w / t) / S - 0.328) ** 3, t ** 4 * (115 * (w / t) / S + 5))
        n = max(0.582 - (w / t) / (4 * S), 1 / 3)
        RI = min(Is / Ia, 1.0)
        Dw = self.D / w
        k = min((4.82 - 5 * Dw) * RI ** n + 0.43, 4.0) if Dw > 0.25 else min(3.57 * RI ** n + 0.43, 4.0)
        be = self.rho(w, t, f, k) * w
        b1 = be / 2 * RI
        b2 = be - b1
        ds = self.rho(D, t, f, 0.43) * D * RI
        return b1, b2, ds, RI

    def web_gradient(self, f1, f2):
        """web under stress gradient (1.1.2): f1 compression (+), f2 at the other edge (- tension); effective b1, b2
        measured from the compression edge, and the compression depth"""
        t, w = self.t, self.w_web
        psi = abs(f2 / f1)
        k = 4 + 2 * (1 + psi) ** 3 + 2 * (1 + psi)
        be = self.rho(w, t, f1, k) * w
        b1 = be / (3 + psi)
        b2 = be / 2 if psi > 0.236 else be - b1
        comp = w / (1 + psi)
        return b1, b2, comp

    def Se_x(self, fn, iters=12):
        """effective section modulus about x at stress fn in the compression flange (top); returns Se, Ie, y_na"""
        t = self.t
        a, b, c = self.a, self.b, self.c
        yna = 0.0
        for _ in range(iters):
            b1, b2, ds, RI = self.flange_lip(fn)
            ytop = a / 2 + t / 2
            f1 = fn * (a / 2 - self.r - t / 2 - yna) / (ytop - yna)       # web top flat edge stress
            f2 = -fn * (a / 2 - self.r - t / 2 + yna) / (ytop - yna)
            if f1 <= 0:
                wb1, wb2, comp = self.w_web, 0.0, 0.0
            else:
                wb1, wb2, comp = self.web_gradient(f1, f2)
                if wb1 + wb2 >= comp:                                     # 1.1.2: fully effective web
                    comp = 0.0
            # elements as (length, y_centroid) on the centre line; ineffective parts removed
            el = []
            # top flange: corner zones + effective flat parts (b1 at the web side, b2 at the lip side)
            corner = self.r + t / 2
            el += [(corner, a / 2), (b1, a / 2), (b2, a / 2), (corner, a / 2)]
            # top lip: its corner part (always effective), then the effective flat ds below it
            cl = c - self.d_lip
            el.append((cl, a / 2 - cl / 2))
            el.append((ds, a / 2 - cl - ds / 2))
            # web: top corner, compression zone effective (wb1 from the top, wb2 next to the NA), tension zone full
            ytop_flat = a / 2 - corner
            el.append((corner, a / 2 - corner / 2))
            if comp > 0:
                el.append((wb1, ytop_flat - wb1 / 2))
                el.append((wb2, ytop_flat - comp + wb2 / 2))
                ten = self.w_web - comp
                el.append((ten, -a / 2 + corner + ten / 2))
            else:
                el.append((self.w_web, 0.0))
            el.append((corner, -a / 2 + corner / 2))
            # bottom flange and lip in tension: full
            el += [(self.b, -a / 2), (c, -a / 2 + c / 2)]
            A = sum(l for l, _ in el) * t
            y_new = sum(l * y for l, y in el) * t / A
            if abs(y_new - yna) < 0.01:
                yna = y_new
                break
            yna = y_new
        Ie = self._Ie(el, yna)
        Se = Ie / (a / 2 + t / 2 - yna)
        return Se, Ie, yna

    def _Ie(self, el, yna):
        """second moment of the effective elements: horizontal parts as lines at y, vertical parts with their l^3/12"""
        t = self.t
        a = self.a
        I = 0.0
        for l, y in el:
            I += t * l * (y - yna) ** 2
        # own inertia of the vertical elements (web pieces, lips): approximated by l^3 t / 12 for those not on a flange
        for l, y in el:
            if abs(abs(y) - a / 2) > 1e-6:
                I += t * l ** 3 / 12
        return I

    # ------------------------------------------------------------------ strength
    def Mnx(self, Lb, cb=1.0, kt=1.0, ky=1.0):
        """F2 + F3: nominal flexural strength about x (N.mm) for an unbraced length Lb"""
        sey = math.pi ** 2 * E / (ky * Lb / self.ry) ** 2
        st = 1 / (self.A * self.ro ** 2) * (G * self.J + math.pi ** 2 * E * self.Cw / (kt * Lb) ** 2)
        Fcre = cb * self.ro * self.A / self.Sx * math.sqrt(sey * st)
        Fy = self.Fy
        if Fcre >= 2.78 * Fy:
            Fn = Fy
        elif Fcre > 0.56 * Fy:
            Fn = 10 / 9 * Fy * (1 - 10 * Fy / (36 * Fcre))
        else:
            Fn = Fcre
        Se, Ie, yna = self.Se_x(Fn)
        Mnl, Mnd = min(Se * Fn, self.Sx * Fn), self.Mnd()
        return min(Mnl, Mnd), dict(Fcre=Fcre, Fn=Fn, Se=Se, Sx=self.Sx, Mne=self.Sx * Fn, Mnl=Mnl, Mnd=Mnd)

    def Fcrd(self, k_phi=0.0, beta=1.0):
        """elastic distortional buckling stress in bending about x (AISI S100-16 App. 2, 2.3.3.3 with Table 2.3.1.3-1);
        returns Fcrd (MPa) and the half-wavelength Lcrd (mm). b, d mid-line dimensions, ho out-to-out depth"""
        t, ho, pi = self.t, self.H, math.pi
        b, d = self.B - t, self.D - t / 2
        Af = (b + d) * t
        Jf = (b * t ** 3 + d * t ** 3) / 3
        Ixf = t * (t * t * b * b + 4 * b * d ** 3 + t * t * b * d + d ** 4) / (12 * (b + d))
        Iyf = t * (b ** 4 + 4 * d * b ** 3) / (12 * (b + d))
        Ixyf = t * b * b * d * d / (4 * (b + d))
        xof = b * b / (2 * (b + d))
        hxf = -(b * b + 2 * d * b) / (2 * (b + d))
        yof = -d * d / (2 * (b + d))
        xh = xof - hxf
        core = Ixf * xh ** 2 - Ixyf ** 2 / Iyf * xh ** 2                  # Cwf = 0
        L = (4 * pi ** 4 * ho * (1 - NU ** 2) / t ** 3 * core + pi ** 4 * ho ** 4 / 720) ** 0.25
        kfe = (pi / L) ** 4 * E * core + (pi / L) ** 2 * G * Jf
        kwe = E * t ** 3 / (12 * (1 - NU ** 2)) * (3 / ho + (pi / L) ** 2 * 19 * ho / 60 + (pi / L) ** 4 * ho ** 3 / 240)
        r = Ixyf / Iyf
        kfg = (pi / L) ** 2 * (Af * (xh ** 2 * r ** 2 - 2 * yof * xh * r + hxf ** 2 + yof ** 2) + Ixf + Iyf)
        xi = 2.0                                                          # pure symmetric bending
        q = L / ho
        kwg = ho * t * pi ** 2 / 13440 * (((45360 * (1 - xi) + 62160) * q ** 2 + 448 * pi ** 2
                                           + (53 + 3 * (1 - xi)) * pi ** 4 / q ** 2)
                                          / (pi ** 4 + 28 * pi ** 2 * q ** 2 + 420 * q ** 4))
        return beta * (kfe + kwe + k_phi) / (kfg + kwg), L

    def Mnd(self, k_phi=0.0, beta=1.0):
        """F4.1 distortional buckling strength (N.mm)"""
        My, Mcrd = self.Sx * self.Fy, self.Sx * self.Fcrd(k_phi, beta)[0]
        if math.sqrt(My / Mcrd) <= 0.673:
            return My
        s = math.sqrt(Mcrd / My)
        return (1 - 0.22 * s) * s * My

    def Mny(self):
        """about y, conservative (see the module notes): N.mm"""
        t, Fy = self.t, self.Fy
        xl = self.b - self.xc                                          # lip line from the centroid
        xw = -self.xc                                                   # web line
        # lips compressed: flanges as unstiffened elements (k 0.43), uniform stress
        rf = self.rho(self.w_fl, t, Fy, 0.43)
        rl = self.rho(self.d_lip, t, Fy, 0.43)
        Iy_lip = self.Iy - 2 * (1 - rf) * self.w_fl * t * (self.b / 2 - self.xc) ** 2 \
                 - 2 * (1 - rl) * self.c * t * xl ** 2
        M1 = Fy * Iy_lip / (abs(xl) + t / 2)
        # web compressed: web as a stiffened element (k 4), uniform stress
        rw = self.rho(self.w_web, t, Fy, 4.0)
        Iy_web = self.Iy - (1 - rw) * self.w_web * t * xw ** 2
        M2 = Fy * Iy_web / (abs(xw) + t / 2)
        return min(M1, M2)

    def Vn(self):
        h, t, Fy = self.w_web, self.t, self.Fy
        kv = 5.34
        lim1, lim2 = math.sqrt(E * kv / Fy), 1.51 * math.sqrt(E * kv / Fy)
        if h / t <= lim1:
            Fv = 0.6 * Fy
        elif h / t <= lim2:
            Fv = 0.6 * math.sqrt(E * kv * Fy) / (h / t)
        else:
            Fv = math.pi ** 2 * E * kv / (12 * (1 - NU ** 2) * (h / t) ** 2)
        return h * t * Fv



class LippedZ(LippedChannel):
    """lipped Z (point-symmetric), flanges B on opposite sides of the web, lips D (10/12/2026, purlin option "Z shape with
    same geometry as current C200"). Same centre-line idealisation and element checks as the C: about the x axis
    (perpendicular to the web, through the centroid at mid-web) the flanges, lips and web sit at the same y as in the
    C, so A, Ix, Sx, Se_x (App. 1) and the distortional buckling of the flange (App. 2, 2.3.3.3, C- and Z-sections)
    are those of the C. Bending about the geometric x axis: constrained bending (purlin held by the rails on the top
    flange and by the sag rods), as for the C.
    Differences:
      Mnx  global buckling F2.1.3 (point-symmetric), Eq. F2.1.3-2: Fcre = Cb pi^2 E d Iyc / (2 Sf (Ky Ly)^2),
           Iyc = Iy / 2 about the centroidal axis parallel to the web;
      Mny  about the axis parallel to the web: one flange and its lip compressed, as unstiffened elements (k 0.43)
           under the extreme stress (conservative), the other flange and lip in tension; neutral axis of the
           effective section; first yield at the extreme fibre;
      Iy, Ixy geometric; principal axes reported (theta, I1, I2) for information."""

    def __init__(self, H, B, D, t, fy, r=None, name=None):
        super().__init__(H, B, D, t, fy, r=r, name=name or f"Z {H:g}x{B:g}x{D:g}x{t:g}")

    def _gross(self):
        t = self.t
        a, b, c = self.H - t, self.B - t, self.D - t / 2
        self.pts = [(b, a / 2 - c), (b, a / 2), (0.0, a / 2), (0.0, -a / 2), (-b, -a / 2), (-b, -a / 2 + c)]
        segs = list(zip(self.pts, self.pts[1:]))
        L = [math.dist(p, q) for p, q in segs]
        A = sum(L) * t
        Ix = Iy = Ixy = 0.0
        for l, (p, q) in zip(L, segs):
            x0, y0, x1, y1 = p[0], p[1], q[0], q[1]
            Ix += t * l * (y0 * y0 + y0 * y1 + y1 * y1) / 3
            Iy += t * l * (x0 * x0 + x0 * x1 + x1 * x1) / 3
            Ixy += t * l * (2 * x0 * y0 + x0 * y1 + x1 * y0 + 2 * x1 * y1) / 6
        J = sum(l * t ** 3 / 3 for l in L)
        w = [0.0]                                                        # sectorial coordinate, pole at the centroid
        for (p, q) in segs:                                              # = shear centre (point symmetry)
            w.append(w[-1] + (p[0] * q[1] - q[0] * p[1]))
        w0 = sum(t * l * (w[k] + w[k + 1]) / 2 for k, l in enumerate(L)) / A
        Cw = sum(t * l * ((w[k] - w0) ** 2 + (w[k] - w0) * (w[k + 1] - w0) + (w[k + 1] - w0) ** 2) / 3 for k, l in enumerate(L))
        self.A, self.xc, self.Ix, self.Iy, self.Ixy, self.J, self.Cw = A, 0.0, Ix, Iy, Ixy, J, Cw
        self.xo = 0.0
        avg, dif = (Ix + Iy) / 2, math.hypot((Ix - Iy) / 2, Ixy)
        self.I1, self.I2 = avg + dif, avg - dif
        self.theta = math.degrees(0.5 * math.atan2(-2 * Ixy, Ix - Iy))
        self.rx, self.ry = math.sqrt(Ix / A), math.sqrt(Iy / A)
        self.ro = math.sqrt(self.rx ** 2 + self.ry ** 2)
        self.Sx = Ix / (a / 2 + t / 2)
        self.mass = A * 7850e-9 * 1e3

    def Mnx(self, Lb, cb=1.0, kt=1.0, ky=1.0):
        """F2.1.3 + F3 + F4: nominal flexural strength about x (N.mm) for an unbraced length Lb"""
        Fcre = cb * math.pi ** 2 * E * self.H * (self.Iy / 2) / (2 * self.Sx * (ky * Lb) ** 2)
        Fy = self.Fy
        if Fcre >= 2.78 * Fy:
            Fn = Fy
        elif Fcre > 0.56 * Fy:
            Fn = 10 / 9 * Fy * (1 - 10 * Fy / (36 * Fcre))
        else:
            Fn = Fcre
        Se, Ie, yna = self.Se_x(Fn)
        Mnl, Mnd = min(Se * Fn, self.Sx * Fn), self.Mnd()
        return min(Mnl, Mnd), dict(Fcre=Fcre, Fn=Fn, Se=Se, Sx=self.Sx, Mne=self.Sx * Fn, Mnl=Mnl, Mnd=Mnd)

    def Mny(self):
        """about the axis parallel to the web (N.mm), conservative (see the class notes)"""
        t, Fy, b, c = self.t, self.Fy, self.b, self.c
        corner = self.r + t / 2
        rf = self.rho(self.w_fl, t, Fy, 0.43)
        rl = self.rho(self.d_lip, t, Fy, 0.43)
        # (length, x of centroid, horizontal?) ; compressed: top flange (x > 0) + its lip; effective parts from the
        # supported edges (web corner for the flange, flange corner for the lip)
        be = rf * self.w_fl
        el = [(self.a, 0.0, False),
              (corner + be, (corner + be) / 2, True),
              (corner, b - corner / 2, True),
              (c - self.d_lip + rl * self.d_lip, b, False),
              (b, -b / 2, True), (c, -b, False)]
        Ae = sum(l for l, _, _ in el) * t
        xna = sum(l * x for l, x, _ in el) * t / Ae
        Ie = sum(t * l * (x - xna) ** 2 + (t * l ** 3 / 12 if hz else 0.0) for l, x, hz in el)
        return Fy * Ie / max(b + t / 2 - xna, b + t / 2 + xna)


def continuous_line(spans, overhang, w_cases, supports_extra=(), n_el=30, nodes_extra=(), stiff=()):
    """a continuous beam (PyNite, plane): supports at the frames (and at supports_extra positions, e.g. sag rods for
    the weak axis), overhangs at both ends; w_cases {name: w N/mm uniform, + = toward the beam's -y}; stiff: zones
    (x0, x1, factor) where I is factor x (laps of nested Z purlins, 10/12/2026; default none). Returns
    x (mm), and per case M (N.mm, + sagging), V (N), deflection (mm, for the unit I outside the zones), plus the
    support x positions."""
    from Pynite import FEModel3D
    xs_sup = [overhang]
    for s in spans:
        xs_sup.append(xs_sup[-1] + s)
    total = xs_sup[-1] + overhang
    ends = [0.0, total] if overhang > 0 else []
    zx = [x for z in stiff for x in z[:2] if 0.0 <= x <= total]
    pts = sorted(set(ends + xs_sup + list(supports_extra) + list(nodes_extra) + zx))
    m = FEModel3D()
    m.add_material("s", E, G, NU, 0.0)
    m.add_section("p", 1.0, 1.0, 1.0, 1.0)                            # unit I: forces independent of I, deflection scaled
    for k, z in enumerate(stiff):
        m.add_section(f"z{k}", 1.0, z[2], z[2], z[2])
    names = []
    for k, x in enumerate(pts):
        m.add_node(f"N{k}", x, 0.0, 0.0)
    for k in range(len(pts) - 1):
        xm = (pts[k] + pts[k + 1]) / 2
        zi = next((i for i, z in enumerate(stiff) if z[0] - 1e-6 <= xm <= z[1] + 1e-6), None)
        m.add_member(f"E{k}", f"N{k}", f"N{k + 1}", "s", "p" if zi is None else f"z{zi}")
        names.append(f"E{k}")
    sup = set(xs_sup) | set(supports_extra)
    for k, x in enumerate(pts):
        is_sup = any(abs(x - s) < 1e-6 for s in sup)
        m.def_support(f"N{k}", support_DX=(k == 1), support_DY=is_sup, support_DZ=True, support_RX=True, support_RY=True)
    for name, w in w_cases.items():
        for e in names:
            m.add_member_dist_load(e, "FY", -w, -w, case=name)
        m.add_load_combo(name, {name: 1.0})
    m.analyze_linear(check_statics=False, sparse=False)
    out = {}
    for name in w_cases:
        X, M, V, Dd = [], [], [], []
        for e in names:
            mb = m.members[e]
            x0 = m.nodes[mb.i_node.name].X
            xx, mm = mb.moment_array("Mz", n_el, name)
            _, vv = mb.shear_array("Fy", n_el, name)
            _, dd = mb.deflection_array("dy", n_el, name)
            X += [x0 + float(v) for v in xx]
            M += [-float(v) for v in mm]                                  # + sagging (PyNite Mz + = hogging here)
            V += [float(v) for v in vv]
            Dd += [float(v) for v in dd]
        out[name] = dict(x=X, M=M, V=V, d=Dd)
    return out, xs_sup


def purlin_continuous(sec, spans, overhang, spacing, slope_deg, loads_kpa, wind_kpa, lb, sag_frac=1 / 3,
                      defl_limits=(180, 120, 180), live_patterns=True, laps=0.0):
    """continuous purlin over the frames (user, 01/12/2026: "full continue span model with 0.50 m. overhang"):
    strong axis (normal to the roof) continuous over the frames with the overhangs; weak axis (down the slope)
    continuous over the frames and the sag rods at span x sag_frac. Combinations MR B.E. 2566 cl. 7; roof live load
    also on alternate spans when live_patterns. Checks per point: H1.2 biaxial (Mx / phiMnx + My / phiMny), H2 at the
    supports (bending + shear, unreinforced web), shear G2; deflections MOI B.E. 2567 cl. 8 (overhang L = 2 x length).
    The section is prismatic (laps not counted: conservative over the supports), unless laps > 0 (10/12/2026, nested Z
    purlins): a lap of total length laps centred on every interior frame, two sections there (2 I in the strong-axis
    model, 2 x the strength in bending, shear and H2 at those points; the weak axis stays prismatic); lap ends are
    checked on the single section through the per-point capacity."""
    th = math.radians(slope_deg)
    s = spacing / 1e3
    wD = loads_kpa["D"] * s + sec.mass * 9.81e-3                       # kN/m = N/mm, vertical
    wL = loads_kpa["L"] * s * math.cos(th)
    wWd, wWu = wind_kpa[0] * s, wind_kpa[1] * s                        # normal to the roof (+ down)
    # unit load cases (N/mm): strong axis normal, weak axis down the slope
    sag = []
    x0 = overhang
    for sp in spans:
        sag += [x0 + sp * sag_frac * k for k in range(1, round(1 / sag_frac))]
        x0 += sp
    n_sp = len(spans)
    xs_int, x0_ = [], overhang
    for sp in spans[:-1]:
        x0_ += sp
        xs_int.append(x0_)
    zones = [(x - laps / 2, x + laps / 2, 2.0) for x in xs_int] if laps > 0 else []
    strong, xs_sup = continuous_line(spans, overhang, {"unit": 1.0}, nodes_extra=sag, stiff=zones)
    weak, _ = continuous_line(spans, overhang, {"unit": 1.0}, supports_extra=sag)
    X = strong["unit"]["x"]
    Ms, Vs, Ds = strong["unit"]["M"], strong["unit"]["V"], strong["unit"]["d"]
    Xw, Mw = weak["unit"]["x"], weak["unit"]["M"]
    # patterned live load runs
    pats = {"all": None}
    if live_patterns and n_sp > 1:
        pats.update(_patterns(spans, overhang, sag, stiff=zones))
    combos = {}
    for pname, pr in pats.items():
        Ml = Ms if pr is None else pr["M"]
        Vl = Vs if pr is None else pr["V"]
        tag = "" if pname == "all" else f" (L {pname})"
        combos[f"U1 = 1.4D + 1.7L{tag}"] = (1.4 * wD * math.cos(th), 1.7 * wL, Ml, Vl, 1.4 * wD + 1.7 * wL)
        combos[f"U2 = 0.75(1.4D + 1.7L) + 1.6W down{tag}"] = (1.05 * wD * math.cos(th) + 1.6 * wWd, 1.275 * wL, Ml, Vl,
                                                               1.05 * wD + 1.275 * wL)
    combos["U3 = 0.9D + 1.6W uplift"] = (0.9 * wD * math.cos(th) + 1.6 * wWu, 0.0, Ms, Vs, 0.9 * wD)
    phMx = PHI_B * sec.Mnx(lb)[0]                                    # reported: Lb = lb, Cb = 1
    # unbraced segments of the strong-axis check: between frames and sag rods (Cb from the moment diagram,
    # AISI S100-16 F2.1.1); the overhangs are cantilevers (Cb = 1)
    br = sorted(set(xs_sup + sag))
    segs = [(a, b, False) for a, b in zip(br[:-1], br[1:])]
    if overhang > 0:
        segs = [(0.0, br[0], True)] + segs + [(br[-1], br[-1] + overhang, True)]
    phMy = PHI_B * sec.Mny()
    phV = PHI_V * sec.Vn()
    # H2 at the supports: the local (fully braced) strength Mnxo = Se Fy
    phMxo = PHI_B * sec.Se_x(sec.Fy)[0] * sec.Fy
    def nsec(x):                                                       # sections acting at x: 2 inside a lap
        return 2.0 if any(z[0] - 1e-6 <= x <= z[1] + 1e-6 for z in zones) else 1.0
    NS = [nsec(x) for x in X]
    rows = []
    for name, (wn_other, wn_live, Ml, Vl, w_vert) in combos.items():
        # strong-axis moment = other loads (uniform all spans) * unit + live * pattern
        M = [wn_other * a + wn_live * b for a, b in zip(Ms, Ml)]
        V = [wn_other * a + wn_live * b for a, b in zip(Vs, Vl)]
        wpar = w_vert * math.sin(th)
        My_max = max(abs(v) for v in Mw) * wpar
        k = max(range(len(M)), key=lambda i: abs(M[i]))
        flex, seg = 0.0, None
        for xa, xb, cant in segs:                                       # each unbraced segment: own Lb and Cb
            pts_ = sorted((x, abs(m), n) for x, m, n in zip(X, M, NS) if xa - 1e-6 <= x <= xb + 1e-6)
            xx, mm = [a for a, _, _ in pts_], [b for _, b, _ in pts_]
            mmax = max(mm)
            if mmax <= 0:
                continue
            m_eff = max(b / n for _, b, n in pts_)                     # per section (laps: two sections)
            q = [float(np.interp(xa + f * (xb - xa), xx, mm)) for f in (0.25, 0.5, 0.75)]
            cb = 1.0 if cant else 12.5 * mmax / (2.5 * mmax + 3 * q[0] + 4 * q[1] + 3 * q[2])   # AISI F2.1.1
            r_ = m_eff / (PHI_B * sec.Mnx(xb - xa, cb)[0]) + My_max / phMy
            if r_ > flex:
                flex, seg = r_, (xa, xb, cb, mmax)
        # H2 at the supports
        h2 = 0.0
        for xsp in xs_sup:
            i = min(range(len(X)), key=lambda j: abs(X[j] - xsp))
            idx = [j for j in range(len(X)) if abs(X[j] - xsp) < 1.0]
            mv = max(abs(M[j]) for j in idx)
            vv = max(abs(V[j]) for j in idx)
            ns = nsec(xsp)
            h2 = max(h2, math.sqrt((mv / (ns * phMxo)) ** 2 + (vv / (ns * phV)) ** 2))
        rows.append(dict(combo=name, Mx=M[k] / 1e6, x=X[k], My=My_max / 1e6, V=max(abs(v) for v in V) / 1e3,
                         flex=flex, h2=h2, shear=max(abs(v) / n for v, n in zip(V, NS)) / phV,
                         seg=dict(x0=seg[0], x1=seg[1], Lb=seg[1] - seg[0], Cb=seg[2], M=seg[3] / 1e6)))
    # deflections (strong axis, service): unit-I deflection / I
    I = sec.Ix
    def dmax(w, region):
        best = 0.0
        for x, d in zip(X, Ds):
            if region(x):
                best = max(best, abs(d) * w / I)
        return best
    first, last = xs_sup[0], xs_sup[-1]
    span_region = lambda x: first <= x <= last
    ov_region = lambda x: x < first or x > last
    srv = []
    for lab, w, lim in (("L", wL, defl_limits[0]), ("D + L", (wD + wL) * math.cos(th), defl_limits[1]),
                        ("W uplift", abs(wWu), defl_limits[2])):
        srv.append((lab + " span", dmax(w, span_region), max(spans) / lim))
        srv.append((lab + " overhang", dmax(w, ov_region), 2 * overhang / lim))
    return dict(section=sec, phMx=phMx / 1e6, phMy=phMy / 1e6, phV=phV / 1e3, phMxo=phMxo / 1e6, rows=rows,
                service=srv, wD=wD, wL=wL, x=X, M_unit=Ms, supports=xs_sup, laps=zones)


def _patterns(spans, overhang, nodes_extra=(), stiff=()):
    """live load on odd / even spans only (unit, strong axis); stiff as continuous_line"""
    from Pynite import FEModel3D
    out = {}
    xs_sup = [overhang]
    for s in spans:
        xs_sup.append(xs_sup[-1] + s)
    total = xs_sup[-1] + overhang
    zx = [x for z in stiff for x in z[:2] if 0.0 <= x <= total]
    pts = sorted(set(([0.0, total] if overhang > 0 else []) + xs_sup + list(nodes_extra) + zx))
    for tag, keep in (("odd spans", 0), ("even spans", 1)):
        m = FEModel3D()
        m.add_material("s", E, G, NU, 0.0)
        m.add_section("p", 1.0, 1.0, 1.0, 1.0)
        for k, z in enumerate(stiff):
            m.add_section(f"z{k}", 1.0, z[2], z[2], z[2])
        for k, x in enumerate(pts):
            m.add_node(f"N{k}", x, 0.0, 0.0)
        names = []
        for k in range(len(pts) - 1):
            xm = (pts[k] + pts[k + 1]) / 2
            zi = next((i for i, z in enumerate(stiff) if z[0] - 1e-6 <= xm <= z[1] + 1e-6), None)
            m.add_member(f"E{k}", f"N{k}", f"N{k + 1}", "s", "p" if zi is None else f"z{zi}")
            names.append(f"E{k}")
        for k, x in enumerate(pts):
            is_sup = any(abs(x - s) < 1e-6 for s in xs_sup)
            m.def_support(f"N{k}", support_DX=(k == 1), support_DY=is_sup, support_DZ=True, support_RX=True,
                          support_RY=True)
        for k, e in enumerate(names):
            x0 = pts[k]
            sp_idx = next((j for j in range(len(spans)) if xs_sup[j] - 1e-6 <= x0 < xs_sup[j + 1] - 1e-6), None)
            if sp_idx is not None and sp_idx % 2 == keep:
                m.add_member_dist_load(e, "FY", -1.0, -1.0, case="L")
        m.add_load_combo("L", {"L": 1.0})
        m.analyze_linear(check_statics=False, sparse=False)
        M, V = [], []
        for e in names:
            mb = m.members[e]
            _, mm = mb.moment_array("Mz", 30, "L")
            _, vv = mb.shear_array("Fy", 30, "L")
            M += [-float(v) for v in mm]
            V += [float(v) for v in vv]
        out[tag] = dict(M=M, V=V)
    return out


def purlin_check(sec, span, spacing, slope_deg, loads_kpa, wind_kpa, lb, n_sag=2, defl_limits=(180, 120, 180)):
    """simple-span purlin, sag rods at span / (n_sag + 1) for the down-slope component (continuous over the sag rods:
    M = w l^2 / 10). loads_kpa: dict D (surface), L (plan); wind_kpa: (+ down, - up) net pressures normal to the roof.
    Combinations MR B.E. 2566 cl. 7. Returns rows of checks."""
    th = math.radians(slope_deg)
    s = spacing / 1e3
    Lm = span / 1e3
    wD = loads_kpa["D"] * s + sec.mass * 9.81e-3                      # kN/m along the purlin, vertical
    wL = loads_kpa["L"] * s * math.cos(th)
    combos = {"U1 = 1.4D + 1.7L": (1.4 * wD + 1.7 * wL, 0.0),
              "U2 = 0.75(1.4D + 1.7L) + 1.6W down": (1.05 * wD + 1.275 * wL, 1.6 * wind_kpa[0] * s),
              "U3 = 0.9D + 1.6W uplift": (0.9 * wD, 1.6 * wind_kpa[1] * s)}
    phMx, detx = sec.Mnx(lb)
    phMx *= PHI_B
    phMy = PHI_B * sec.Mny()
    phV = PHI_V * sec.Vn()
    rows = []
    for name, (wg, wn) in combos.items():
        w_norm = wg * math.cos(th) + wn                                    # normal to the roof (strong axis), + down
        w_par = wg * math.sin(th)                                          # down the slope (weak axis)
        Mx = abs(w_norm) * Lm ** 2 / 8
        My = w_par * (Lm / (n_sag + 1)) ** 2 / 10
        V = abs(w_norm) * Lm / 2
        rows.append(dict(combo=name, w_norm=w_norm, w_par=w_par, Mx=Mx, My=My, V=V,
                         flex=Mx * 1e6 / phMx + My * 1e6 / phMy, shear=V * 1e3 / phV))
    # deflections (service, strong axis, E of AISI)
    I = sec.Ix
    def d(w):
        return 5 * w * span ** 4 / (384 * E * I)                          # w N/mm
    srv = [("L", d(wL * math.cos(th)), span / defl_limits[0]),
           ("D + L", d((wD + wL) * math.cos(th)), span / defl_limits[1]),
           ("W uplift", d(abs(wind_kpa[1] * s - 0.0)), span / defl_limits[2])]
    return dict(section=sec, phMx=phMx / 1e6, phMy=phMy / 1e6, phV=phV / 1e3, det=detx, rows=rows, service=srv,
                wD=wD, wL=wL)
