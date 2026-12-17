"""
portal.aisc: AISC 360-16 LRFD checks of a rolled H member (doubly symmetric I, bending about the strong axis with
axial force), with the resistance factors capped by Thai law (user, 2026-12-01: "AISC LRFD SS400 with load
combination prescribe in TH").

Basis
    MR B.E. 2566 cl. 8 (steel): phi = 0.90 compression, flexure, shear; 0.90 / 0.75 tension yield / rupture.
        AISC G2.1(a) phi_v = 1.00 for rolled I webs is therefore taken as 0.90.
    MOI notification B.E. 2567 cl. 6(2)(c): hot-rolled steel by LRFD to an accepted standard (AISC 360-16), with the
        phi of MR B.E. 2566.
    TIS 1227-2558 Table 12: SS400 Fy 245 MPa (t <= 16 mm), 235 MPa (t > 16 mm), Fu 400 MPa.
    AISC 360-16: B4.1 (element slenderness), E3 + E7 (compression, slender elements by effective width), F2 / F3
        (flexure: compact web; compact, noncompact or slender flange; LTB with Cb), G2.1 (shear), H1.1 (interaction).
Units N, mm, MPa. Section properties from drafter.tis_sections.properties (cm -> mm here).
"""
import math

from drafter.tis_sections import properties, section

E = 200_000.0
PHI_C = PHI_B = PHI_V = PHI_TY = 0.90                                 # MR B.E. 2566 cl. 8


def fy_ss400(t):
    """TIS 1227-2558 Table 12: SS400 minimum yield, by thickness"""
    return 245.0 if t <= 16.0 else 235.0


def fy_q355b(t):
    """GB/T 1591-2018 Table 7: Q355B minimum upper yield strength ReH, by thickness (t <= 100)"""
    return 355.0 if t <= 16.0 else 345.0 if t <= 40.0 else 335.0 if t <= 63.0 else 325.0


def fy_uncertified(t):
    """MOI notification B.E. 2567 cl. 27(1)(b) (pp. 17 - 18): sections without TIS compliance, Fy <= 235 MPa
    (t <= 40 mm) unless test results certified by a reliable institution are submitted"""
    return 235.0


GRADES = {"SS400": fy_ss400, "Q355B": fy_q355b, "Q355B (uncertified, MOI cl. 27: Fy 235)": fy_uncertified}


class HSection:
    """a TIS / JIS rolled H in N, mm with the AISC quantities the checks need"""

    def __init__(self, name, fy=None):
        s, p = section(name), properties(name)
        self.name = name
        self.d, self.bf, self.tw, self.tf = s["dims"]
        self.r = s["r"]
        self.mass = s["mass_kg_m"]
        self.A = p["area_cm2"] * 1e2
        self.Ix, self.Iy = p["Ix_cm4"] * 1e4, p["Iy_cm4"] * 1e4
        self.rx, self.ry = p["ix_cm"] * 10, p["iy_cm"] * 10
        self.Sx, self.Sy = p["Zx_cm3"] * 1e3, p["Zy_cm3"] * 1e3       # elastic (TIS "Z")
        self.Zx, self.Zy = p["Zpx_cm3"] * 1e3, p["Zpy_cm3"] * 1e3     # plastic
        self.J, self.Cw, self.h0 = p["J_cm4"] * 1e4, p["Cw_cm6"] * 1e6, p["h0_cm"] * 10
        self.Fy = fy or fy_ss400(max(self.tf, self.tw))
        self.h = self.d - 2 * self.tf - 2 * self.r                    # web clear height between fillets (B4.1b)
        self.lam_f = self.bf / (2 * self.tf)
        self.lam_w = self.h / self.tw

    # ------------------------------------------------------------------ B4.1 classification
    def flange_class_flexure(self):
        e = math.sqrt(E / self.Fy)
        lp, lr = 0.38 * e, 1.0 * e                                    # Table B4.1b case 10
        return "compact" if self.lam_f <= lp else "noncompact" if self.lam_f <= lr else "slender"

    def web_compact_flexure(self):
        return self.lam_w <= 3.76 * math.sqrt(E / self.Fy)            # Table B4.1b case 15

    # ------------------------------------------------------------------ E: compression
    def _ae(self, fcr):
        """E7 effective area at stress Fcr (flange: unstiffened case 1; web: stiffened case 5)"""
        ae = self.A
        for b, t, lam_r, c1, n in ((self.bf / 2, self.tf, 0.56, 0.22, 4), (self.h, self.tw, 1.49, 0.18, 1)):
            lr = lam_r * math.sqrt(E / self.Fy)
            lam = b / t
            if lam > lr * math.sqrt(self.Fy / fcr):
                c2 = (1 - math.sqrt(1 - 4 * c1)) / (2 * c1)
                fel = (c2 * lr / lam) ** 2 * self.Fy                  # E7-5
                be = b * (1 - c1 * math.sqrt(fel / fcr)) * math.sqrt(fel / fcr)   # E7-3
                ae -= n * (b - be) * t
        return ae

    def phi_pn(self, lcx, lcy):
        """design compressive strength (N), flexural buckling about both axes (E3, E7); returns (phiPn, detail)"""
        slender = max(lcx / self.rx, lcy / self.ry)
        fe = math.pi ** 2 * E / slender ** 2                          # E3-4
        if self.Fy / fe <= 2.25:
            fcr = 0.658 ** (self.Fy / fe) * self.Fy                   # E3-2
        else:
            fcr = 0.877 * fe                                          # E3-3
        ae = self._ae(fcr)
        return PHI_C * fcr * ae, dict(KL_r=slender, Fe=fe, Fcr=fcr, Ae=ae)

    def phi_pt(self):
        return PHI_TY * self.Fy * self.A                              # D2(a) gross yielding (no holes in the member)

    # ------------------------------------------------------------------ F: flexure, strong axis
    def lp_lr(self):
        rts = math.sqrt(math.sqrt(self.Iy * self.Cw) / self.Sx)        # F2-7
        lp = 1.76 * self.ry * math.sqrt(E / self.Fy)                  # F2-5
        jc = self.J / (self.Sx * self.h0)
        lr = 1.95 * rts * E / (0.7 * self.Fy) * math.sqrt(jc + math.sqrt(jc ** 2 + 6.76 * (0.7 * self.Fy / E) ** 2))
        return lp, lr, rts

    def phi_mn(self, lb, cb=1.0):
        """design flexural strength (N.mm) about the strong axis over an unbraced length lb (F2 / F3)"""
        if not self.web_compact_flexure():
            raise ValueError(f"{self.name}: noncompact web in flexure (F4) not covered")
        mp = self.Fy * self.Zx
        lp, lr, rts = self.lp_lr()
        if lb <= lp:
            mltb = mp
        elif lb <= lr:
            mltb = min(mp, cb * (mp - (mp - 0.7 * self.Fy * self.Sx) * (lb - lp) / (lr - lp)))   # F2-2
        else:
            jc = self.J / (self.Sx * self.h0)
            fcr = cb * math.pi ** 2 * E / (lb / rts) ** 2 * math.sqrt(1 + 0.078 * jc * (lb / rts) ** 2)   # F2-4
            mltb = min(mp, fcr * self.Sx)
        cls = self.flange_class_flexure()
        mflb = mp
        if cls != "compact":                                          # F3.2 compression flange local buckling
            e = math.sqrt(E / self.Fy)
            lpf, lrf = 0.38 * e, 1.0 * e
            if cls == "noncompact":
                mflb = mp - (mp - 0.7 * self.Fy * self.Sx) * (self.lam_f - lpf) / (lrf - lpf)   # F3-1
            else:
                kc = min(0.76, max(0.35, 4 / math.sqrt(self.lam_w)))                     # F3 note
                mflb = 0.9 * E * kc * self.Sx / self.lam_f ** 2                           # F3-2
        return PHI_B * min(mltb, mflb), dict(Lb=lb, Cb=cb, Lp=lp, Lr=lr, Mp=mp, flange=cls,
                                             governs="LTB" if mltb < mflb else ("FLB" if cls != "compact" else "yield"))

    # ------------------------------------------------------------------ G: shear
    def phi_vn(self):
        aw = self.d * self.tw
        kv = 5.34
        if self.lam_w <= 2.24 * math.sqrt(E / self.Fy):
            cv1 = 1.0                                                  # G2.1(a); phi 1.0 capped to 0.90 (MR 2566)
        elif self.lam_w <= 1.10 * math.sqrt(kv * E / self.Fy):
            cv1 = 1.0
        else:
            cv1 = 1.10 * math.sqrt(kv * E / self.Fy) / self.lam_w     # G2-4
        return PHI_V * 0.6 * self.Fy * aw * cv1


def cb_factor(m_abs_max, ma, mb, mc):
    """AISC F1-1 (Rm = 1): absolute moments, maximum and at the quarter points of the unbraced segment"""
    if m_abs_max <= 0:
        return 1.0
    return min(3.0, 12.5 * m_abs_max / (2.5 * m_abs_max + 3 * ma + 4 * mb + 3 * mc))


def interaction(pr, phi_pn, mr, phi_mn, phi_pt=None):
    """H1-1a / H1-1b; pr > 0 compression, < 0 tension (then phi_pt); returns the ratio"""
    pc = phi_pn if pr >= 0 else phi_pt
    a = abs(pr) / pc
    return a + 8 / 9 * mr / phi_mn if a >= 0.2 else a / 2 + mr / phi_mn
