# Modelling from Drawings → Live MIDAS GEN NX

> **Copied** from [`konohatrong/midas_API`](https://github.com/konohatrong/midas_API/tree/b4155ac/modeling-guide) (`modeling-guide/`, commit b4155ac, 2026-10-04) into this repository's `midas/` folder, unchanged except this note. Paths such as `pilot project/…` name that repository; the map is in [`midas/README.md`](../README.md).

A field guide for turning a **structural plan DXF** (plus the **architectural plan** and the
**detail/schedule PDF**) into an analytical model written **directly into a live MIDAS GEN NX
session over the MAPI**, one level at a time, with a verification gate before every write.

It captures the method proven on the Samut Songkhram **fire station (Building B)**, 2026-09:
26 columns, 5 beam levels, one curved corner beam on two levels, an annex at a split level,
and 4,775 slab plates meshed with Auto-mesh. The guide is written generically; fire-station
values are given as worked examples.

> **Security.** The MAPI key is a credential. Pass it only as a command-line argument
> (`sys.argv[1]`). Never write it into a file, doc, log, commit or memory.

---

## The pipeline

```
 DXF structural plan ─┐
 Detail / schedule PDF├─► 1 INTAKE ──► 2 GRID + COLUMNS ──► 3 BEAMS ──► 4 CURVES → CHORDS
 AR plan PDF ─────────┘      │                                                │
                             ▼                                                ▼
                     drawing review            5 VERIFY (offline sheet + checks + user "Go")
                     decision list                        │
                                                          ▼
                                     write ONE level to live MIDAS → read back → next level
                                                          │
                                                          ▼
                             6 SLABS (Auto-mesh) ──► 7 ROOM FUNCTIONS (AR plan) → loads
```

Every arrow into MIDAS goes through the gate in [05](05_PRE_MODEL_VERIFICATION.md). Nothing
reaches the live model until it has (1) passed the automatic checks, (2) been drawn on a
review sheet over the original drawing, and (3) been accepted by the engineer.

## The guides

| # | File | What it covers |
|---|---|---|
| 1 | [01_DRAWING_INTAKE.md](01_DRAWING_INTAKE.md) | Reading the DXF (layers, xrefs, several plans on one sheet, displaced copies), the schedule PDF, the AR plan PDF; the first review and the decision list |
| 2 | [02_GRID_AND_COLUMNS.md](02_GRID_AND_COLUMNS.md) | Grid from the xref, column detection from dynamic blocks, snapping to grid, levels from SFL tags, column tops, ID scheme, first MIDAS write |
| 3 | [03_BEAM_LAYOUT.md](03_BEAM_LAYOUT.md) | Beam centrelines from MLINE and edge pairs, mark assignment, snapping and clustering, junction splitting, mark inference, trimmer removal, connectivity |
| 4 | [04_CURVED_BEAMS.md](04_CURVED_BEAMS.md) | Arc recovery from polyline bulges, centreline, choosing the chord count (sagitta), node snapping, reuse on other levels |
| 5 | [05_PRE_MODEL_VERIFICATION.md](05_PRE_MODEL_VERIFICATION.md) | The review sheet, the 5-check independent verification, pre-write and post-write checks, backups, the per-level loop |
| 6 | [06_SLAB_AUTOMESH.md](06_SLAB_AUTOMESH.md) | Slab panels from the beam graph, openings, cantilevers without edge beams, Auto-mesh payload and pitfalls, slab verification, groups |
| 7 | [07_AR_PLAN_ROOM_MAPPING.md](07_AR_PLAN_ROOM_MAPPING.md) | Mapping room functions from the architectural plan onto the slab plates, live load classification |
| 8 | [08_PILE_SUPPORTED_FLAT_SLAB.md](08_PILE_SUPPORTED_FLAT_SLAB.md) | Ground floor on piles: flat slab with drop panels, pile stubs, 8-node rigid zones, ground beams, gutter strip. **Staged build** (beams → outlines → piles → slab → drops / strip, one revision each; §2A) and the zone method; the verification; BANWA 2 example |
| – | [DECISION_LOG_TEMPLATE.md](DECISION_LOG_TEMPLATE.md) | The questions every project has to answer before modelling, with the fire-station answers as an example |

The analysis-and-report side (loads, combinations, results, docx report) is in
[`pilot project/wind load generator/docs/CALC_REPORT_GENERATION.md`](../calc-report/CALC_REPORT_GENERATION.md).

## Folder layout

```
modeling-guide/
├── README.md                     this index
├── 01_…07_*.md                   topic guides
├── DECISION_LOG_TEMPLATE.md      questions to settle before modelling
├── img/                          figures used in the guides (fire-station examples)
└── scripts/fire_station/         archived reference scripts, by stage (see its README)
```

## Conventions used throughout

| Item | Convention |
|---|---|
| Units | DXF in **mm**; all processing in mm; MIDAS written in **m** (divide by 1000 at the write step only) |
| Origin | Grid 1 / grid F intersection = (0, 0). X along number grids, Y along letter grids |
| Column position | On the grid intersection (construction offsets removed for analysis) |
| Beam line | Beam centreline; slabs at the **beam level**, not the local SFL step |
| Level of a floor | The typical SFL of the plan (majority of level tags); local drops ignored |
| Work unit | One level per write. The engineer reviews and says "Go" for each |
| Intermediate data | JSON per stage (`fs_colmodel.json`, `fs_beammodel.json`, `fs_slab_<L>.json` …) so every stage can be re-run offline |

## Reference implementation (fire station)

The scripts that implemented this guide are archived in
[`scripts/fire_station/`](scripts/fire_station/README.md), one folder per stage
(`01_intake` … `09_checks_report`), with the run order, which scripts write to the live model,
and the project values to change for another building. The guides name the scripts so the
logic can be traced.

![Finished fire-station model in MIDAS](img/06_model_iso_midas.png)

## Technique log (append new techniques here)

Add one line per new technique or pitfall, with the date and the guide it was folded into.

| Date | Technique / pitfall | Guide |
|---|---|---|
| 2026-09-24 | Guides moved to `modeling-guide/`; scripts archived by stage; figures added | – |
| 2026-09-23 | Grid bubbles and grid lines live inside the grid **xref block**, not in modelspace | 02 |
| 2026-09-23 | Dynamic column blocks: size from **visible** entities only | 02 |
| 2026-09-23 | MLINE centreline needs the **justification** shift (top / zero / bottom) | 03 |
| 2026-09-23 | Curved beams are **bulged LWPOLYLINEs**; reading vertices only gives a false straight chamfer | 04 |
| 2026-09-23 | A plan can hold a **displaced copy** of a bay; detect and transform back before tracing | 01 |
| 2026-09-24 | Auto-mesh: split the boundary at every panel vertex **before** meshing any panel (no hanging nodes) | 06 |
| 2026-09-24 | Cantilever slab with no edge beam: temporary edge lines → mesh → delete the lines | 06 |
| 2026-09-24 | `PUT /db/GRUP` merges `E_LIST`; delete and re-PUT to remove members | 06 |
| 2026-09-24 | Thai text in the AR PDF does not extract; read the pages as images and key zones to the grid | 07 |
| 2026-10-07 | Auto-mesh voids (inner loop, `MESH_INNER_DOMAIN` false), interior nodes / lines as `"OPTION":"User"`, drop panels meshed after the slab through the reserved nodes; `/db/RIGD` format | 06 §4.1 |
| 2026-10-07 | A seam keeps its nodes only for the same (or a larger) mesh size: a 0.40 mesh split every 0.50 m seam piece | 08 §6.1 |
| 2026-10-07 | Big floor in zones, one model revision each (`SAVEAS`), a snapshot after each as the next zone's reference; seams kept until both sides are meshed | 08 §2 – §3 |
| 2026-10-08 | Snap new lines to the existing nodes of a meshed beam (set-back beam 1.25 → 1.20, gutter strip 1.6 → 2.0) | 08 §5.2 |
| 2026-10-08 | Check every support type before the first zone: drops over columns with no ground beam were missed and the floor was rebuilt | 08 §8 |
| 2026-10-08 | Opening by deleting the plates inside it, then its loose nodes by ID; checks exempt the beams beside it in every zone | 08 §5.3 |
| 2026-10-08 | Staged build over the whole floor (beams → outlines → piles → slab by region → drops / strip → links); no seams | 08 §2A |
| 2026-10-08 | Local refinement: pre-split the drop / strip outline at 0.20 in a 0.40 slab; drops 0 % under 45 deg (0.40: 11 %) | 08 §2A, 06 §4.1 |
| 2026-10-08 | Pre-split with ceil(L / size); re-read NODE after each mesh call; compare coordinates at 4 decimals | 08 §2A |
| 2026-10-16 | Steel code check through the API (RPM r01). `PUT /db/DSTL` `{"DGNCODE": "AISC(15th)-LRFD16"}` sets the code; the reply warns that the design parameters must be redefined. `PUT /db/LENG` sets the unbraced lengths per element: LY, LZ, LB, LT, bNOTUSE, bAUTOCALC. `POST /post/STEELCODECHECK` `{"Argument": {}}` runs the check and returns vSECT and vELEM, each with RAT, SLN, DEF and DEFA. A reopened model must be analysed again first: the check answers "Please perform analysis". GEN NX checks by member (`/db/MEMB`, its assignment of collinear elements) and reports the member's first element. `POST /post/TABLE` `STEELMEMBERDESIGNFORCES` gives the forces it used. MIDAS's online JSON manual (support.midasuser.com, JSON Manual section) lists these; the `/DESIGN/STEEL/<code>/...` family is published for KDS only (project `04 Code\model\design_check.py`) | MIDAS instruction M5, M10 |
| 2026-10-16 | 3-D member-verification model of steel stairs from the drawing data (RPM stairs C, F1, F2, r01): only the stringers and knee brackets modelled. `DBUSER` shapes `C` and `H` with `vSIZE` [H, B1, tw, tf1, B2, tf2, r1, r2]. Struts as `TRUSS`. A stringer seated on a bracket arm is a `RIGD` link from the arm node (master) to the stringer node 200 mm above, `DOF` 111100 / 111010 (translations plus the stringer's own torsion; a bolted seat, not a moment joint). Fin-plate ends use `DOF` 111000. Joins between stringers are named per stair, never found by proximity: a proximity rule joined a leg end beside a corner by mistake. Non-modelled members (treads, joists, end beams) enter as `BMLD` line loads, flights with `USE_PROJECTION` true. Written into an empty model after a read-only probe, `SAVEAS` first, every table read back; forces checked with the calc's own capacity functions (project `04 Code\model\stairs_model.py`) | MIDAS instruction M4, M6, M10 |
| 2026-10-12 | 2-D frame from a calc script (BCR carports): `STYP` 1 (X-Z plane), `MATL` from the database (`P_TYPE` 1, `JIS(S)` / `STK400`, E 205 GPa), CHS as `DBUSER` shape `P` with `vSIZE` [D, t], purlin loads as `CNLD`, steel combinations `LCOM-STEEL` with `ANAL` `ST`; base reactions checked against the calc's own solver (project `04 Code\model\build_model.py`) | MIDAS instruction M10 |
| 2026-10-18 | Material / section / thickness IDs by block (1xx RC column, 2xx RC beam, 3xx steel column / stub, 4xx steel beam; thickness 1xx general slab) and section names per mark (`B1 - 250x600`, `C1 - 300x300`, `SB2 - H 100x100x6x8 - 17.2 kg/m`, RHS / SHS / CHS with kg/m, `<mark> - TBC`) - user rule, NSO prototype (`number_sections`) | MIDAS_GEN_NX_INSTRUCTION M3 |
| 2026-10-18 | Section names are limited to 28 characters: a longer one makes GEN NX refuse the whole `SECT` table (the tables before it stay); steel names written without spaces (`SB1-H300x150x6.5x9-36.7kg/m`); a rejected first write resumed in the same saved file once the open model holds only the script's own IDs (NSO r01, `gen_r01.py write <key> --resume`) | MIDAS_GEN_NX_INSTRUCTION M3, M5 |
| 2026-10-18 | Section stiffness scale factors (`SECF`, cracked Ixx / Iyy / Izz) belong to the section **ID**: a regrouping that renumbers or deletes sections moves or drops them silently; GEN NX itself reports nothing and every read-back of `SECT` / `ELEM` is equal. Found by reopening each file from disk and re-analysing it unchanged (results repeat), then diffing every `/db` table of two revisions (NSO r06 - r09, `r1_check.py`, `r1_tables.py`, `r1_secf.py`) | MIDAS_GEN_NX_INSTRUCTION M5 |
| 2026-10-18 | Floor plates mapped offline on the written model's beam centre lines (faces of the beam graph against the plan slab: slab / partial / opening / no slab, cantilevers clipped to their supporting beam line, the engineer's no-slab faces by a point), then Auto-mesh panel by panel with the fire-station checks; a beam split twice by two cantilevers handled by re-reading between preparations (NSO r02: 4 677 plates, all checks passed; project `slab_map.py`, `slab_build.py`) | 06 |
| 2026-10-22 | A revision edited into the next by ID (RPM r01 -> r02, F1 mid landing on columns): open the file, prove it is that revision against its read-back snapshot, diff the live tables against the builder's payload, gate on the expected parts, save as the new revision, write only the differences (rigid-link masters rewritten whole, groups by name), read back = payload; the builder reserves removed IDs and numbers new items last. Pitfalls: design members (`MEMB`) keep element numbers and mixed arm / strut elements after a renumbering (rebuild them before the code check); every `/view/CAPTURE` active set stays in the model as a `TEMP_DATA : Active n` group (project `modify_model.py`, `design_check.py arm_members`) | MIDAS_GEN_NX_INSTRUCTION M4.2, M5 |
| 2026-12-02 | GEN NX 2027 v1.1 release note read: DPT 1311 wind and DPT 1301/1302-61 seismic loads now through the API, manual key names corrected, punching / storey / surface-spring results fixed since v2.1; the M5 behaviours stand until probed on the new version | `api/GEN_NX_RELEASES.md`, MIDAS_GEN_NX_INSTRUCTION M2.4, M10.7 |
