# Floor Plan Drawing Instruction: pile, foundation, floor, roof-deck and roof plans

Status: **draft for the engineer's review**, written 2026-10-04 before the SSK plans are drafted (user: "make
instruction for floor plan drawing first; write everything: detail, linetype, scale, weight, plot style, annotation
style"). Rules marked open in FP18 wait for the engineer's decision.

**Scope.** Structural plans of buildings, level by level: pile plan, foundation plan, ground and upper floor plans,
roof-deck and roof plans, at 1:100 (enlarged parts at 1:50), on A1 project sheets. Material-neutral where it can be:
reinforced-concrete content follows `docs/concrete/RC_DRAWING_RULES_EIT-011006-19.md` §14, steel members in a plan
follow `docs/steel/STEEL_DETAILING_INSTRUCTION.md` S1.

**Companions.** EIT digest (`DRAWING_STANDARD_EIT-011006-19.md`: §7 grids, §8 dimensions, §9 levels, §10 marks, §11
callouts, §19 office conventions); `ANNOTATION_ALIGNMENT_GUIDE.md` (where notes and leaders go); `SYMBOLS.md` (every
symbol); `DRAWING_PRODUCTION.md` (pipeline and checks).

**Source of each rule** (precedence: `AGENTS.md` §1):

| Mark | Source |
|---|---|
| [USER] | The engineer's instruction, dated |
| [OFFICE] | Read from the office's own current set: SSK `ST-Plan-อาคารกองศึกษา ฉบับแก้ไข 090969.dwg` (layers, styles, blocks, legend table in its model space) |
| [EIT] | EIT 011006-19 text or figures, through the digest |
| [REC] | Recommendation of this instruction, to be confirmed by use |

**Worked example:** job SSK (Samutsongkram office building 2, outside the repository: `G:\My Drive\Works\20260318 -
Samutsongkram Building Office\Drafter`). Its review of 04/10/2026 is the source of the "never" rules in FP2 – FP15.

---

## FP0. Project settings: decide first, keep in one place

Every value below is **project data**: it lives in the project's `04 Code\project.py` and is summarised in
`PROJECT.md` §3 (`PROJECT_WORKFLOW.md`; SSK, started before the template: `Drafter\project.py`), and nothing
else retypes it. Ask the engineer for any value the project has not fixed.

| Setting | SSK value | Rule |
|---|---|---|
| Paper | A1, 841 × 594 mm | FP2 |
| Plan scale | 1:100 (enlarged parts 1:50) | FP1.3 |
| Plot style | `STRUCT-A1-A2.ctb` (`G:\My Drive\##Workset_Autocad\Structology\Plot Style\`) | FP3 [USER 2026-10-04] |
| LTSCALE | **45 on A1 paper, 30 on A2 paper**, PSLTSCALE 0, entity ltscale 1, acadiso linetypes | FP4 [USER 2026-10-04] |
| **Text font** | **`cordia.shx`, width factor 0.90** | FP6. **The font is a project setting: it may change from project to project at the engineer's choice** [USER 2026-10-04]. Never hard-code a font in shared code |
| Text height | **2.00 mm plotted** (200 in model at 1:100) | FP6 [USER 2026-10-04] |
| Architectural background | Current AR plan, **colour 9** | FP15 [USER 2026-10-04] |
| Units of dimensions and levels | **open, D1** (SSK sets use metres) | FP11, FP12 |
| Grid | `project.GRID_X / GRID_Y` (SSK: 1 – 15 and A – D) | FP8 |
| Levels and finish allowance | AR FFL − ST SFL = `project.FINISH` (SSK 50 mm) | FP11 |
| Member numbering | One system per project (EIT §10.2) | FP10 |
| Drawing numbers | Project series (SSK: S1-01 …) **open, D4** | FP2 |

---

## FP1. The plan set

### FP1.1 Which plans, in what order [EIT, RC §14]
1. Pile plan (when piles are not shown on the foundation plan).
2. Foundation plan: footings, piles, ground and tie beams, lift pits.
3. Ground floor plan (its beams are the ground beams of a slab on beams).
4. Each upper floor plan, bottom up.
5. Roof-deck plan, then roof plan (and lift overrun, water tank slabs, canopies at the level where they are cast).

One plan per structural level. A level with two slab heights (a step, a mezzanine, a double-height void) is one plan
with step and void symbols (FP9.5, FP11.3), not two plans.

**A partial roof or level of its own framing gets its own plan, the rest of the building in grey** (user, 2026-10-18,
NSO markup of A27: "please separate lower roof plan as individual plan (when we focus lower roof part we leave others
part as grey (color 8.)) for make clear drawing presentation"). A lower roof, canopy or deck framed below the next
floor (its own beams, rafters, stubs, purlins) is not drawn on that floor's plan: it has a plan of its own at its
level, in the level order of the list above, and the floor plan above it shows only its own floor (a column that ends
at the lower level leaves the floor plan). On that plan the subject is drawn as usual and every other part of the
building - the floor slab edges and beams above it, the columns not carrying it - is drawn in colour 8 for reference,
with a legend row for the grey and a note naming the plan that shows those parts. Same grid and column positions as
the other plans (FP1.2).
- **RC beams and steel roof on two plans** (user, 2026-10-18, NSO markup of A28: "show separate lower RC roof beam and
  structural steel for roof supported"), as for the main roof (FP13.5): a beam plan (the RC beams, the columns ending
  there, the stubs starting there, marked) and a steel roof framing plan (rafters, purlins, roof edge, the stubs as
  supports under the rafters), each with the other's members grey.
- A partial plan may be **cropped to the rows it covers plus one bay of grey context** so the pair fits one A1 sheet
  (`grid(..., gy=...)`: only those rows drawn and dimensioned).
Worked example: NSO 3102 A29, LOWER ROOF BEAM PLAN and LOWER STEEL ROOF FRAMING PLAN, rows D - A
(`nso_plans.columns("LR" / "LF")`, `draw_grey`).

### FP1.2 Plans on a sheet [OFFICE]
- Up to **two plans per A1 sheet**, one above the other, as SSK S1-02 and S1-03 do. A long building at 1:100 fills
  the width; a third plan never fits.
- **The plan is centred on its sheet** (user, 2026-11-19, NSO markup of A64: "all plan align middle center"). The
  plans of the sheet, their titles and the legend and table under them form one block, centred across the drawing
  area (frame to title strip) and up and down. Two plans on a sheet keep grid 1 in line; their common extent is
  centred. This replaces the older rule that put grid 1 / grid A at one paper position on every sheet (2026-10-17).
  Worked example: NSO `nso_sheets.build` (`legend_h`, `table_h`).
- Plans are drawn in model space at full size (1 unit = 1 mm) and each plan has its own model-space place; the sheet
  shows it through a viewport at 1:100, or the plan is drawn at sheet position for a model-space sheet. Never move,
  rotate or rescale one plan relative to its grid.
- A sheet with one plan does not enlarge the plan to fill the sheet.

### FP1.3 Scale [EIT §5]
- Plans 1:100. An enlarged part (stair core, lift pit, a congested corner) 1:50, as its own view with a title and a
  callout from the plan (FP13.6).
- Every view states its scale in its title. Add a bar scale where prints may be reduced (A3 half-size prints of A1).

### FP1.4 View title [EIT §11, OFFICE]
- Thai title, underlined: `แปลนพื้นชั้นสาม` (office dynamic block on layer `S-40Txt`, texts on `S-T200` colour 1 and
  `S-TH` colour 7); English below or after it when the project is bilingual: `3RD FLOOR PLAN`.
- Under the line: `มาตราส่วน` (SCALE) at the left, `1:100` at the right.
- Title height **4.0 mm**; the office block writes the scale line at 2.5 mm, against the 2.0 mm rule (open, D3).
- Placed **below the plan, clear of every grid line, dimension and bubble**. Never on a grid line (SSK S1-01: the
  foundation title sat on grid line D).

---

## FP2. Sheet, title block and sheet furniture

- **Sheet**: A1 841 × 594, the office A1 title block (`Xr-Title Block-A1.dwg`) as an xref, frame per the title
  block. EIT §3 for the content of the title block.
- **Title block fields are filled once and only once.** The drawing title and drawing number come from one source
  (the layout's attributes or the job's sheet table). Never leave text from another sheet in the xref under the
  sheet's own title (SSK: "ข้อกำหนดทั่วไป, รายละเอียดทั่วไป 2" and "S0-02" printed under every plan sheet's title and
  number). JOB NO., DATE, FILE NAME and TOTAL are real values, never placeholders ("5", "6").
- **Revision rows** record every issue (No., description, date, by). A file name saying "ฉบับแก้ไข 090969" without a
  revision row is a missing record.
- **Drawing numbers**: the project's series (SSK `S1-01 … S1-04`, ST discipline) or EIT §13
  `PPPP-ST-3xxx-G-RR`: one scheme per set (open, D4).
- **Furniture on every plan sheet**: north arrow (FP14.3), legend (FP14.1), the sheet's table (FP14.2), key plan
  when the building has parts or phases. Placed under the plan title, never over the plan; no plan notes (FP14.2).

---

## FP3. Plot style and pens [USER 2026-10-04; EIT §19.2]

Plot every A1 sheet with **`STRUCT-A1-A2.ctb`**. Line weight comes **from the colour** through the plot style; layer
and entity lineweights stay ByLayer / Default and are never used to set a pen.

| ACI colour | Plots as | Use on plans (FP5) |
|---|---|---|
| 1 red | black **0.25** | Columns cut (outline and solid fill), grid bubbles, view titles, steel plates |
| 2 yellow | black **0.35** | Slab edges, beams seen, footings, member text and tags |
| 3 green | black **0.45** | Heaviest: kept for emphasis (none on a plan by default) |
| 4 cyan | black **0.20** | Light lines |
| 5 blue | black **0.40** | Match lines |
| 6 magenta | black **0.35** | Cutting planes, callouts |
| 7 white | black **0.20** | Hidden beams, dimensions, leaders |
| **8 grey** | **grey 128, 0.18** | Grid lines, hatch, secondary information |
| **9 light grey** | **object colour (light grey), 0.13** | **Architectural background** (FP15) |
| 10 – 254 | black, object lineweight | Not used on plans |

- **Hierarchy on a plan**: background 0.13 < grid 0.18 < hidden beams, dims 0.20 < columns, bubbles, titles 0.25 <
  slab edges, beams seen, member text 0.35. The structure reads first, the AR background last.
- **Open, D2**: the legend table kept in the office's SSK model space lists older pens per colour (A1/A2: 7 = 0.18,
  2 = 0.30, 1 = 0.20, 5 = 0.35, 3 = 0.50, 8 = 0.15). The CTB above governs until the engineer says otherwise; the
  legend table must then be corrected so that the two never disagree.
- Plot from AutoCAD (`plot.py`) for issue; the ezdxf render (`--ezdxf`, or the job's overlay renderer) applies the
  same CTB for review prints.
- **A3 project sheets** (job CHATAM, engineer 11/10/2026: "As the ST issue 06/09"): **`STRUCT-A3.ctb`**, the same
  colour meanings one step lighter: 1 → 0.18, 2 → 0.25, 3 → 0.40, 4 → 0.13, 5 → 0.30, 7 → 0.15, 8 → grey 0.13,
  9 → light grey 0.09. The layers and colours of FP5 do not change with the sheet size; only the plot style does.
- **Review prints are AutoCAD plots** (user correction, 2026-10-11, CHATAM first plan print: "linetype, scale,
  weight ... its all note in the rule"): the ezdxf render draws viewport linetypes solid and substitutes the font, so
  a print made with it shows every hidden beam as solid. Send the AutoCAD plot; run the FP17 checklist before the
  first print, not after the review. The same correction again on IHR draft A1 (user, 2026-11-22: "check linetype,
  weight and scale"): A1 had been plotted with `plot.py --ezdxf` although the Core Console was installed. In the
  engine's composed sheets a 1:100 plan is a block at 1/100 on a sheet composed at 1:25. AutoCAD draws the block's
  linetypes at world size, so the dashes plot at pattern × 45 / 100 (HIDDEN 2.9 / 1.4 mm). The ezdxf render scales
  them with the insert, to a quarter of that length, so they read as solid. Plot without `--ezdxf`, and check one hidden
  beam, one grid line and one bracket at 200 dpi before sending.

---

## FP4. Linetypes and LTSCALE [USER 2026-10-04; EIT §4.4, §19.2]

- **acadiso.lin** patterns, **LTSCALE 45 when plotted on A1, 30 on A2** (user, 2026-10-04: "30 for A2"), **15 on
  A3** (the office A3 sets: CHATAM ST issue 06/09/2026, adopted 11/10/2026),
  **PSLTSCALE 0**, MSLTSCALE 0, **entity linetype scale 1** everywhere. A
  plan whose dashes look wrong is fixed by its linetype choice, never by an entity scale.
- Plotted length = pattern × 45 / 100 at 1:100:

| Linetype | Pattern (mm) | Plotted at 1:100 (mm) | Use on plans |
|---|---|---|---|
| CENTER | 31.75, −6.35, 6.35, −6.35 | 14.3 / 2.9 / 2.9 / 2.9 | Grid lines; centre lines of steel members |
| CENTER2 | 19.05, −3.175, 3.175, −3.175 | 8.6 / 1.4 / 1.4 / 1.4 | Short centre lines (in 1:50 views) |
| HIDDEN | 6.35, −3.175 | 2.9 / 1.4 | **Beams below the slab**; footing outline on a pile plan |
| HIDDEN2 | 3.175, −1.5875 | 1.4 / 0.7 | **Columns and walls below** (stopping under), fine hidden outlines |
| DASHED | 12.7, −6.35 | 5.7 / 2.9 | Outlines of items above or by others (canopy above, future work) [REC] |
| PHANTOM | 31.75, −6.35, 6.35, −6.35, 6.35, −6.35 | 14.3 / 2.9 / 2.9 / 2.9 / 2.9 / 2.9 | Boundary, match line, scope limit |
| DASHDOT2 | 6.35, −3.175, 0, −3.175 | 2.9 / 1.4 / 0 / 1.4 | Not used on structural plans |

- At **1:50** (enlarged views in the same model space) the same LTSCALE gives dashes half as long on paper: use the
  next longer type (HIDDENX2 for HIDDEN, CENTER for CENTER2) if they read as solid [REC].
- A short hidden outline (a 400 mm column) must show at least two dashes on each side: HIDDEN2, not HIDDEN.

---

## FP5. Layers [OFFICE, mapped to FP3 / FP4]

The office's layer names (SSK), with the colour that gives the pen. One meaning per layer; no other layer carries
structure.

| Layer | Content | Colour → pen | Linetype |
|---|---|---|---|
| `S-GRID` | Grid lines | 8 → grey 0.18 | CENTER |
| Grid xref `BALL` | Grid bubbles and labels | 1 → 0.25 | Continuous |
| `S-DIM`, grid xref `Dim` | Dimensions, extension lines grey via the dimension style | 7 → 0.20 | Continuous |
| `S-CONT_COL` | Columns and RC walls **cut and continuing** (outline + solid fill) | 1 → 0.25 | Continuous |
| `S-CX_COL` | Columns **starting on a beam** (sit on beam) | 1 → 0.25 | Continuous |
| `S-HID_COL` | Columns and walls **below that stop under** this floor | 2 → 0.35 | HIDDEN2 |
| `S-CONT_BEAM` | Beams **seen from above** (upturned, at a slab edge or step, beams with no slab over) | 2 → 0.35 | Continuous |
| `S-HID_BEAM` | Beams **below the slab** | 7 → 0.20 | HIDDEN |
| `S-EDGE_SLAB` | Slab edges, slab steps, opening edges | 2 → 0.35 | Continuous |
| `S-OPEN` | The cross over an opening or void (FP9.4) | 8 → grey 0.18 | CENTER (the grid linetype) |
| `S-Footing` | Footings / pile caps (foundation plan) | 2 → 0.35 | Continuous |
| `S_Pile_I` | Piles | 8 → grey 0.18 | Continuous |
| `S-PILE-I` | Piles below, for reference | 8 → grey 0.18 | HIDDEN2 |
| `S-WF`, `S-ST` | Steel members in plan (stair, frames; on a steel roof plan: struts, purlins / posts) | 2 / 1 | Continuous |
| `S-WF-THIN` | Steel members drawn lighter on a steel roof plan (truss chords under the subject members) | 7 → 0.20 | Continuous |
| `S-ROD` | Tie rods, one line each (FP9.2, steel S4.11) | 1 → 0.25 | CENTER (the grid linetype) |
| `S-SAG` | Sag rods between purlins | 7 → 0.20 | DASHED |
| `S-BRACKET` | Member length brackets of beam and truss marks (FP10.2) | 8 → grey 0.18 | Continuous |
| `S-HATCH` | Hatch: existing structure, fill concrete | 8 → grey 0.18 | Continuous |
| `S-TXT_2.5_MM`, `Slab_Txt`, `SYM_TXT` | Member marks, tags, notes (the layer names are historical: the height is FP6's) | 2 → 0.35 | Continuous |
| `S-40Txt` (block), `S-T200`, `S-TH` | View titles: title and scale text, underline | 1 → 0.25; 7 → 0.20 | Continuous |
| `MATCH_LINE` | Match lines | 5 → 0.40 | PHANTOM |
| `BOUNDARY` | Scope / property boundary | 2 → 0.35 | PHANTOM |
| `Defpoints`, `DEFPOINT` | Construction points | not plotted | – |
| `AR-…` (xref layers) | Architectural background | **9** | as the AR file, all forced to colour 9 (FP15) |

- A new layer is added only for a new meaning, with its row here.
- Layers that belong to the AR file (`WALL`, `FUR`, `DOOR-WINDOW`, `COL`, …) never hold structural content in the ST
  drawing, and AR plans are never pasted into the ST file as blocks (SSK revised file: four old AR plans pasted under
  the structure, plotting in their own colours) (FP15).

---

## FP6. Text and annotation style [USER 2026-10-04; OFFICE]

### FP6.1 Font
- **Project font: `cordia.shx`, width factor 0.90** for SSK (the office text styles `Standard`, `DIM`, `Cordia`,
  `Heading` all use it). **The font changes per project at the engineer's choice**: it is `project.TEXT_FONT` /
  `TEXT_WIDTH`, and every style of the job takes it from there.
- One text style for the job (office name `Cordia`, set current); its height is 0, so each text carries its own
  height. No second font on a sheet except inside the title block xref.
- Thai and English in the same font. SHX fonts plot with the colour's pen (FP3): text on colour 2 strokes at 0.35.

### FP6.2 Heights (plotted mm; model = plotted × 100 at 1:100)

| Text | Height | Source |
|---|---|---|
| **All notes, marks, tags, dimensions, slab tags, legend, leader notes** | **2.0** | [USER 2026-10-04] |
| Grid bubble labels | 3.3 in a bubble of Ø 6.6 | [OFFICE] (open, D3) |
| View titles | 4.0, underlined; scale line 2.5 in the office block | [OFFICE] (open, D3) |
| Sheet title, drawing number | per the title block | title block |

- The office slab-tag block `Sym-SFL` carries 1.5 mm text: below the 2.0 rule. Rescale the block or redefine its
  attributes at 2.0 [USER rule wins; open, D3].
- A text that does not fit at 2.0 means the annotation must move, never shrink.

### FP6.3 Leaders and notes [EIT §19.5; guide §0, §9.1]
- **One leader style per set.** Plans: **orthogonal** leaders (straight or one L, ≥ 3 mm leg) [REC: plan targets are
  dense, and the office's plan leaders are straight, e.g. "FLOOR ABOVE LANDING"].
- Filled arrow 2.0 on an edge; a dot terminator for a point inside an area (guide §2.1).
- Notes in aligned columns beside the plan or in the bay they describe; never across a grid line, a beam line or a
  dimension (guide §1, §3 – §5).
- **Units on every bare number** in notes and leaders ("JOINT 25 mm"); dimension figures and tag values stay bare
  (guide §2.4.2).

---

## FP7. Dimension style [OFFICE; EIT §8, §19.3]

The office style **`a-100-a`** (plans at 1:100); `a-50-a` … for other scales by DIMSCALE only.

| Variable | Value | Meaning |
|---|---|---|
| DIMSCALE | 100 (= scale) | Everything below is plotted mm |
| DIMTXT | **2.0** | Text height (= FP6.2) |
| DIMTXSTY | the job text style (FP6.1) | Font and width from the project |
| DIMASZ | 2.0 | Terminator size |
| DIMBLK | closed filled arrow for member dimensions; **dot** (office `DOT1`, grid style `C-C-100`) for grid chains | EIT §8.2: dots on grid lines, arrows or ticks on faces |
| DIMEXO / DIMEXE | 2.0 / 1.25 | Gap from the object / extension beyond the dimension line |
| DIMGAP | 1.0 | Text clearance |
| DIMTAD | 1 | Text above the line, aligned with it |
| DIMCLRE | 8 | Extension lines grey (EIT §19.3) |
| DIMCLRT | 2 | Text 0.35 |
| DIMCLRD | ByLayer (`S-DIM`, 7) | Dimension line 0.20 |
| DIMDEC / DIMLFAC | per the unit decision D1 | One unit and one precision per set |

---

## FP8. Grid [EIT §7; OFFICE]

- **One grid source**: the grid xref (SSK `Xr-Grid-อาคารกองศึกษา.dwg`) or the job's grid data
  (`project.GRID_X / GRID_Y`). Plans never redraw grid lines by hand. The AR grid must agree: checked by the overlay
  (FP16; SSK: every ST bubble within 0.3 mm).
- Letters on the short direction (A, A', B, C, D), numbers on the long direction (1 – 15). Sub-grids `A'` or `1.1`
  per EIT §7, one style per project.
- Grid lines run **past the outermost structure** by at least one bubble, to the bubbles.
- **Grid lines run through the whole building on every plan**, across the columns, not only from the bubble to the first
  column (user, 2026-12-17, KHP markups of A19 and A20: "grid line need to be extent inside building area every plan").
- **A purlin plan stands next to the roof framing plan** in the set, not at its end, with the AR roof plan in light grey and the
  trusses under the purlins as grey hidden lines (user, 2026-12-17, KHP: "need to be next to truss roof plan not last page",
  "overlay with AR also", "if this a truss plan overlay show as hidden line grey").
- **A girder mark is followed by its top of beam level**: "SB1 (+4.700)", with "(+4.700) TOP OF BEAM LEVEL" in the legend (user,
  2026-12-17, KHP: "add top of beam level after mark").
- **Bubbles** at the top and the left of every plan [OFFICE]; also at the bottom and right when the plan is wider
  than the reader can follow from one side [REC]. Same bubble size and position on every plan of the set (FP1.2).
- **Close grids**: bubbles of grids closer than one bubble diameter + 1 mm (SSK 8 and 9 at 0.50 m) are **staggered**
  outward (the second bubble moved out one bubble and joined by a short leader), never overlapping (SSK S1-0x: 8 and
  9 touching).
- **Grid dimensions**: a chain of bay dimensions between the bubbles and the plan, and an overall dimension outside
  it, on the top and on the left. Dot terminators on grid lines. Dimension text never on a bubble (SSK: "17.875"
  across bubble C).

---

## FP9. What a plan shows, and how [EIT §4.2 Table 2.3, RC §14.3; OFFICE legend]

A floor plan is the view **looking down on the floor just above its slab**. Everything cut by that view or seen from
above is continuous; what lies below the slab is hidden.

### FP9.1 Columns and walls (office legend, on every plan sheet)

| State at this floor | Symbol | Layer |
|---|---|---|
| **Continuous column** (runs through this floor) | Outline **solid filled** | `S-CONT_COL` |
| **Column sits on a beam** (starts at this floor) | Outline half filled on the diagonal | `S-CX_COL` |
| **Column stops under** (from below, ends at this floor) | Outline with an **X**, or the outline hidden (HIDDEN2) | `S-HID_COL` |
| RC wall cut | Outline filled as a column | `S-CONT_COL` |

- Column size drawn true. The column mark goes on the foundation plan only (FP10.4); the floor and roof plans show
  the symbol without a mark.
- On the foundation plan the column stub is shown in its footing with the column mark (FP13.2).
- **Classify every vertical member by comparing below and above the cut** (user correction, 2026-10-09, BANWA2 ground
  plan R01, which showed only the columns rising above the floor and left out 13 lower-only supports, 11 of them under
  the grid 1 transfer beams): continuing = solid; lower-only (stopping under) = hidden outline with an X; upper-only
  (starting on a beam) = half filled. A change of section at the same centre (pier 500 to column 450) is a continuing
  column, not a lower-only support. Piles are not columns. Transfer-beam spans and their dimensions follow the lower
  supports, not the upper columns loading the beam. Reconcile the symbol counts with the model coordinates.
- **RC walls in plan** (user, 2026-10-09: "finer wall hatch"; BANWA2 S-106 R08): the wall strip, at its true
  thickness, carries a **fine grey diagonal hatch** (ANSI31, about 0.35 mm plotted spacing through `pscale`, pen 0.10,
  grey screened) so it reads as a wall, not as two beam faces. Hatch only the wall strip: subtract the column
  footprints, respect openings, never hatch a beam strip or a whole slab or tank area. The wall outline keeps its own
  pen and linetype and stays stronger than the hatch; if the plotted strip looks solid, change the hatch spacing or
  pen, never the outline.
- **An H column in plan is its true rolled profile** (flanges, web, root radii from the TIS table), outline only, on the
  thin steel pen `S-WF-THIN` at 1:100: with the 0.35 pen the outline fills in and reads as a plain I (user, 2026-12-16,
  KHP S2-09: "use column symbol as office standard, steel section need actual profile"). Concrete columns that stop
  under the level beside it keep the X. Nothing is drawn over a column symbol (joint triangles had hidden the profile).
- **Steel columns and posts are drawn as their actual section** (user, 2026-10-06: "show as actual section for steel
  post"): the projected outline at true size (SHS 200 x 200: a 200 mm square), no wall thickness; where a member above
  covers part of it, that part is left out. Worked example: BANWA2 S-103 / S-104, posts on the column tops.

### FP9.2 Beams
- **Below the slab: hidden** (`S-HID_BEAM`, HIDDEN), both faces drawn, mitred at the columns they frame into.
- **Seen**: upturned beams, beams at a slab edge or a step where the face shows, beams with no slab over them:
  continuous (`S-CONT_BEAM`). Decide it per face, on every plan level, not per sheet: on a floor with voids (double
  height) the beams round the void are seen while the beams under the slab are hidden (user, 2026-10-07: "don't
  forget linetype rules when to use solid or hidden"; BANWA2 S-102 had every 2F beam hidden, B6 round the double-height
  areas now continuous, `draw_beams(seen=True)`).
- **Perimeter beams flush with the column face** (user, 2026-10-07: "align building perimeter beam edge to column
  edge"): a beam on the building outline has its outer face on the outer face of the columns - its axis moves out by
  (column - beam width) / 2 - so the facade line is straight; inner beams stay centred on the grid. The outer face is
  then the slab edge (continuous), the inner face hidden under the slab. State it in the general notes (no plan
  notes, FP14.2). Worked example:
  BANWA2 S-102 / S-103 (`bw_plans.building_outline`, `flush`: C1 450, B 400 out by 25 mm, B6 / RB1 300 by 75 mm).
  Again on IHR draft A2 (user, 2026-11-22: "align perimeter beam at outermost column face also slab edge align the
  same, this apply to every floor"): A2 had every perimeter beam centred on the grid. Apply it on every plan from the
  first draft. A line is on the outline when the level's slab, or the building footprint on a plan without a slab, lies
  on one side of it only, and it meets a column. IHR `ihr_plans.flush`: 300 mm beams 50 mm out, 250 mm beams 75 mm
  out, the analysis model on the grid. A line that is on the outline only along part of its length is flush too (user, 2026-11-23, IHR
  markup of B2: "align outermost column face": the 1F row 6 beam, on the outline only from X 9.00 to C beside stair 2).
  So the test samples the whole line, and an opening is not outline. Where a beam ends on another beam at an outside
  corner, it runs to that beam's far face, so the corner is square with no notch (same markup: "refine beam
  join" at the yard corners; `ihr_plans.extend_ends`). The slab runs to that outer face **wherever slab lies beside the beam**, also when the beam line
  continues past the slab (user, 2026-11-22, IHR A3: "align these slab edge at outermost column face": the A and C
  lines run on to grid 1 where the 1F / 2F slab stops, and the slab had stayed on the grid; `slab_poly` takes each
  beam strip within reach of the slab).
- **Every beam under or on an AR wall** has its face on the wall face that is flush with the column face, inside
  the building as on the perimeter (user, 2026-10-17; FP13.7 rule 2).
- **A beam along an opening or a free slab edge** (user, 2026-10-11, CHATAM 2F: "keep inner line only"): the slab
  runs to the beam's **void-side face**, drawn continuous as the slab edge; no line at the beam centre. Worked
  example: the lift beams LB1 round the lift opening (`ch_plans.plan`, `edge_bms`).
  - **Its slab-side face is hidden** like every beam under the slab (user, 2026-10-12, CHATAM rev A3: "missing hidden
    line for SB1 inside slab boundary every floor"): SB1 on the corridor edge at the external stair shows the slab
    edge on its stair face and a hidden line on its slab face, 2F to roof (`edge_bms` back into the beam body). The
    lift beams keep the inner line only, as the engineer asked on 11/10 (open: confirm whether LB1 takes the same
    hidden face).
- **A slab at the top level of the beam it meets** (user, 2026-10-18, NSO markup of A43 on S-05: "B3 same level as B4
  please correct", "hidden line B3 top level same as adjacent S2 at SFL. +5.05"): where a slab panel (a canopy, a
  cantilever, a step-free bay) has the same top level as the beam along its side, the slab runs **over** that beam to
  its far face, as a floor slab over its edge beam. The beam's face on the slab side is hidden, the slab edge is the
  far face only, and no slab-edge line is drawn across the beam's top, nor across the junction with the beam that
  carries the slab on. A beam with a slab at another level beside it keeps that face seen (step, FP9.5). Decide it
  from the levels of the slab and the beam, not from where the slab panel was first outlined. Worked example: NSO
  3104 A44, the front canopy S2 (+5.05) over the G beams B3 from the start of the curved beam B4 to the columns
  (`layout.CANOPY_EDGE` to the B3 north face; `nso_plans.plan_view` trims slab-edge lines inside the beam bodies).
- **Band beams and beams together** (user, 2026-10-11, CHATAM roof: "band boundary", "delete this line"): a band
  edge never runs through a beam; the band outline goes round the beam's face and the beam keeps both faces (draw the
  band minus the beam strips, then the beams). Worked example: band B round LB1 at the lift on the roof.
- **Beams meeting end to end away from a column** (user, 2026-10-11, CHATAM 2F canopy: "correct beam join") meet
  with a mitred corner: merge the chain of one width and offset it as one line, never two square-ended strips
  (`ch_plans.beam_body`).
- Steel beams in an RC plan: by their outline or centre line with the section designation (steel S1).
  The outline is the union of the member strips at the projected width, each end that meets another member run to
  that member's far face, so corners are square with no notch and no overlapping rectangles (user, 2026-11-22, IHR
  A3: "improve steel beam present showing outline of member"; `ihr_plans.steel_frame`). A steel stair frame lies
  inside the AR stair box: the outer faces of its posts sit on the box line, never past it (IHR A3: "align staircase
  frame inside stair boundary"; stair 2 lines X 9.55 / 12.25 -> 9.70 / 12.10 for the AR box 9.60 - 12.20). The
  model is updated to match. Each stringer lies inside its own flight: the inner stringers have their flange edge on
  the flight's inner edge, so the well between the flights stays clear (user, 2026-11-23, IHR markup of B4: "align
  inside stringer within this staircase boundary both side"; stair 2 inner stringers C 150x75 X 10.85 / 10.95, in the
  200 mm well, -> 10.7625 / 11.0375 for the AR flights 9.60 - 10.80 and 11.00 - 12.20).
- **Purlins under a roof sheet are hidden lines, the edge purlins included** (user, 2026-11-23, IHR markup of B3:
  "use hidden line for purlin with edge purlin also"): on the kitchen roof P1 @ 1.00 m from the row 6 edge to the eave,
  on the canopy P2 @ 0.90 m including both edges (layer `S-PURLIN`, colour 7, HIDDEN).
- **Steel beams joining at a steel column** (user, 2026-10-18, NSO markup of A24: "STEEL BEAM JOIN AT COLUMN SHOW ON
  PLAN", "50 gap just for drawing"): the column is drawn at the joint as its true section (steel S4.15), solid, on
  the plan of the level where the beams join it, even where it stops under them; every steel beam stops **50 mm
  short of the column's outline** (its bounding box), on each side it frames into. The 50 mm is a drawing gap that
  shows the joint, not a dimension or a fabrication gap; it is the one exception to "no gap" under clean junctions
  below. A stub or post that starts on the same point is shown in the section, not as a second symbol. Worked
  example: NSO 3102 roof beam level, SB2 H 100 on G and F - G at SC1 H 150 (`nso_plans.STEEL_GAP`).
- **Steel framing plans** (truss chords, bracing, purlins): every member as a **double line at its projected width**
  (CHS outside diameter, SHS / box width, channel flange width, round bar diameter), **no wall thickness** (user,
  2026-10-06: "show as double line showing project dimension (no need to show wall thickness)"); junctions clean as
  for RC beams (union of the member strips), a member below another left out where covered (steel S4.11).
  - A post that runs up through the truss **trims the chords** on every roof plan (FP9.1, steel S4.11).
  - **Roof members end on the roof boundary** (user, 2026-10-18, NSO markup of A28: "trim/extent roof structure within
    roof boundary"): rafters and purlins that reach the eave or verge run exactly to the roof edge line - trimmed where
    they would cross it, extended where they stop short - never a gap or an overshoot at the edge. The roof edge is
    the AR roof outline as drawn, curves included (user, 2026-10-18, markup of A29: "roof frame should not beyond roof
    boundary" at the rounded corners): clip the members to the true outline, not to its bounding rectangle. Worked
    example: NSO 3104 A30 (SB1 and P1 clipped to `ROOF["outline"]`, 2.30 m radius corners).
    - **Where the engineer stops the structure short of the AR edge** (user, 2026-10-18, NSO markup of A46: "structure
      stop here", at the rear gutter): the members end at that line, not at the AR edge, which stays as the roof edge
      line (the fascia and gutter are the architect's). The plan and the section show the same ends: the rafters on
      the gutter post, the bracket to the stop line, no purlin beyond the rafter ends. Worked example: NSO 3106 / 3201
      A47 (`layout.GUTTER`, `ROOF_SECTION["rafter_end"]`).
  - **Purlins sit on top of the rafters** (user, 2026-10-18, NSO markup of A44: "purlin need to be on top of SB1 then
    purlin line should not been cutted"): the purlin lines run through, unbroken, and the rafter's lines are broken
    under each purlin (the member below is left out where covered). Worked example: NSO 3103 lower roof (SB3) and
    3106 roof (SB1) A45 (`nso_plans.plan_view`).
    - Only the rafter's **side lines** stop, at the purlin edges. No end line is drawn across the rafter at a purlin,
      and none is doubled on the purlin's edge, so the purlin reads as one member lying on top (user, 2026-11-08, NSO
      markup of A53: "rafter line should not show at purlin crossing line on rafter"). Draw the rafter outline less
      the purlins, not the outline of the rafter pieces: `rafter.boundary.difference(purlins.buffer(1))`, not
      `rafter.difference(purlins).boundary`. The rafter's true ends (eave, gutter post) keep their end line. Worked
      example: NSO 3103 / 3106 A54.
    - **Purlins run to the eave** (user, 2026-11-08, NSO markup of A54: "do we need addition row of purlin here?").
      A purlin row at a fixed pitch can stop a whole pitch short of the rafter ends. Add an eave purlin over the
      rafter end (or its gutter post), so neither rafter nor sheet runs on unsupported past the last purlin; the
      sheet's overhang limit is the manufacturer's (TBC). The plan, the section and its details take the purlin
      positions from **one list**; on NSO the plan and the section had started their rows 0.25 m apart. Worked
      example: NSO 3106 / 3201 A55 (`layout.PURLIN_Y`).
    - **A purlin on every free roof edge** (user, 2026-11-19, NSO markup of A68: "add one more purlin at perimeter"):
      besides the eave purlin over the rafter ends, the outer edge of each roof (a lower roof's eave line, the rear
      edge beyond the gutter posts) gets a purlin at the end of the steel, so the sheet edge is held. On NSO the rear
      one sits on the gutter bracket ends (`layout.EDGE_PURLIN`, its seat TBC), the lower roofs' on their eave lines
      (`layout.LR_PURLINS`); plan, section and bill read the same lists.
    - **Purlins are marked on themselves** (user, 2026-11-19, NSO markup of A67: "put purlin mark on purlin",
      "delete this note and put purlin mark"): on a roof framing plan each purlin carries its mark (P1) just above its
      line, in one clear bay (each roof zone), with no leader and no pitch note; the section and size are in the steel
      member schedule (FP14.2) and, on the roof section, in one leader to a purlin: "P1 LC 125x50x20x3.2 @ 1000
      (MAX)". Worked example: NSO 3103 / 3106 / 3201 A68 (`nso_plans.purlin_mark`).
  - **Tie rods**: one line each on the grid linetype with their own pen (`S-ROD`), never merged with the other rod of a
    cross (user, 2026-10-06).
  - **Purlins on a row with a post** stand **beside the post**, flange edge on the post face, on the down-slope side
    (eave and line ends: inside); the whole row moves (user, 2026-10-06; steel S7.8). The purlin spacing chain still
    gives the node spacing and a plan note gives the offset. Worked example: BANWA2 S-105 (`model_data.purlin_rows`).
- **No moment-release (hinge) symbols on framing plans** (user, 2026-10-06: "no need to show moment release
  symbol"). End conditions belong to the design and the beam details, not to the plan.
- **Clean junctions** [USER 2026-10-04: "dirty line when beam across each others; join, trim, fillet (90 deg. join
  each others), extend, any make it tidy"]:
  - beams that cross form a clean "+": neither beam's faces run through the other;
  - a beam framing into another stops at its face (T), and the through beam's face is broken there;
  - corners close at 90 degrees, outer faces meeting outer faces;
  - beam faces stop at column faces, slab edges and crossing beams: no overshoot, no gap;
  - a hidden face is not drawn on top of a continuous line (an edge beam's outer face is the slab edge);
  - nothing is drawn that the design does not have: a missing face is a question for the engineer, not a line to
    invent.
  Job SSK tidies existing plans with `tidy_beams.py` (strips, union, outline; working revision A2).

### FP9.3 Slabs
- Slab edges, cantilever edges and the edges of openings: continuous (`S-EDGE_SLAB`).
- **The slab edge is the formwork outline at the physical faces of the outermost columns and beams**, not the edge of
  the analysis mesh (which sits on the member centre lines) (user correction, 2026-10-09, BANWA2 ground plan R01 / R02:
  the edge was moved to the outer member faces, including the south-east set-back and the return round the corner
  column). Build it from the projected member widths, keep set-backs and openings, close orthogonal corners without
  nibs, and do not draw a hidden beam face on top of it. A slab at the top level of a beam along its side runs over
  the beam to its far face, with no edge line across the beam top (FP9.2, NSO A44).
- Each slab panel carries a slab tag (FP10.3). Cantilevers and canopies are slab panels with their own tag.

### FP9.4 Openings and voids
- Outline plus an **X** across the void, and a label: `OPENING`, `LIFT`, `STAIR`, `VOID (DOUBLE HEIGHT)`, `SHAFT`
  [EIT; REC labels]. A void without a label is a question on site. Exception: a level with no floor (a roof beam
  level, every panel open) shows the X only, no "VOID" in each panel (user, 2026-11-19, NSO markup of A68: "delete
  note 'void'"), and every bay open to below gets its X - on a lower roof beam plan too, bay by bay between the beams
  up to the beam where the floor below ends (markup of A69: "add void cross symbol where are void"; NSO 3103).
- The outline is the slab edge (`S-EDGE_SLAB`, continuous); **the X is on the grid linetype in grey** (`S-OPEN`,
  CENTER, colour 8) (user, 2026-10-06: "add cross symbol for opening area with grid line linetype colour 8").
- **The void is the architect's opening, bounded by the faces of the beams round it**, not the whole grid bay
  (user, 2026-10-17, NSO: the engineer's DWG edit of A8; FP13.7 rules 5 - 6).
- **Check every AR floor opening against the framing** (user, 2026-11-22, NSO: "check for opening on floor slab
  solid line with grid grey x cross showing floor opening. supported frame can proposed"): list the AR's voids,
  shafts and stair wells level by level (its "โล่ง" / "VOID" / "SHAFT" labels), confirm each is drawn (outline
  continuous, grey X, label), and that a beam runs under every edge; an edge with no beam gets a proposed trimmer
  beam on the plan. NSO 691103: the stair 4 - 5 / C - D, the entrance hall void, the F - G bays and the side bands,
  every edge on a beam.

### FP9.5 Steps in a slab
- The line of the step continuous, the **step symbol** (office `Sym-Step`: the step height, `UPPER FLOOR` /
  `LOWER FLOOR`) across it, both slab levels tagged.
- The step line follows the AR room walls and is drawn **whether or not a beam is under it**; a beam under a step is
  the engineer's decision, never added by default (user, 2026-10-17; FP13.7 rule 3).
- **A step with no beam under it carries the step symbol** (user, 2026-10-17, NSO 2F toilets: "place symbol when slab
  level changing without beam supported"). Its form, from the engineer's sketch, plotted sizes:
  - a leg from the **higher** side to the step line (4.5 mm);
  - a drop along the line (3.5 mm);
  - a leg with an open arrowhead into the **lower** side (5.0 mm);
  - the drop in mm ("50") at 2.5 mm on the lower side, beside the drop. It reads across a vertical line and along a
    horizontal one.
  One symbol goes on each unsupported part of a step line, at the middle of its longest straight run, on the slab-edge
  layer. Where a beam runs under the step, its face is the step and no symbol is needed. A line to or from a zone
  whose level is the AR's (ramp, steps, slope) gets none. Worked example: NSO A15, `04 Code\drawings\nso_plans.py`
  `step_syms` (2F toilets 50, GF toilets 50, GF lobby 100).

### FP9.6 Stairs, lifts, ramps
- Stair outline (flights, landings), `UP`/`DN` arrow, stair mark `ST-1` and the sheet of its detail. RC stairs:
  `STAIRCASE_DRAWING_INSTRUCTION.md`. Steel stairs: member designations by note, detail callout.
- Lift: shaft outline with X (FP9.4), lift pit on the foundation plan, overrun slab and lift roof on their levels
  (SSK: AR +12.38 and +14.80 missing from the ST plans).

### FP9.7 Existing structure and joints
- Existing structure (not in this scope): outline continuous, **hatched grey** (`S-HATCH`, ANSI31) and **labelled**
  ("EXISTING BUILDING, GRIDS 1 – 6 / A – C, NOT IN THIS CONTRACT", or as the engineer words it). A hatch without a
  label is unexplained (SSK).
- Movement or isolation joints: drawn on **every plan** where they occur, with the width ("ISOLATION JOINT 25 mm") and
  a callout to the joint detail (SSK: joint at grids 6 – 7 labelled on the ground floor only).
- A slab on ground beside the building (footpath, apron, terrace) is **isolated from every column it touches**
  (user, 2026-11-27, markup of NSO A81: "GS isolated from pier"): a diamond isolation joint round the column,
  half-diagonal = column (or base piece) + 150 so it clears the corners by ≥ 100 mm, drawn inside the slab only, one
  callout to the standard detail per slab zone (NSO 3102: diamonds at 1/F, 1/G, 2/G, 7/F, 7/G, 8/F, 8/G, tag
  "IJ (STR-ST-1126/3)" in the side strips; `nso_plans.footpath_ij`). Along the building's beams: IJ (STR-ST-1126/1).

### FP9.8 What a structural plan does not show
- Furniture, doors, sanitary fittings, room names: only as the AR background (FP15), never as structural lines.
- Reinforcement: on slab-reinforcement plans or details, not on the framing plan (RC §14).

---

## FP10. Marks and tags [EIT §10; RC §14.3; guide §9.2, §9.8]

### FP10.1 Numbering
- One system per project (EIT §10.2), stated in the general notes: SSK uses `C1…`, `F1…`, `B1, B1A, B2C…`, `S1`,
  `ST-1`. A suffix letter is a variant of one type (`B1A`).
- The same mark means the same member type on every plan, detail and schedule.
- **Office beam names** (user, 2026-10-18, NSO): the beam marks are
  - **B1, B2 ...** for the ground floor and every floor above. This is one running number with no floor digit
    ("run single digit 1,2,3,... and later on");
  - **RB1 ...** for roof beams (the lower roof included);
  - **SB1 ...** for steel beams (rafters, screen frames, brackets);
  - a cantilever takes the mark of the beam its top bars continue from, plus **C** (`B17C`);
  - **A** marks a beam that needs all-span reinforcement, for example a very short internal span of a continuous
    line with negative moment along its whole length (`B5A`).
  Columns (C), steel columns and posts (SC, RS) and purlins (P) keep their own letters. Older jobs keep their
  marks.
- **Beam groups** (user, 2026-10-18, NSO).
  - First correction: "some beam has shorter span but mark same as the one longer span also some top placed on lower
    level but been supported by same beam mark".
  - Then, on the per-span proposal: "too many beam mark ... we can much reduce and condense beam mark", with a whole
    grid line marked as one mark.
  So a **continuous beam line along a grid** (collinear spans joined at columns or crossings) is one member, with one
  mark on all its spans. Lines share a mark when they agree on all three:
  - support type (column to column, or ending on a beam);
  - span class, by the longest span: up to 3.0, 4.5 or 6.5 m;
  - the set of their top levels.
  **Marks are shared by all floors** (user, 2026-10-18: "ground and 2nd floor there are many beam in same condition
  LL, span and location why create beam mark for that"). The top is taken relative to the line's own floor (at the
  floor SFL, or 50 / 100 / 250 mm below it), so the same condition on any floor is the same mark. The member
  table gives the lines per level (`B1 6.5 m FL (GF12/2F8)`).
  A line carrying a lower top (a step, a toilet, an entrance) is its own mark. A step beam's top is the higher slab
  on it; a beam under no slab takes the level's nominal top.
  **Grouping by the design** (user, 2026-11-20, IHR: "merge ground floor beam mark and 1st floor beam mark then we
  can have less beam mark", then the bar rule chosen). When the marks come from the analysis, the ground-floor beams
  are never a separate `GB` series. Within one section and one span class, the line that needs the most bars leads.
  Another line joins its mark when the mark's bars cover it on both faces with **at most one bar more per face**. The
  mark is designed for the largest demand among its lines. A 15 % moment band is too tight: on IHR it kept 21 marks,
  because the 1F and 2F span moments differ by more than 15 %. The bar rule gives 12 marks (B1 - B7, RB1 - RB5).
  IHR `04 Code\calc\beam_design.py` (`EXTRA`).
  The engineer then merged these by hand into 6 marks, changing sizes so that marks of one size could merge: B at
  300 x 600, 250 x 500 and 200 x 400, and every RB at 250 x 500 (user, 2026-11-20). Propose few section sizes. Once
  the engineer sets the marks, they are data (`beam_marks.py`), and the design checks those marks rather than
  regrouping (`beam_design.py --marks`).
  Draft rule for **A**: flag a line whose internal span is no longer than half its longer neighbour as a candidate, and
  confirm it by analysis.
  Worked example: NSO A19 had 19 RC marks in place of 33 per span; A21, shared by floors, has 16
  (`nso_plans.regroup`, `KEYMARK`).

### FP10.2 Beams
- Mark (and size `(b×h)` when the project shows sizes on plan, RC §14.3) **along the beam**, centred in its span,
  inside the bay, above a horizontal beam and left of a vertical one, reading from the bottom or the right.
- Never on the beam line or another tag; never at a column. A beam that changes type changes mark at the column.
- **The mark stays at the midpoint of its reference span** (user correction, 2026-10-09, BANWA2 S-106 R08): the span
  between the two physical supports, found from the supports and the connectivity, not from the analysis elements
  (several mesh elements make one span). It is not moved to 40 % or 60 % of the span to clear something else, except
  when both midpoint places are on a line (the exception under "Collisions" below, 2026-10-18). Where
  the midpoint falls on a grid line, the grid line is interrupted locally under the text.
- **A main beam is one member from column to column**, even where secondary beams frame into it and the analysis model
  splits it at every joint. It is marked **once, with a bracket over its length** and the mark at the middle of the
  bracket (user, 2026-10-06: "this is main beam use bracket to present length of main beam avoid misunderstanding";
  again 2026-11-22 on IHR A1, where every span between the secondary beams had been marked: "main beam as horizontal
  beam mark as single beam with bracket". IHR `ihr_plans.spans` takes the column-to-column span of a line through
  two or more columns as one member; `bracket` draws it).
  **A horizontal beam line with no columns is a main beam too** (user, 2026-11-22, IHR markup of A3: "B3 is main
  beam align horizontally then single mark requires"). On IHR this is the front beam on Y 1.50 and the WC edge on
  Y 9.40, which span between the column lines while the intermediate beams cross them. The line is one member
  between its end supports, marked once, with a bracket when beams frame in. Its supports include the main beams that cross it:
  the IHR front B3 on Y 1.50 is carried at B by the B2 running to the column B-1, so it has two spans, A - B and
  B - C, each with its own mark (user, 2026-11-23, IHR markup of B1: "not single span along building width"). A
  cantilever from a column also supports it (IHR markup of B3: "not single along width": the yard edge B3 carried at
  B by the cantilever B2C).
  An edge beam has its bracket on the outside of the slab. A beam with no beam framing into it keeps the plain mark at
  mid-span - a split of the beam in the analysis model (mesh nodes) is not a beam framing in (BANWA2 secondaries B1,
  B2, B3, B5, RB5 lost their brackets, 07/10/2026; `beam_marks` tests the beam directions at the inner nodes).
- **Which spans get a bracket** (user correction, 2026-10-09, superseding a ground-plan revision that bracketed every
  beam and wall): only
  1. a **main beam receiving a beam that frames in between its ends** (a beam meeting it only at a span end does not
     count), and
  2. a **transfer beam carrying a column that starts on it** (CX) between its supports: its span runs between the
     **lower** supports and the bracket continues past the carried column (the model node there is not a support).
  A designation alone (TB1, TB2) does not decide it: check each span. Ordinary beams and **walls never get a
  bracket**; a bracket is not a placement aid.
- **The bracket ends on the faces of the span's supports**, with its 45 degree ticks on those faces. The supports
  are the columns or **the beams the span ends on** - never their centre lines (user, 2026-10-18, NSO A16: "bracket
  end here (improve bracket rules)": GB2 at the porch step between the GB1 faces on 4 and 5, the ramp GB2 up to the
  step GB2's face; `nso_plans.bracket`, supports = columns + beam strips at the span ends).
- **Anchors and offsets** (same correction):

  | Mark | Text anchor | Offset |
  |---|---|---|
  | Bracketed beam mark | **MIDDLE_CENTER**, in the gap of the bracket, at the reference-span midpoint | anchor **one plotted text height from the physical member edge** (2.0 mm: 400 mm at 1:200), i.e. b/2 + h·S from the centre line |
  | Plain beam or wall mark | **BOTTOM_CENTER** above / left of the member, **TOP_CENTER** below / right (the text grows away from it); vertical members rotated 90° | a small visible gap from the member face (BANWA2 R08: 0.4 h = 0.8 mm) |

  Walls are marked at the midpoint of each reference wall span; a type mark is repeated per span where needed.
- **Collisions**: first take the other permitted side (or another column corner, FP10.4); keep the midpoint, the
  bracket decision, the anchor and the bracket offset. Never increase a bracket offset, change an anchor or clip a
  member to make a check pass; genuinely unresolved crowding goes to an enlarged view or a review item. A secondary
  beam framing in at the middle of a main beam is cleared by putting the bracket on the other side (this replaces the
  earlier "middle of the nearest clear segment").
  - **Lines a mark keeps off**: beam faces, slab edges, curved beams and the opening crosses (FP9.4) - every line,
    not only the straight beam outlines.
  - **Exception: both midpoint places on a line** (user, 2026-10-18, NSO markup of A44: "adjust mark position it crash
    with beam line"): where beams frame in at the midpoint from both sides, so that neither side is clear, the mark
    slides along its span to the nearest clear place, in steps, within the middle 80 % of the span; a bracket keeps
    its full length with its gap at the text. This is the one case the mark leaves the midpoint. Worked example: NSO
    3104 A45, B3 on G 3 - 4 and 5 - 6 (the secondary B3 in the void from the north, B4 at the canopy from the south)
    250 mm along G (`nso_plans.slide_mark`).
- **The bracket** (user, 2026-10-06, second review): a **solid grey line** (colour 8, layer `S-BRACKET`) parallel to
  the member; **both ends a 45° diagonal** whose size is the **text height** (dx = dy = 2.0 mm plotted) for a beam
  mark, or the **mark circle's diameter** for a circled (truss) mark; the diagonals **end on the member's start and end
  lines** (a beam: its face at the column face; a truss: its chord at the post face); the mark sits **in a gap in the
  bracket line**, centred on it (`bw_plans.bracket_mark` of job BANWA2).
  Worked example: BANWA2 S-102, B1A edge girders of the chiller floor (one mark per column bay, not one per joist).

### FP10.3 Slabs: the slab tag
- Office block **`Sym-SFL`**: a box with the slab mark on top (`S1`) and `SFL. | +7.50` below; thickness added where
  it differs from the typical (`(150 THK.)`, RC §14.3).
- One tag per panel, **placed in its slab panel** where it reads best (normally near the centre), clear of beam tags,
  hidden beam lines and the AR background text. It **does not need to line up with the AR room tag** (user,
  2026-10-04: "ST floor tag could be place in slab panel no need to align with AR tag"): the ST tag belongs to a
  slab panel, the AR tag to a room, and the two seldom coincide. A slab at a different level (toilet, balcony, step)
  has its own tag.
- Text 2.0 mm (FP6.2).
- **Slab tags are transparent** (user, 2026-10-09: "remove the white background from slab tags and make them
  transparent"): border and text only; no wipeout, no white fill and no clipping of the geometry under the tag (the
  drop-panel outlines clipped round a tag made it look opaque). The lines under a tag stay drawn.

### FP10.3a One-way and precast slabs: the plank symbol
- A one-way slab, hollow core or plank floor carries the office block **`Plank_sym`** (K.Nat plan legend "Plank No."):
  an **arrow in the span direction**, 9.88 mm long, with a **half head at each end on opposite sides**, the slab mark
  over it (`HC1`, bold) and the level under it (`SFL+5.95`, the block's own form without a space), text 2.0 mm (user,
  2026-10-07: "use HC1 (hollow core slab as one way slab) use proper symbol place on every slab panel").
- **One symbol in every slab panel** (the slab between the beam faces), the arrow across the panel's short side - the
  span onto the supporting beams.
- Placement, like the slab tag (FP10.3): in its panel, nearest the centre, clear of marks, brackets, symbols and grid
  lines; a spot 5 mm clear of marks is preferred, 0.4 mm from lines and 1 mm from text is the least. A span up the
  sheet: the arrow vertical and the two lines beside it, reading from the bottom. A panel narrower than the level
  text: the level in two lines under the arrow (`SFL` / `+5.95`). The arrow shortens (to 5 mm) where a bracket
  leaves less room; never across a beam face.
- Legend entry and a plan note: what the mark is (precast hollow core, one-way), who designs it (depth, topping,
  bearing), and that the analysis model's slab must transfer its load one way onto the supporting beams.
- Worked example: BANWA2 S-102, 2F slabs HC1 in all 82 panels; the RC roof keeps its cast-in-place slab tag
  (`bw_plans.slab_panels`, `hc_panels`, `plank_sym`).

### FP10.4 Columns and footings
- **Column marks on the foundation plan only** (user, 2026-10-17, NSO: "column mark show at foundation plan only"):
  every column starts there, so its mark is given once, with the footing (`F4,C1`, below). The floor and roof plans
  show the column symbol and its state (FP9.1) without a mark, which leaves room for the beam marks and slab tags.
  This supersedes the column mark beside each column on every floor plan [REC]. A column that starts above the
  foundation (on a beam, CX) is marked on the plan where it starts. Worked example: NSO 3101 A10
  (`nso_plans.plan_fd`; `col_marks` no longer called by `plan`).
- **Steel columns and stub columns starting above the foundation** (user, 2026-10-18, NSO markup of A25: "SC2 anchor
  to bottom right on plan"): the mark (SC1, SC2 …) at the **bottom right** of every symbol (TOP_LEFT anchor, clear
  of the outline), on the plan of the level where the column starts only; a stub on a beam or column top is a steel
  column with its own SC mark, not a separate "stub" kind. The section and weight go in the steel member schedule
  (FP14.2; in the legend until 2026-11-19), not beside each mark. Worked example: NSO 3102 A26, SC1 H 150 on G at the 2nd floor and SC2 (was RS1) on the roof beam
  level.
- **The column mark sits at a corner of the column symbol** (user correction, 2026-10-09, BANWA2 S-106 R08): above
  right = BOTTOM_LEFT, above left = BOTTOM_RIGHT, below right = TOP_LEFT, below left = TOP_RIGHT, with the same
  clearance. Take the first clear corner of the four, checking the whole text box against brackets, wall marks, grid
  lines, dimensions and the neighbouring marks; never a free-floating label in the bay. The mark does not change the
  symbol's state (continuing, lower-only, CX).
- Foundation plan: footing and column together at the footing's lower right, `F4,C1` [OFFICE; EIT §14.2].
- Every footing has its column, or a note of what it carries (SSK S1-01: an F2 in bay 12 – 13 with no column).

### FP10.5 Other members
- Stairs `ST-n`, lift walls `W-n`, steel members by designation ("H 200x200x8x12 - 49.90 kg./m."), canopy and tank
  slabs by their slab tag. In every table and schedule a steel section is followed by its weight per length,
  `PG 139.8x4.5 (15.01 kg/m)` (user, 2026-10-07; steel S3.8).
- **Trusses on a plan**: one erection mark per **support span**, marks shared only by spans of the same length and the
  same sections, each with a bracket over the span and the circled mark at its middle (steel S3.7).

---

## FP11. Levels [EIT §9; OFFICE; USER rule on finish]

### FP11.1 Datum
- Every plan set states the datum once, on the general-notes sheet and in each plan's notes: "±0.000 = … (e.g. top
  of road at the entrance) = MSL +x.xxx". SSK AR: ±0.00 = public road; the ST model space carries "REFERENCE LEVEL
  +73.00 = FFL +0.000", which disagrees and must be settled (open, D5).

### FP11.2 Structural levels [USER 2026-10-04]
- Floor levels on structural plans are drawn as **SFL, structural floor level**: the top of the structural slab
  (user, 2026-10-04: "usually for floor level we draw as SFL which stand for structural floor level"). The
  architect's level is **FFL, finished floor level**, on the AR plans only.
- **SFL = FFL − 50 mm** as the usual rule (user, 2026-10-04: "usually −50 mm from FFL"): `project.FINISH` = 50.
  Where a floor's finish is thicker or thinner (wet areas, raised floors, roof decks with screed and waterproofing),
  the engineer sets that finish (`FINISH_BY_CODE` per AR finish code) and the SFL follows it. Every SFL that is not
  FFL − finish is deliberate and shows as a step (FP9.5).
- Never copy a plan to the next floor without re-reading every level against that floor's AR plan (SSK 4th floor:
  bay 12 – 13 tagged +7.45, the 3rd-floor toilet level, under an AR roof deck of +10.70).
- Units and decimals: one choice per set (open, D1). EIT: metres, 3 decimals (`+7.500`); SSK sets: metres,
  2 decimals (`+7.50`).

### FP11.3 Level changes
- Slab steps: step symbol (FP9.5). Ramps: arrow with the levels at each end. Roof falls: `SLOPE` arrow with the
  fall (RC §14.4).
- **Fill concrete instead of a step** (user, 2026-10-12, CHATAM rev A3: "add hatch showing filled concrete 50 mm.
  refer to corridor level check every room on plan area except restroom and balcony need 50 mm. filled"): where the
  slab is flat at the lower level and a room floor stands higher (CHATAM guest rooms FFL +3.75 over the corridor
  +3.70), the difference is fill concrete. Hatch every such room area on the plan with the office fill concrete
  hatch (`S-HATCH`, AR-CONC at 2.0 in a 1:100 view, as the ST issue of 06/09/2026), give it a legend entry
  ("FILL CONCRETE 50 mm", FP14.1) and a plan note with the two levels. Check every room against the AR levels:
  bathrooms, balconies, corridors, lobbies and stairs at or below the reference level take none. Take the areas from
  the AR plan by script, never by eye, and leave the hatch clear of every text. Worked example: CHATAM 2F - 5F
  (`ar_rooms.py`: the room bands facade wall to corridor wall, each bathroom a box from the corridor wall to the AR
  wall faces round its name, the entry strip between the bathrooms kept in the room; `ch_plans.fill_concrete`).

---

## FP12. Dimensions on plans [EIT §8; guide §2.4, §2.4.1]

Dimension what is needed to build and nothing twice:
1. **Grids** (FP8): chain and overall, top and left.
2. **Members off the grid**: column faces or centres that are not on a grid, eccentric beams, beams between grids,
   from the nearest grid.
3. **Slab edges and cantilevers** from the grid (SSK 3rd floor: the 1.225 m overhang north of A was not dimensioned
   on the ST plan).
4. **Openings**: size and position from the grid.
5. **Steps and level changes**: position from the grid.
6. **Joints**: position and width.

Rules: tiers in order from the object outward (shortest chain nearest), never crossing, never through text; outside
the plan where possible; inside a bay only for an item that has no edge outside (guide §2.4.1). Dimension text 2.0,
parallel to the line, reading from the bottom or right (EIT §8.3).

---

## FP13. By type of plan

### FP13.1 Pile plan [RC §14.1]
Grid; every pile with its type symbol (office `hexagonal_pile`, `I-Pile`, explained in the legend); pile-cap outline
hidden for reference; pile positions dimensioned from the grid; **pile cut-off level** and **pile tip level** (boxed
or in the notes); pile type, size and capacity in the notes.

### FP13.2 Foundation plan [RC §14.2; OFFICE]
- **Piles under a pile cap are hidden** (user correction, 2026-10-08, BANWA2 SG02): a thin hidden pen (`S-PILE-I`,
  HIDDEN2) under the continuous, heavier cap outline, on the foundation plan and on the cap plan details. Check the
  plotted dashes on the small circles at 1:200 and on the details at 1:25 / 1:50; a layer named HIDDEN is not proof.
- **Pile arrangements in caps** follow the standard patterns (user, 2026-10-08, with the CRSI Design Guide for Pile Caps
  Fig. 4.4): 2 in a row; 3 in a clipped triangle with a flat head; 4 at square corners; 5 at four corners plus the
  centre; 6 in two rows of three; 7 staggered 2-3-2 and 8 staggered 3-2-3 in a rectangular cap; 9 in a 3 x 3 grid.
  Not a compact polygon chosen to reduce the cap area. Spacing and edge distance are project values (BANWA2: 3D and
  the engineer's edge distance). Reconcile cap areas and quantities across plan, details and schedules.
- **Every support is classified once**, beam, wall and slab connectivity checked (BANWA2: 17 tank-wall supports were
  missed by a column-only test); a wall load already in a support reaction is not added again.

- **A slab on single-pile caps used as drops** (user, 2026-10-12, CHATAM pool: "we will use F1 pile cap as a drop
  of 250 mm. thk pool slab", "draw the pool F1 caps on S1-01"):
  - the cap's top is flush with the slab top, so it hangs below the slab by its depth less the slab;
  - stations on the grid lines, on the beam lines that land on the slab's walls, and on the wall lines and corners;
    the spacing set by the slab (CHATAM 250: spans <= 4.65 m), not by the pile;
  - a cap under an edge wall is **moved in** until its face is flush with the wall's outer face: it never sticks out
    past the slab edge (CHATAM: 300 mm in, cap 800 under a wall 200); on a line where the building continues (grid A)
    it stays centred;
  - the caps carry their own mark only ("F1", no column mark); those off the grid are dimensioned in the member tier
    of the grid dimensions (FP12), those flush with a wall face are located by that face in a note, not dimensioned;
  - the column caps the slab also bears on take the slab and water of their tributary cells: recheck their piles;
  - the slab itself, when the engineer gives no detail, is a **note over it in the engineer's words** ("250 mm. THK",
    "DB16@150# TOP/BOTTOM", from the project data), and every section through it (the pool wall) uses that thickness.
  Worked example: CHATAM `calc\pool_piles.py`, `drawings\ch_fdn.py` (S1-01 rev A4).
- **Caps at more than one top level** (user, 2026-10-12: "lower A caps to -0.85 and add a pile to A3, A4"): the level
  of each cap and any pile the engineer adds over the calculated count are project data (`CAP_TOP`, `CAP_TOP_AT`,
  `CAP_PILES_ADD`), applied by the cap calculation, never by editing its output. The cap table gives the cut-off of
  the usual level; a note gives the other caps' top and how much lower their cut-off is.
- **Equipment foundations show what they carry** (user, 2026-11-28, NSO markup of A90 on the foundation plan: "overlay
  tank plan on top of foundation"):
  - a base for a tank, pump or other equipment carries the equipment's plan outline over it, grey (by others, thin):
    tanks as their true shape (a capsule, a circle), pumps as their zone;
  - the base outline stays the subject (`S-Footing`), its piles hidden; the mark gives the detail sheet ("FT1 (3309)");
  - the legend has a row for the equipment outline, naming its source drawing;
  - the base's own key plan and plan details on the detail sheet show the same outlines.
  Worked example: NSO 3101 FT1 (treatment tank, SN1-08) and FT2 (two 5 m³ water tanks and pumps, SN1-01) on I-150
  piles (`nso_plans.plan_fd`, `nso_tanks.tanks_plan`).
- **Tanks and pits stay clear of the building foundation, each on its own foundation** (user, 2026-11-28, NSO
  review of SN1-01: "move treatment tank and water tank away from building foundation then provide its own
  foundation using I15 - 6 m. length SWL 1 tonne each no need for soak pit"):
  - read the sanitary and other MEP plans for tanks, pits and pump pads as soon as they arrive, and overlay them on
    the foundation plan: NSO SN1-03 put a treatment tank pit 0.9 m below and over the pile cap 2/A, and SN1-01 a water
    tank on cap 3/A; the MEP sheets also disagreed with each other (6 000 L against 10 m³/day, positions, soak pits);
  - a buried tank's excavation stays outside the 45° line from the bottom edge of every nearby cap, a 1:1 cut taken
    from its base (NSO FT1: base 3.50 m from grid A, the cut 2.52 m from A at the cap bottom against 1.38 m needed);
    a pad's piles stay at least 3 D of the building piles away (NSO FT2: 1.75 m);
  - the pile count carries every load on the base, as the pile caps do: contents, tank, base, backfill and cover,
    live load; a rigid-pad check where the loads sit off the group centre (NSO FT2: 24 piles, not 20);
  - propose the positions with an overlay (plan and section) before drawing them; the engineer approves.
  Worked example: NSO `04 Code\calc\calc_tanks.py`, `07 Review\20261128 - NSO tank foundations - proposed
  locations.png`, sheet 3309.

Grid; footings (outline continuous, `S-Footing`) with piles inside; footing + column mark `F4,C1` at the lower right;
column stubs solid; **tie beams / ground beams** (mark `FB1`, `GB1`) where they are at this level; **lift pit**,
sumps and pits; top-of-footing level by note or tag; water-tank and equipment foundations (SSK: two 3 m³ tanks
beyond grid 15 with no support shown).

### FP13.3 Ground floor plan [RC §14.3]
The ground floor slab on beams (its beams are the ground beams): beam marks, slab tags, slab-on-grade panels (`GS`)
and fill concrete (office hatch, legend); steps to entrances and porches; link-way slabs and their boundary.
- **The slab on ground is hatched** (user, 2026-12-17, KHP S3-01 A1: "fill hatch area showing these are GS"): light
  grey 45 degree lines, 3.5 mm plotted, lighter than the AR grey, behind everything and clear of every text, with a
  legend entry. No hatch boundary (it would box the texts). The floor on beams stays plain.
- **No isolation joint outside the building** (user, same markup: "do we need IJ outside building?"): the joint round a
  column stops at the slab edge and at the building line; it is drawn only where slab meets the column inside.
- **A pedestal that ends at this floor with a steel column on it** takes the outline with an X, the X kept off the
  steel profile (user, same markup: "proper pedestal end symbol"); solid lines when its top is above the floor. Legend
  entry with the top level. Worked example: KHP `khp_ground.pedestal`, `on_beam`, `filled`.
- **Entrance balconies, landings and ramps get their own supports on the plan** (user, same markup: "add beams support
  balcony", "add these two column support ramp"): beams down to the next column line, columns under a ramp landing on a
  floor beam (half filled, FP9.1), the beam moved under them. Not left as "TBC".

### FP13.4 Upper floor plans [RC §14.3]
All of FP9 – FP12. Column states change with each floor (FP9.1). Cantilevers, canopies at the level they are cast,
link bridges to their supports.

### FP13.5 Roof-deck and roof plans [RC §14.4]
Slab falls and drain positions, parapets with size, upstands, lift overrun slab and lift roof, column stubs (`CK`)
for future floors, roof structure by others (steel roof: steel S1).

A **steel roof** on an RC frame is drawn as its own plans, each at the plan scale with the sheet layout of FP1.2:
the column-top / RC roof framing plan (posts on the column tops, actual section), the **truss bottom-chord bracing
plan** (chords, struts, tie rods, truss marks per support span with brackets, FP10.5) and the **top-chord purlin
plan** (purlins, sag rods, ridge, slope arrows). The trusses themselves follow on key sections, elevations, joint
details and the bill (steel S4.12, S7.8, S1.6). Worked example: BANWA2 S-103 - S-105, then S-201 - S-206.

### FP13.6 Enlarged views
Stair cores, lift pits, congested corners at 1:50 with a callout on the plan ("DETAIL n/sheet", guide §9.7) and the
view title naming the parent sheet (`SYMBOLS.md` rule 3).

### FP13.7 Initial layout from the AR plans (draft for the engineer's review) [USER 2026-10-17]

The first structural plans of a project, drawn from the architect's plans before the model and the calculation
(engineer, NSO 17/10/2026: "prepare structural floor plan for me to review ... just draft for review we need to done
calculation first anyway"; then "recheck beam layout with previous rule apply (beam align to AR wall face)", "make line
showing different level between area (i will beam to support stepped later if need)", "make this a initial rule").

1. **Measure the AR, never trace it by eye.** Read the AR drawing's columns, walls and room level tags into a data file
   in plan coordinates (grid 1 / the first row at the origin), and build the layout from it. Columns come from the AR
   column outlines (NSO: 300 squares on the AR layer `COL`, built from lines inside nested blocks: decompose the
   blocks), checked one by one against the grid before the first print; an AR background xref is checked the same way
   (FP15, its base point). Beams run column to column on the column lines.
2. **A beam under or on an AR wall has its face on the wall face** - the face the AR keeps flush with the column face,
   so beam, wall and column share one face. Collect the wall faces parallel to the beam within 200 mm of its line along
   its clear span (column face to column face); when a face is flush with a column face, put the beam face on it. A wall
   centred on the grid, or no wall, leaves the beam on the grid. Walls on the beam first (the floor above), then walls
   under it. This includes the perimeter beams of FP9.2 (the outer wall face is the outer column face) and edge beams
   placed by a slab edge (a beam the engineer places by a slab edge keeps that place). NSO: 134 of 231 beams moved
   25 mm (beams 250) or 50 mm (beams 200).
3. **Show every level change as a line.** Each area whose AR finished level differs from its neighbour (toilets, a
   porch, a lobby, a ramp) is its own slab zone, outlined on the AR room walls, its SFL = AR FFL - finish (FP11.2). Where
   two zones meet, draw a continuous slab-edge line (FP9.5), **whether or not a beam is under it**. Do not add a beam
   under a step on your own: the support of each step (a beam, a thickened slab) is the engineer's later decision, and
   a plan note says so. A zone that reaches the building outline runs to the slab edge, not to the inner face of the
   outer wall (a line inside an outer wall is not a level change). A strip under 0.8 m left by a beam or a wall is
   not a tag panel; every zone still carries one tag.
4. Everything else on these plans is a proposal: sizes PRELIM (drawn widths only) in a member table, assumptions in
   the notes, open items in the project's `STATUS.md`.
5. **Edges, voids and steps on the actual member faces** (engineer, NSO draft A7, 17/10/2026: "check beam alignment
   and slab alignment following the rule beam align to slab edge", "align beam to stair tread edge"). A beam beside a
   slab edge, a void or a level line has its face on that line. Build the void and the slab edge from the beam faces
   after the beams are placed, never from the grid bay. A beam at a stair has its face on the AR tread edge.
   A level change along a column line runs on the **column face**, not on the grid, and the beam's face is flush
   with it (engineer's DWG edit of NSO A15, 18/10/2026: GB1 on 4 and 5 between F and G with faces on the column
   inner faces 13.65 / 19.85, the line to the entrance +0.70). A perimeter beam is made flush using the actual
   column size, not an assumed one (NSO: C2 300, not 400, so the G beams sit on the column faces at 0.55).
6. **A void is the AR opening, not the grid bay** (engineer's own edit of the NSO A8 DWG, 17/10/2026). Take the void
   outline from the AR. Frame it with secondary beams whose faces are on its edges. Slab the rest of the bay (NSO 2F:
   the double-height void E - F 4 - 5 cut from the whole bay to the AR void 4.55 - 6.35, with B4 on both edges).
7. **Edges on curves follow the AR curve; the beam ends in a column** (engineer, NSO A7: "add curved beam"; A8 DWG
   edit). A curved slab edge gets a curved edge beam whose outer face is the edge. It runs into the nearest column, not
   to a grid line where nothing supports it (NSO 2F: B3 round the canopy arcs into the 4/G and 5/G columns; the side
   bands' edge beam B5 round the front corners into the G beam).
8. **Bands and canopies outside the frame are framed in concrete, not left to a screen** (NSO A8 DWG edit). Use
   cantilever arms from the end columns on the column lines (CB1 on E and F, flush with the column face on the
   outline). Add an edge beam on the AR outline that ties into the perimeter beam. A canopy slab may run through a
   colonnade line with no beam there, to a front edge beam on the AR outline (NSO 2F: no beam G 4 - 5; B5 a U from the
   G beams in bays 3 - 4 and 5 - 6). Which members exist is the engineer's decision. Propose them, and mark them PRELIM.
9. **A beam between two slab levels shows both faces** as continuous lines (NSO 2F: B1 on F 4 - 5 between the canopy
   +5.35 and the floor +5.05; `seen` beams in `nso_plans.plan`).

10. **A level with no AR walls and no level change** (a roof beam level) has its beams **centred on the columns**: the
    wall-face alignment of rule 2 does not apply. A level with **no floor** shows every panel as an opening, crossed
    VOID (FP9.4). Engineer, NSO A22 (18/10/2026): "all beam can align center to column because there are no AR wall
    and slab changed level at this floor also do not forget void symbol because there is no floor here".
11. **A beam carried by cantilever tips** spans between the tips: each span is its own member with its own bracket,
    and the tips are its supports. Engineer, NSO A22: "make mark for individual span because RB5 were supported by
    RB4C" (`nso_plans.spans`: a CB tip cuts the span; `regroup` splits the line). **The spans share one mark**, on
    every such line alike, grouped by the line's longest span (user, 2026-10-18, sketch on A30: RB6 / RB7 crossed,
    "RB5", "correct both side"; `regroup`: key position "tips", `_tipspan`).

**The engineer's own CAD edit is a markup** (NSO, 17/10/2026: "i will adjust by myself then you learn from me").
When the engineer edits the issued DWG:
- read it back with the Core Console (`DXFOUT` of a copy; never save over their file);
- diff each view block against the DXF it came from. Use model coordinates at 1:1 and ignore text that only moved by
  its alignment point;
- treat a pasted AR (its own layers, often bound) as reference, not structure;
- list every member moved, added, removed or resized. Then put each change into the layout data so the build
  reproduces it, and the general ones into these rules.

Worked example: NSO (`G:\My Drive\Works\##2026\20261017 - Nong Sarai Office Building`), `04 Code\model\ar_data.py`
(AR walls and level tags to `06 CAD\xref\NSO-AR-DATA_691015.json`), `04 Code\layout.py` (`align`, level zones in
`SLABS`, `CANOPY_EDGE`, `CURVED`, `BAND`), `04 Code\drawings\nso_plans.py` (`zones`, `steps`, `void_geom`);
drafts A1 - A9 of 17/10/2026 (A9 = the engineer's DWG edit of A8, `07 Review\...A8 - CAD`).

---

## FP14. Legend, notes and north arrow

### FP14.1 Legend (every plan sheet, under the plan title) [OFFICE]
**The column symbols only** (user, 2026-11-19, NSO markup of A64: "keep column legend", "keep only column legend"):
the column states of FP9.1 that appear on the sheet (continuous, stops under this level), and any column part that
ends under the level and is drawn hidden round the column: on NSO 3102 the base piece CS1 400 x 400 (user,
2026-11-19, markup of A65: "column end under legend missing?"). The foundation plan adds its pile symbol (FP13.2);
the pile cap outline explains itself with its tag and table (markup of A67: "delete" on the cap row). Beam, slab-edge, slab-tag, purlin, rafter and roof-edge rows are not listed:
the line types explain themselves on the plan. A sheet with no column symbol (a steel roof framing plan) has no
legend. This replaces the longer legend of 2026-10-17 and the steel-column text rows of 2026-10-18 (NSO A25); steel
member sections are in the steel member schedule (FP14.2).

### FP14.2 No plan notes; the sheet's table [OFFICE]
- **No notes block on a plan sheet** (user, 2026-11-19, NSO markup of A64: "delete" over the notes of every plan
  sheet; also 2026-10-20 for an issue, PROJECT_WORKFLOW W4.1). What a note would say goes on the plan as a label, in
  the general notes, or in the open items of the job README. The preliminary member table is not drawn either.
- **The sheet's table** sits beside the legend, under the plan title: the pile cap table on the foundation plan, the
  steel member schedule on **every sheet that shows structural steel** - the plans with steel columns, stubs,
  beams, rafters or purlins and the steel sections (user, 2026-11-19: markup of A65 "add steel member schedule here
  also"; "add steel member schedule every pages that have structural steel"; NSO 3103 - 3106, 3201), the same table
  number on each. Beside the legend, not under it, so two plans on a sheet still fit (NSO 3103 A69). On a design set the steel member schedule is **MARK and SECTION (kg/m)** only, with
  no notes (user, 2026-11-19, NSO markup of A64: the member, grade, number, length, weight and sheet columns and the
  table notes struck out; "show table with comment next page" - the table on the roof plan, not on the section
  sheet). An unconfirmed section is written with "TBC". The bill (lengths, weights, weight per plan area, steel
  S1.6) stays in the job's data for the estimate (NSO `nso_steel.schedule`) until a set calls for it. Worked example:
  NSO 3106, TABLE 22 (`nso_steel.marks`, `nso_sheets.steel_table`).

### FP14.3 North arrow and key plan [EIT §3]
North arrow on every plan sheet, same size and place; the plan always drawn in the same orientation as the AR plans
(SSK: no north arrow on S1-01 – S1-04).

---

## FP15. Architectural background and coordination [USER 2026-10-04]

- **What the AR drawings give is not restated** (user, 2026-11-19, NSO markup of A67: "no need to mention we refer
  to AR", "delete this note"): no AR finish levels, roof slope, roof-edge or sheeting notes, and no "AR roof to the
  stair wall" remarks on the structural plans and sections. The structural drawings give the structural members,
  their marks and sizes, their own levels where the structure needs them (pile cut-off, cap top), and the grids.

- The **current** AR plan of each floor is **xref'd** under the structural plan, all its layers forced to **colour 9**
  (light grey 0.13). It is never pasted or bound as blocks into the ST drawing: a pasted copy silently stays at the
  version it was pasted from (SSK revised file: AR plans of 4-3-69 and 5-3-69 under the 24-8-69 tender AR).
- AR layers that do not help the reader are frozen in the plan viewport (furniture, sanitary fittings, hatch patterns,
  dimensions) [REC]; walls, doors, windows, stairs and room names stay.
- The AR plan is placed by the grid (grid 1 / grid A on grid 1 / grid A), at its own scale (metres → × 1000).
- **When the AR file holds every floor on its own sheet** (CHATAM, user 2026-10-11: "add AR background as xref colour
  9", "AR staircase drawing every floor"): keep a colour-9 reference copy of the current AR drawing in
  `06 CAD\xref` (every layer 9, entities ByLayer, room-tag attributes and MTEXT colour codes too, hatch and
  dimensions left out; the received file is never edited), xref it once per plan, inserted so that the floor's grid
  1 / C falls on the plan's origin, and **XCLIP it to the plan's extents** so no AR sheet text or title shows. The
  stairs, lift and room walls then appear on every floor. Worked example: `04 Code\drawings\ar_bg.py` (copy, DWG,
  origins and clips) and `ch_plans.ar_background`.
- **Sections and elevations taken from an AR section** (user, 2026-10-18, NSO markup of A44 on the roof frame
  elevation: "overlay with grey AR"): the same colour-9 copy is xref'd behind the structural section, placed by a
  grid and the ±0.00 level (the AR section's grid bubble and level text read from the AR file), at the AR's own
  scale, and XCLIPped to the view. Where AR notes stand close over the structure, the clip follows the structure's
  outline (a polygon, e.g. a fixed height over the sloping roof) so no AR text is cut. Worked example: NSO 3201 A45,
  the roof frame SB1 over AR section C (`nso_section.ar_section`, `AR_SEC_C`, clip 120 mm over the SB1 top).
  - **The overlay is a coordination aid: it comes off once the structure is agreed** (user, 2026-12-08, NSO markup of
    A96 on 3201: "remove AR overliad"): the agreed roof section is drawn without the AR behind it. A detail that
    shows an AR element the structure carries (3201 DETAIL 1, the gutter on its bracket) keeps its AR background.
  - **A structure line the AR draws is read from the AR file, not from an AR note** (user, 2026-10-18, NSO markup of
    A45: "align top of rafter to this line (provided by AR)"): where the AR note and the AR drawing disagree (roof
    "3 %" written, the truss chord drawn at 5.24 %), the structure follows the line the engineer points to. Read
    its end points from the AR file once, into the project data, and derive the levels and slope from them; the
    notes and level marks are formatted from that data, never retyped. Worked example: NSO A46,
    `layout.AR_RAFTER_TOP` (SB1 top +10.14 at the front edge, 5.24 %). The analysis model follows only at its next
    revision; list it as open.
- **Before every review and every issue, run the overlay check** (FP16): ST over AR, level by level, grid, levels and
  columns compared, findings numbered. Every finding is either fixed or answered.

---

## FP16. Production and checks

1. **Data first**: grid, levels, finish, marks and plan positions in `project.py`; sizes and marks from the design
   (never invented, AGENTS.md §2).
2. Draw with the engine and helpers (`DRAWING_ENGINE.md`); symbols only through their helpers (`SYMBOLS.md`).
3. **Overlay check** (SSK `overlay.py`): every plan against the current AR plan of its floor:
   - GRID: every bubble on its grid line (tolerance 5 mm);
   - LEVEL: AR FFL − ST SFL = finish ± 5 mm. Tags are compared by **area**, not by position (FP10.3): an AR tag with
     the ST tags of its bay, or the nearest ST tag within 6 m in the same row band (between the same two row grids)
     when its bay has none, and the same the other way; an ST tag with no AR tag near it is counted in a note, not
     reported as a finding (its room is tagged elsewhere);
   - COLUMN: position (50 mm), size, columns in one set only.
   Sheets `out\SSK_overlay_L<level>.pdf` and `OVERLAY_REPORT.md`.
4. Plot with the CTB (FP3) and LTSCALE 45 (FP4); **look at every sheet at print size** (AGENTS.md §2.5): text
   collisions, tags on lines, bubbles, dimensions on the plan, the title on a grid line.
5. Run the checklists: FP17, EIT §17, guide §8.

---

## FP17. Checklist (every plan sheet)

**Sheet**
- [ ] A1, office title block, title and number filled once, no stale text under them, revision row for this issue
- [ ] Plot style `STRUCT-A1-A2.ctb`, LTSCALE 45, PSLTSCALE 0, entity ltscale 1
- [ ] Project font (FP6.1) in every style, width factor as set, text 2.0 mm; no text below 2.0 mm
- [ ] North arrow, legend (column symbols only, FP14.1), the sheet's table, no plan notes (FP14.2); plans centred
  (FP1.2); datum statement in the general notes

**Grid and dimensions**
- [ ] Grid from the one source; bubbles top and left; close bubbles staggered; grid chain and overall dimensions
- [ ] Off-grid members, slab edges, cantilevers, openings, steps and joints dimensioned; no dimension crossing or on text

**Members**
- [ ] Column states correct for this floor (continuous / sits on beam / stops under), as in the legend
- [ ] Beams below the slab hidden, beams seen continuous; every beam marked along its span
- [ ] Every slab panel tagged with mark and SFL (and thickness where it differs); cantilevers and canopies too
- [ ] Openings and voids crossed and labelled; stairs and lifts marked with their detail sheets
- [ ] Existing structure hatched and labelled; joints shown with width on every floor
- [ ] Every footing has its column or a note; lift pit and equipment foundations on the foundation plan
- [ ] Steel framing plans: double lines at projected width, posts as actual section trimming the chords, tie rods one
  line each on `S-ROD`, purlins beside the posts, truss marks per support span with brackets (FP9.2, FP10.5)
- [ ] Tables: every steel section followed by its weight per length (FP10.5)
- [ ] Every vertical member classified below / above the cut; lower-only supports shown (FP9.1); walls hatched fine grey
- [ ] Slab edge at the physical member faces, not the mesh edge (FP9.3); slab tags transparent (FP10.3)
- [ ] Beams under or on AR walls with their face on the wall face flush with the column face (FP13.7 rule 2); every
  AR level change a line on the AR room walls, no step beam added by default (FP13.7 rule 3)
- [ ] Brackets only on receiving main beams and CX-carrying transfer beams; marks at span midpoints with the FP10.2
  anchors and offsets; column marks at symbol corners, on the foundation plan only (FP10.4)
- [ ] Foundation plans: piles under caps hidden, standard pile patterns, every support in one cap (FP13.2); cap
  sections numbered on the cap plans with the exact cut-bar counts (RC §15.1)

**Coordination**
- [ ] Overlay check run against the current AR; every finding fixed or answered
- [ ] Every SFL = AR FFL − finish, or a deliberate step shown
- [ ] AR background xref'd, colour 9, current version; no pasted AR blocks

**Readability (at print size)**
- [ ] No tag, mark or note on a line; title clear of grid lines; nothing overlapping

---

## FP18. Open decisions (for the engineer)

| # | Question | Options | Until decided |
|---|---|---|---|
| D1 | Units on plans | EIT: dimensions mm, levels m 3 dp (`+7.500`) / SSK sets: metres, dimensions 2 dp (`5.00`) and levels 2 dp (`+7.50`) | Follow the existing project set (SSK: metres) and state it in the notes |
| D2 | Pens | `STRUCT-A1-A2.ctb` (FP3) / the legend table in the office model space (different values) | The CTB governs |
| D3 | Heights other than 2.0 mm | Grid bubble 3.3 (Ø 6.6), view title 4.0 and its scale line 2.5, slab tag block 1.5 | Office values for bubble and title; slab tag and scale line at 2.0 |
| D4 | Drawing numbers | Project series `S1-01` / EIT `PPPP-ST-3xxx-G-RR` | Project series |
| D5 | Datum | "±0.00 = public road" (AR) / "REFERENCE LEVEL +73.00 = FFL +0.000" (ST model space) | Ask before the first issue |
| D6 | Column stopping under | X in the outline (office legend) / hidden outline (EIT) | Office X |
| D7 | Hidden beam pen | 0.20 (colour 7, office) / one step heavier, as the slab edge (EIT Table 2.3 at A1) | Office 0.20 |

---

## FP19. History

| Date | Change |
|---|---|
| 2026-10-04 | Written for job SSK before its plans are drafted: office practice read from the SSK structural file, the user's rules of the day (plot style, LTSCALE 45, colour 9 background, cordia.shx 0.90 at 2.00 mm with the font a project setting), the SSK review findings as "never" rules, open decisions D1 – D7 |
| 2026-10-04 | FP11.2 SFL = FFL − 50 mm as the usual rule, and FP10.3 slab tags placed in their panel, not aligned with AR tags (user); the overlay check compares levels by area |
| 2026-10-11 | CHATAM first plan print (user: "linetype, scale, weight ... its all note in the rule"): A3 pens of `STRUCT-A3.ctb` (FP3) and LTSCALE 15 on A3 (FP4); review prints from AutoCAD, the FP17 checklist before the first print |
| 2026-10-12 | CHATAM rev A3 comments (user): the slab-side face of an edge beam hidden (FP9.2, SB1); fill concrete hatch over raised room floors, every room checked against the AR levels (FP11.3) |
| 2026-10-12 | CHATAM foundation (user): a slab on single-pile caps used as drops, caps flush inside the slab edge, the slab as a note in the engineer's words; caps at two top levels and added piles as project data (FP13.2) |
| 2026-10-06 | Review of the BANWA2 plans (user): main beams marked once per column bay with a length bracket (FP10.2); opening cross on the grid linetype, colour 8 (FP9.4, `S-OPEN`); no moment-release symbols on plans and steel framing as double lines at projected width (FP9.2); steel posts as their actual section (FP9.1); truss marks per support span (FP10.5, steel S3.7) |
| 2026-10-06 | Second BANWA2 review (user): the bracket solid grey with 45° ends of the text height / mark diameter, ending on the member's start and end lines (FP10.2, `S-BRACKET`); chords trimmed by the posts on every roof plan; tie rods one line each on the grid linetype (FP9.2, `S-ROD`); layers added to FP5 |
| 2026-10-06 | BANWA2: purlins on post rows beside the post (FP9.2, steel S7.8); steel roof plan set described (FP13.5) |
| 2026-10-07 | Weight per length after every steel section in tables (FP10.5, steel S3.8); FP17 steel items |
| 2026-10-17 | NSO draft plans (user): the initial layout from the AR plans, FP13.7 - columns and walls measured from the AR, beam faces on the AR wall faces flush with the column faces (also FP9.2), every level change a line on the AR room walls with no step beam added by default (also FP9.5) |
| 2026-10-17 | NSO A7 markups and the engineer's DWG edit of A8 (user): edges, voids and steps on the member faces; the void is the AR opening framed by secondary beams; curved edge beams into a column; bands and canopies on cantilever arms and edge beams; a beam between two levels shows both faces; the engineer's CAD edit read back as a markup (FP13.7 rules 5 - 9, FP9.4) |
| 2026-10-17 | NSO foundation plan (user): column marks on the foundation plan only; floor and roof plans show the column symbol without a mark; a column starting on a beam marked where it starts (FP9.1, FP10.4) |
| 2026-10-17 | NSO step symbol (user): a level change with no beam under it carries the step symbol - leg from the higher side, drop along the line, arrow into the lower side, the drop in mm (FP9.5) |
| 2026-11-23 | IHR markups of B3 and B4 (user): a cantilever from a column is a support of a horizontal line (FP10.2); purlins hidden with the edge purlins; steel stair stringers inside their own flight, the well clear (FP9.2) |
| 2026-11-22 | IHR markup of A3 (user): slab edge on the outer beam face wherever slab lies beside the beam (FP9.2); horizontal beam lines without columns are main beams, one bracketed mark (FP10.2); steel beams as one union outline with square corners; steel stair frame inside the AR stair box |
| 2026-11-22 | IHR markup of A2 (user): perimeter beams flush with the outer column face and the slab edge on it, every floor (FP9.2, BANWA 2 rule applied again) |
| 2026-11-22 | IHR draft A1 (user): review prints from AutoCAD, never the ezdxf preview (dashes of scaled views; FP3); main beams marked once with a bracket (FP10.2); column sheets with the full-height elevation (RC 15.2) |
| 2026-11-20 | IHR beam marks from the design (user): no GB series, ground floor and floors above in one B series; lines of one section and span class share a mark when its bars cover each with at most one bar more per face (FP10.1) |
| 2026-10-18 | NSO beam names and groups (user): B / RB / SB running numbers, ...C cantilever from the named beam, ...A all-span reinforcement; one mark per support type, top level and span (FP10.1) |
| 2026-10-18 | NSO markup of A24 (user): steel beams joining at a steel column stop 50 mm short of its true outline, the column drawn solid at the joint (FP9.2) |
| 2026-10-18 | NSO markup of A25 (user): steel column marks at the symbol's bottom right where the column starts, stubs are SC columns (FP10.4); steel columns listed in the legend as "SC1 - section (kg/m)" with no symbol (FP14.1) |
| 2026-10-18 | NSO markup of A27 (user): a lower roof framed below the next floor has its own plan, the rest of the building in grey colour 8 (FP1.1) |
| 2026-10-18 | NSO markup of A28 (user): the lower roof as a beam plan and a steel roof framing plan, cropped to its rows (FP1.1); roof members run to the roof edge (FP9.2) |
| 2026-10-18 | NSO markup of A29 (user): the roof edge is the AR outline with its curved corners; members clipped to it (FP9.2) |
| 2026-10-18 | NSO sketch on A30 (user): the spans of a beam on cantilever tips share one mark (FP13.7 rule 11) |
| 2026-10-18 | NSO markup of A43 (user): a slab at the top level of the beam beside it runs over the beam to its far face; the slab-side face hidden, no edge line across the beam top or the junction (FP9.2, FP9.3) |
| 2026-10-18 | NSO markup of A44 (user): purlins on top of the rafters run through, the rafters broken under them (FP9.2); marks keep off every line, and slide along the span when both midpoint places are on a line (FP10.2 exception); the AR section in grey behind a structural section taken from it (FP15) |
| 2026-10-18 | NSO markup of A45 (user): a structure line the AR draws is read from the AR file and wins over the AR note value (FP15) |
| 2026-10-18 | NSO markup of A46 (user): where the engineer stops the structure short of the AR edge, members end at that line in plan and section (FP9.2); flange lines at the exact thickness (steel S4.14) |
| 2026-11-08 | NSO markup of A53 (user): at a purlin crossing only the rafter's side lines stop; no rafter end line across or on the purlin edge (FP9.2) |
| 2026-11-08 | NSO markup of A54 (user): an eave purlin over the rafter ends; plan and section purlins from one list (FP9.2) |
| 2026-11-19 | NSO markup of A64 (user): plans centred on the sheet with their titles, legend and table (FP1.2); the legend keeps the column symbols only (FP14.1); no notes and no member table on plan sheets; the steel member schedule on the roof plan as MARK and SECTION (kg/m) (FP14.2) |
| 2026-11-19 | NSO markup of A65 (user): a column part ending under the level (base piece) in the legend (FP14.1); the steel member schedule on every plan framing steel (FP14.2); steel members of one section share one mark (steel S3.3) |
| 2026-11-19 | NSO markup of A68 (user): a beam on the toilet step line (GB2 rule, FP9.2); a purlin on every free roof edge (FP9.2); no VOID labels on a level without floor (FP9.4); the steel member schedule on every sheet with structural steel, beside the legend (FP14.2); drawn profiles = mark sections (steel S4.15) |
| 2026-11-19 | NSO markup of A67 (user): purlins marked on themselves, no pitch note (FP9.2); no pile-cap legend row (FP14.1); what the AR gives is not restated (FP15); no notes on any project sheet (PROJECT_WORKFLOW W4.1); grid chain inside the bubbles (guide §2.4.1) |
| 2026-12-08 | NSO markup of the Thai A96 (user): the AR overlay comes off an agreed section; a detail of an AR element keeps it (FP15) |
| 2026-10-10 | From the user's corrections of 08 - 09/10 recorded in the BANWA2 work transfer R01 of 09/10/2026, `instructions/PLAN_ANNOTATION_IMPROVEMENT.md` and `DRAWING_QUALITY_LESSONS.md`: vertical members classified below / above the cut, RC walls with a fine grey hatch (FP9.1); slab edge at the physical member faces (FP9.3); mark at the reference-span midpoint, bracket only for receiving main beams and transfer beams carrying CX columns, MIDDLE_CENTER bracketed / BOTTOM-TOP_CENTER plain anchors, collision order (FP10.2); transparent slab tags (FP10.3); column marks at symbol corners (FP10.4); piles under caps hidden, standard pile patterns, every support classified once (FP13.2) |
