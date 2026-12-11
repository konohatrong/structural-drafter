# CBFEM: component-based finite element model of steel connections

How a steel connection is modelled, checked and recorded by the component-based finite element method (CBFEM), the
method behind IDEA StatiCa Connection. Part A is a digest of the reference book with page references; Part B is the
office procedure (rules CB1 – CB12) for using CBFEM on a project; Part C is the checklist.

**Source.** Wald F., Šabatka L., Bajer M., Jehlička P., Kabeláč J., Kožich M., Kuříková M., Vild M.: *Component-based
finite element design of steel connections*, Czech Technical University in Prague, 2020, ISBN 978-80-01-06703-1
(online). The office copy is outside the repository: `G:\My Drive\##Textbook\Finite Element\component-based-finite-element-design-of-steel-connections.pdf`
(book page = PDF page − 2). The book is written to EN 1993-1-8 / EN 1993-1-5; the office designs to AISC 360-16 with
the φ factors of MR B.E. 2566 (see Part B, CB3). This file paraphrases; read the book for figures and equations.

Related: hand methods for end plates (AISC Design Guides 4, 16, 39) in `reference/SOURCES_STEEL_DETAILING.md` F – G;
base plates in `base_plates/`; welds and bolts as drawn in `STEEL_DETAILING_INSTRUCTION.md` S5 – S8.

---

## Part A. The method (digest)

### A1. Why CBFEM (Ch. 2, pp. 11 – 18)

- **Component method (CM)**, EN 1993-1-8: a joint is split into components (bolt rows, T-stubs, web panel, welds,
  anchors), each with resistance, stiffness and deformation capacity, then assembled. Accurate for the configurations
  it was derived for; internal force distribution is known only for those few geometries (p. 12).
- **Research FE models** (solids, true stress–strain, contact) reproduce tests but are too costly and too sensitive
  for daily design (p. 13).
- **CBFEM** sits between them: plates by shell FE with a design material model, the connectors (bolts, welds,
  anchors, concrete) by components whose resistance comes from the code. So any plate geometry is analysed, while the
  checks of connectors stay the code checks (Ch. 3).
- **Design strain limit** comes from EN 1993-1-5 Annex C: principal membrane strain 5 % (C.8(1)); partial factors as
  for the standard checks (C.9(2)) (p. 13).
- **Verification and validation (V&V)** (pp. 14 – 18): *verification* compares with accurate benchmark solutions
  (analytical or high-accuracy numerical); *validation* compares with tests, which scatter. Benchmarks go from simple
  to complex; give full input, a mesh study and, ideally, the asymptotic (Richardson / GCI) value. Never *calibrate*
  (tune inputs to hit a test result): it hides one error with another and worsens prediction elsewhere (p. 17).

### A2. Material (3.1, pp. 19 – 20)

- Steel: elastic – plastic with a slight hardening slope (EN 1993-1-5 Annex C), von Mises yield, design yield strength.
- Ultimate limit state of a plate not prone to buckling: **5 % principal membrane plastic strain**.
- Sensitivity is low: for an IPE 180 beam to HEB 300 column, a limit of 2 % to 8 % changes the moment resistance by
  less than 4 % (p. 19).

### A3. Plates and mesh (3.2, pp. 21 – 24)

- 4-node quadrilateral shells, 6 DOF per node, MITC4 (Mindlin, transverse shear), 5 Gauss–Lobatto points through the
  thickness, plasticity in each layer (p. 21).
- Mesh defaults and the recommended densities from the mesh studies:

| Part | Recommended mesh | Study (book) |
|---|---|---|
| Member flanges and webs | 8 elements over the cross-section height; element size 10 – 50 mm | IPE 220 / HEA 200, web panel governs (p. 22) |
| End plates | 16 elements over the section height (separate mesh) | p. 21 |
| T-stub flange | 16 elements over half the flange width | p. 23 |
| Slender stiffener (buckling) | 8 elements across the stiffener width | p. 23 |
| CHS member | 64 elements round the circumference | p. 24 |
| RHS member | 16 elements on the largest wall | p. 24 |

- Run a mesh sensitivity check for complex parts: stiffened panels, T-stubs, base plates (p. 21).

### A4. Contacts and welds (3.3 – 3.4, pp. 25 – 28)

- **Contact** between plates: penalty method, compression only, automatic detection; it drives force redistribution
  (prying, bearing of end plates) (p. 25).
- **Butt (CJP) welds**: plates joined directly by multi-point constraints (p. 26).
- **Fillet welds**: an elastoplastic weld element with the throat size, position and orientation between the plates,
  so stress peaks at weld ends redistribute plastically; checked by the code weld formulas (pp. 26 – 27). Without this
  element the peaks govern and the result is conservative.
- Weld deformation capacity is tuned to the code rules for welds to unstiffened flanges and long welds (EN 1993-1-8
  4.10 – 4.11, AISC 360-16 J2.2b); against tests it is very conservative for longitudinal welds and at the lower bound
  for transverse welds (pp. 27 – 28). Residual stress and shrinkage are not modelled.

### A5. Bolts, preload, anchors, concrete (3.5 – 3.9, pp. 29 – 37)

- **Bolt in tension**: nonlinear spring, initial stiffness k = E As / Lb; plastic strain in the thread only; the
  elastic limit, plastic stiffness and deformation capacity follow from the grade's Rm, Re and elongation A
  (ISO 898-1). For 8.8: Rm 830, Re 660 MPa, A 12 % (Table 3.5.1, p. 30).
- **Bolt in shear**: bilinear, stiffness and resistance per the code, yielding from 2/3 of the resistance, plastic
  deformation 3 × the elastic (p. 30).
- **Shear + tension**: the spring follows the code interaction (EN 1993-1-8 Table 3.4); three states: linear, plastic
  in tension, plastic in interaction (pp. 31 – 32).
- **Preloaded (slip-critical) bolts**: preload 0.7 fub As; the spring is practically rigid in shear up to the slip
  resistance (reduced by any applied tension), then bears as a normal bolt. The contact pressure history is not
  modelled (p. 33).
- **Anchor rods**: like bolts, fixed in the concrete; Lb = washer + base plate + grout + 8 d; concrete failure modes
  by EN 1992-4, steel by EN 1993-1-8. Rods with stand-off: bar fixed 0.5 d below the concrete surface and at mid-plate,
  buckling length 2 × the bar length (p. 34).
- **Concrete block**: compression-only contact on a Winkler–Pasternak foundation; bearing strength fjd on an effective
  area found by iteration and intersected with the area in compression from the FE result, so the check is
  mesh-independent; shear by friction, shear lug (bearing over the embedded lug, extra moment from the lever arm) or
  anchor bending (pp. 35 – 37).

### A6. Local buckling (3.10, pp. 38 – 39)

- A linear buckling analysis (LBA) gives αcr; the materially nonlinear analysis (MNA) gives αult,k (load factor to the
  first 5 % strain / characteristic resistance). Plate slenderness λp = √(αult,k / αcr), reduction ρ from
  EN 1993-1-5 Annex B (lowest of longitudinal, transverse, shear), resistance ρ αult,k / γM1.
- **Check buckling when αcr < 3.0**; above it the 5 % strain criterion governs (p. 39). No imperfections or
  second-order solution are needed in this procedure.

### A7. Stiffness, rotation capacity, joint in the global model (3.11 – 3.14, pp. 40 – 51)

- **M – φ curve** per connected member and per plane (p. 40); in a well-designed bolted eaves joint the web panel in
  shear gives the deformation capacity, and after 5 % strain in the panel the rotation rises quickly (pp. 40 – 42).
- **Bending stiffness**: the analysed member is free, all others fixed; the member's own flexibility is removed with a
  substitute 1-D model with a rigid node; initial stiffness Sj,ini = secant stiffness at 2/3 Mj,Rd (EN 1993-1-8
  6.3.1); Mj,Rd = 5 % strain or the first connector at its resistance (pp. 43 – 45). Underestimating stiffness is
  generally safe for resistance; CM tends to overestimate stiffness against tests (p. 43).
- **Rotation capacity**: no standard procedure; EN 1993-1-8 6.4.2 deemed-to-satisfy rules (web panel d/tw ≤ 69 ε;
  t ≤ 0.36 d √(fub/fy) for end plates; welded 0.025 hc/hb, at least 0.015 rad unstiffened) (p. 46).
- **Loads from the global model** (3.14): the frame model's node is a massless point; the CBFEM model is loaded at the
  ends of member segments, with the moment shifted to the real face: M_Ed,c = M_Ed − V_Ed · r (pp. 48 – 50). The
  hinge positions of the 1-D model and of the real joint must agree, or the joint is loaded with a moment it was never
  meant to carry (p. 51).

### A8. What the verification chapters show (Ch. 4 – 12)

Each study compares CBFEM with the component method (CM), the hollow-section failure-mode method (FMM), research FE
models (RM / ROFEM, solids or GMNIA shells validated on tests) or tests. "+" = CBFEM higher (less safe).

| Study (book pages) | Reference | Result | What it means for design |
|---|---|---|---|
| Fillet welds: lap, angle, fin plate (4.1 – 4.3, pp. 52 – 66) | CM directional method | 0 to −10 %; long parallel welds −6 to −10 % | conservative; grows with weld length |
| Beam-to-column welds (4.4, pp. 67 – 70) | CM | N, M within ±5 %; **shear on deep beams +12 to +16 %** (IPE 360: 391 against 350 kN; IPE 400: 461 against 399 kN) | the one weld case on the unsafe side: check web welds of deep beams by hand |
| Plate welded to an unstiffened flange (4.5, pp. 71 – 75) | CM beff | HEB −7 to −11 %; box −6 to +9 %; plate not thicker than the flange: about 20 % lower | shells ignore the plate thickness; expect CBFEM below the beff rule |
| T-stub in tension (5.1, pp. 76 – 84) | CM, RM (solid) | resistance mostly within 10 % (thin or wide flanges higher, membrane action, RM higher still); stiffness 181,818 against 484,727 kN/m (RM 197,400); deformation capacity 6.5 against 24.5 mm | verified only for tf ≥ 8 mm, p/db ≤ 20, m/db ≤ 5; CM stiffness is too high |
| Splices in shear, slip-resistant, shear + tension in bolts (5.2, 5.5, 5.6, pp. 85 – 103) | analytical (code) | within 5 – 7 % | bearing, tear-out and slip are checked bolt by bolt with the code formulas |
| End plate, minor axis; biaxial end plate (5.3 – 5.4, pp. 89 – 95) | CM, tests | resistance within 14 %; **stiffness CM 3.5 to 7 × CBFEM**, tests near CBFEM (RHS splice: CM 15,675, CBFEM 2,290, test 3,350 kN·m/rad) | do not classify a joint rigid on CM stiffness alone |
| Block shear (5.7, pp. 104 – 110) | ROFEM, EN, AISC 360-10, CSA | conservative for concentric connections; **can be unsafe for eccentric ones**; low for steels with high fu/fy | check eccentric block shear by hand (AISC J4.3) |
| End plate, four bolts per row (5.8, pp. 111 – 114) | tests (S450), CM, ROFEM | CBFEM / test 0.48 – 0.90; **flush plates 0.48 – 0.59**; CM lower still in most cases | CBFEM is very conservative on flush end plates (bilinear material, no hardening) |
| Single-sided gusset, CHS brace (5.9, pp. 115 – 120) | 6 tests, ROFEM | 90 – 113 kN against tests 92 – 112 kN; one case about 10 % over the test | the model rule (member type N-Vy-Vz, added V = N/10) belongs to that case only |
| Slender plates: haunch, web panel, web stiffener (6.1 – 6.3, pp. 121 – 135) | GMNIA shells, CM | haunch 9 – 24 % conservative; **web panel up to +11 %**; stiffener +2 to +6 % (Mcr about +10 %) | buckling cases sit near the limit on the unsafe side: keep margin |
| CHS joints T/Y, X, K (7.1, pp. 136 – 146) | FMM (prEN 1993-1-8:2020, ISO 14346) | within 11 – 13 %, mostly lower; **K joints up to +12 %** | resistance also capped at a joint deformation of 3 % d0; only inside the FMM validity range |
| RHS joints (7.2, pp. 147 – 156); plate to CHS (7.3, pp. 157 – 162) | FMM | within 12 – 13 % (two T joints higher); plate-to-CHS within 7 % | deformation cap 3 % b0; brace b/t, h/t ≤ 35 |
| RHS brace to I/H chord (7.4, pp. 163 – 170) | EN 1993-1-8 7.6 | axial −15 to +9 %; moment −8 to +15 % | root radius of the open section simplified |
| Column bases (8.1 – 8.4, pp. 171 – 195) | CM, EN 1992-4 | compression within 14 %; bending interaction mostly within 10 %; **pure tension with thin or large plates down to 69 % of CM** (prying) | CBFEM includes anchor prying; cone breakout often governs and is brittle |
| Web panel in shear, eaves joints (9.1 – 9.2, pp. 196 – 208) | CM | resistance within about 5 % (thin webs CBFEM 10 – 25 % higher: flanges share the shear); deformation capacity CM 242 against CBFEM 47 mrad | |
| Stiffness (10.1 – 10.3, pp. 209 – 219) | CM, tests | initial stiffness within about 1 – 10 % for the beam-to-column joints; **column base CM 29, CBFEM 6.3 MN·m/rad** (a test base 10 MN·m/rad) | bases are far less stiff than CM says; secant stiffness at Mj,Rd much lower than initial |
| Deformation capacity (11.1 – 11.2, pp. 220 – 228) | EN 1993-1-8 6.4 | procedure: plates to 15 % strain, welds held to 5 %, bolts to 1/4 of their elongation, repeated with 1.25 fy and 1.1 × 1.25 fy | the code's 0.015 rad for welded joints is conservative |
| Seismic prequalified joints (12, pp. 229 – 239) | EQUALJOINTS tests, CM | CM differs +10 to −27 % (CBFEM higher on deep joints: CM's fixed lever arm) | macro-components and full / equal / partial strength checked per joint |

Cautions on the source: several chapters' text disagrees with their own tables (4.4 percentages, 5.3, 9.2, 11.1 –
11.2) and some units are misprinted; quote the tabulated values, and re-check a value before relying on it.

---

## Part B. Office procedure (rules CB1 – CB12)

**CB1 – When to use CBFEM.** Use it for joints the hand methods do not cover (irregular geometry, several members,
stiffened panels, combined actions in 3-D, hollow sections outside the code limits) and as an independent check of a
hand design of an important joint. Standard joints (end plates within the AISC Design Guide 4 / 16 / 39 tested
ranges, shear tabs, base plates to Design Guide 1) are designed by hand first; CBFEM checks them. Where the two
differ by more than about 10 % on the governing item, find the reason before choosing (A8 lists the usual ones).

**CB2 – Software and version.** IDEA StatiCa Connection on the office PC (26.0 at the time of writing; the version
is recorded in every report). The book's method is the software's; any other tool must show the same components (shell
plates with a design material and 5 % strain limit, bolt / weld / anchor components checked by the code).

**CB3 – Code and resistance factors.** Thai law first (`docs` precedence; MR B.E. 2566): set the code to AISC 360-16
(IDEA "american"). The software applies the AISC φ factors; where MR B.E. 2566 caps a φ lower than AISC (for example
shear φv 0.90 instead of 1.00 for rolled webs), re-check the governing component by hand with the Thai φ, or reduce the
ratio limit accordingly, and say which on the report. EN-based results of the book are evidence for the method, not
design values.

**CB4 – Loads from the live model.** Member-end forces come from the analysis model named in the report (GEN NX
revision), every strength combination or a stated governing set, with the second-order forces of the direct analysis
method. Apply them at the segment ends with the moment moved to the connection face (A7, M_Ed,c = M_Ed − V r) and keep
the joint in equilibrium (bearing member + connected members). Hinges in the frame model must be where the real
connection is pinned (A7, p. 51); fix the frame model, not the joint, when they disagree.

**CB5 – Geometry.** Model the joint as it will be fabricated and drawn: plate sizes, bolt positions and gauges, hole
type, weld type and throat, stiffeners, cut-outs, grout. Members long enough for the end disturbance to fade (at least
about twice the section depth beyond the joint). One CBFEM model per joint type; record which drawn joints it covers.

**CB6 – Mesh.** Keep the defaults of A3 (8 elements over a member depth, 16 over an end plate) and run a mesh
sensitivity check (double the density) for T-stubs, base plates, stiffened panels and hollow-section walls. Report
the change; above about 5 % on the governing ratio use the finer mesh.

**CB7 – Components.**
- Bolts: pretensioned or snug-tight as specified on the drawings; slip-critical only where the drawings say so
  (A5).
- Welds: CJP as constraints; fillets with the plastic-redistribution weld element (A4). The weld sizes are the drawn
  ones.
- Anchor rods and concrete: grout thickness, concrete grade and edge distances as drawn; shear by friction, lug or
  rods as designed (A5; Design Guide 1 in `base_plates/`).

**CB8 – Acceptance criteria (ultimate limit state).**
- Hot-rolled plates: plastic strain ≤ 5 % (A2).
- Bolts, welds, anchors, concrete in bearing: utilisation ≤ 1.0 by the code formulas the software reports.
- Buckling: run the linear buckling analysis for every joint with slender parts (stiffeners, haunch webs, thin
  gussets); if αcr < 3 apply the reduced stress check (A6).
- Cold-formed and thin-walled parts are **not** validated in the software: use the buckling analysis and limit the
  von Mises stress to fy instead of relying on 5 % strain; prefer the AISI S100 hand check.
- Hollow sections: the resistance is also capped at a joint deformation of 3 % of the chord diameter or width, and
  the joint must lie inside the failure-mode validity range (A8, 7.1 – 7.2); outside it, test or validated research model.
- Hand checks always: weld shear on deep beam webs, block shear of eccentric connections, slender plates (CBFEM up to
  11 – 16 % unconservative there, A8); welds sized so they never govern.

**CB9 – Stiffness and the global model.** Read Sj,ini (secant to 2/3 Mj,Rd) for each moment connection and classify
it against the frame model's assumption (rigid, semi-rigid, pinned; AISC 360-16 B3.4 / EN 1993-1-8 5.2.2). If the
classification differs from the model, update the GEN NX model (spring or release) and rerun the joint with the new
forces; the frame and the joint must use the same assumption (A7). Never call a joint or a column base rigid on the
component-method stiffness alone: CM overestimated end-plate stiffness 3.5 – 7 times and a base 4.6 times (A8).

**CB10 – Serviceability and rotation.** Check the joint rotation where it matters (canopy edge, deflection-sensitive
finishes) from the M – φ curve. Rotation capacity, for plastic or seismic design only: the deemed-to-satisfy rules
(A7), or the book's capacity procedure (A8, Ch. 11: plates to 15 % strain, welds held to 5 %, bolts to 1/4 of their
elongation, repeated with 1.25 fy and 1.1 × 1.25 fy), agreed with the engineer first.

**CB11 – Records.** Save the model (`.ideaCon`) in the project `03 FEA` folder named with the joint mark and the
analysis revision (for example `C1 apex B2 - r23.ideaCon`); export the report (PDF) to `05 Calculation`; list in the
calc: software version, code and φ treatment (CB3), load source (model revision, combinations), mesh study (CB6),
governing item and ratio, stiffness class (CB9). Drawings take sizes from the calc, never from the CBFEM screen.

**CB12 – Automation.** IDEA StatiCa's Connection REST API (service `IdeaStatiCa.ConnectionRestApi.exe`,
`http://localhost:5000`, API 4.0 in version 26.0) opens an `.ideaCon` or imports an IOM (OpenModelContainer XML);
version 26.0 cannot add plates, bolts or welds one by one through the API (26.1 / API 5.0 can). Loads go in as member-end
effects (N, Vy, Vz, Mx, My, Mz in N and N·m). A script that writes a joint must read the model back and compare it with
its input, as the GEN NX scripts do (`midas/MIDAS_GEN_NX_INSTRUCTION.md`), and must not store the licence or API keys.

---

## Part C. Checklist for a CBFEM joint check

1. Hand method done first for a standard joint; the configuration and its tested range noted (CB1). Expect CBFEM
   well below the hand value on flush end plates (A8, 5.8) and explain the difference.
2. Software version and code recorded; Thai φ treatment stated (CB2, CB3).
3. Forces from the named model revision, at the connection face, all governing combinations; hinge positions agree
   with the frame model (CB4).
4. Geometry equals the drawing: plates, bolts, holes, welds, stiffeners (CB5).
5. Mesh study for T-stubs, base plates, stiffened panels, hollow sections (CB6).
6. Bolts pretension / slip as specified; welds as drawn; anchors and grout as drawn (CB7).
7. Strain ≤ 5 %, connectors ≤ 1.0, buckling (αcr) checked, cold-formed and hollow-section limits applied (CB8).
8. Stiffness classified and matched with the global model (CB9).
9. Model and report saved with the joint mark and model revision; the calc lists the governing item (CB11).
