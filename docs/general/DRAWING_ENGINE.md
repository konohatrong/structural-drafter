# Drawing Engine Reference (`drafter/td_engine.py`, all structure types)

How the shared engine builds a drawing set: the model-space structure, the blocks, the title block, linetypes and
pens, the functions a job calls, the checks, how to work with the output in AutoCAD, and the pitfalls. It applies to
every current set (the R2 typical details, the SRT steel truss) and to every new one.

- The pipeline around the engine (calc → build → look → plot → test → review), commands and environment:
  `DRAWING_PRODUCTION.md`.
- Where annotation goes: `ANNOTATION_ALIGNMENT_GUIDE.md`. Symbols and their helpers: `SYMBOLS.md`.
- History: the engine was written for the standard set R1 (`jobs/standard_set/MODEL_SPACE_SHEETS.md`, 2026-09-29),
  extended for R2 (`jobs/standard_set_R2/MODEL_SPACE_SHEETS.md`, 2026-09-30) and for the steel set SRT
  (2026-10-03), and moved to `drafter/` on 2026-10-03 with the output unchanged.

---

## 1. Using the engine in a job

```python
# <job>/<job>_engine.py
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))          # repository root: the drafter package
sys.path.insert(0, str(HERE))

from drafter import td_engine                     # the module, to set options
from drafter.td_engine import *                   # the helpers
PROJ.update(code="ABC", project="...", date="dd/mm/yyyy", stage="D", rev="A")
td_engine.REVS = [("A", "ISSUED FOR REVIEW", PROJ["date"])]
td_engine.KEYPLAN_2 = "(...)"
td_engine.LEADER_ORTH = True                      # opt-in options (section 6)
td_engine.WRAP_UNITS = True
TABLES.clear(); TABLES.update({"KEY": (1, "NAME"), ...})
from drafter.steel import *                       # steel sets only: steel layers + helpers
```

- **One document per process.** `td_engine` creates its DXF document when it is imported. Build one set per process;
  a driver that builds several sets runs each in its own process (`build.py all` in R2).
- **Set options on the module** (`td_engine.LEADER_ORTH = True`), not on a star-imported copy of the name.
- **Never copy the engine into a job.** Change it in `drafter/`, keep a new behaviour opt-in, and run every test.

| Project data / option | Meaning |
|---|---|
| `PROJ` | Code, owner, project, location, office, date, stage, revision: fills the title block and `dwg_no()` |
| `SHEETS` | `[(series, [title lines], scale text), ...]`, one per sheet, in order |
| `REVS`, `REVS_BY_SHEET` | Revision rows for every sheet, or per sheet (a sheet added at a later revision) |
| `KEYPLAN_2` | Key-plan text, e.g. "(TRUSS T1)" |
| `STATUS` | Title-block status stamp, two lines. Default `("FOR REVIEW", "NOT FOR CONSTRUCTION")`; set for an official issue (`standard_drawings/README.md` §2). A one-line stamp (second line empty) is centred in its box |
| `TABLES` | Table register: key → (number, name). `TABT(key)` gives "TABLE n - NAME", `TAB(key)` the citation "TABLE n" |
| `SC` | Arranging scale of the sheet composition (25) |
| `LEADER_ORTH`, `WRAP_UNITS` | Opt-in options (section 6) |
| `TB_OPTS` | Title-block options, all opt-in, set before `tb_define()` (empty: the office block unchanged, proved on the ladder job's 240 block entities): `people` (names for DESIGNED / DRAWN / CHECKED / ENGINEER), `approved`, `approved_date`, `licence_rows` (False: no COE licence and signature rows), `authority` (False: no local authority and owner approval boxes; the key plan takes their 36 mm), `notes` (the sheet notes), `office_style` / `office_scale` (a font for the office name, e.g. TH Sarabun New for Thai), `keyplan_ground` (False: no ground line in the key-plan box), `keyplan_margin`. `keyplan` (False: no key plan; the revision table grows into its place and `TB_REV_ROWS` is set to its rows, the status stamp stays put). `signatures` [(label, [lines]), ...] with `sig_style` / `sig_scale`: a table of the signing parties (e.g. the structural engineer with name, licence and address, and the licensed architect left blank), each with a signature cell and every party's box as tall as the tallest ("make name box same size as engineer"), in place of the design office band; the band grows and the revision table or key plan gives up the height (RPM, 17/10/2026). First used on RPM Staircase R1 (user, 2026-10-16) |
| `acad.ALLOWED_FONTS` | Fonts the plotted PDF may use (font check). Default Arial Narrow; a project adds a font it uses on purpose (RPM: `THSarabun` for the Thai office name), never to hide a mis-encoded symbol |

The build driver (`build.py`) then does: build the views and sheets, `finish()`, delete `Layout1`, audit the DXF
(audit errors go through `warn()`), save the DXF, write the block index (`index_csv`), and exit 1 if
`td_engine.WARNINGS` is not empty. `jobs/steel_roof_truss/build.py` is the shortest example.

## 2. Model space and blocks

**Model space holds every drawing at real size** (1 unit = 1 mm), as blocks.

| Block | What it is | Drawn at | Inserted at |
|---|---|---|---|
| `TB-A3-NRW` | Title block: frame, zones and title strip; project and sheet data are attributes | Paper size | 1, in each **layout** (paper space), not in model space |
| `DET-<sheet>-<id>` (e.g. `DET-1112-2`) | One view or detail: geometry, bars, leaders, notes, dimensions | **Real size**; text and arrows sized for the view scale (2.0 mm × S) | `viewport()` places it at 1/S on the paper-size sheet, which is then scaled by `SC`: SC / S in model space (1 for a 1:25 view, 2.5 for 1:10) |
| `VT-<sheet>-<id>` | View title with bubble and scale text | Paper size | `SC` |
| `TBL-`, `NOTES-`, `KEY-<sheet>-<n>` | Tables, note blocks, keys and legends | Paper size | `SC` |

- **Composing a sheet:** a sheet function works at paper coordinates (0 – 420 × 0 – 297). When the next sheet opens,
  or in `finish()`, everything composed for it is scaled by `SC` and moved to x = i × `SHEET_DX` (460) × `SC`. A
  no-plot sheet edge (`S-SHEET`) and drawing area (`S-TB-AREA`) mark it.
- **Detail id** is the number in its view-title bubble: `DET-1113-A` is section A on sheet 1113. The block's base
  point is the lower-left corner of its extents.
- **Dimensions inside a detail block** measure its real-size geometry, so they read 5000, not 100, at any scale.
- **Paper space:** one layout per sheet (tab named after the series), with the title block attributes and one locked
  viewport onto the sheet's model-space area. Plotting a window straight from model space gives the same result.
- **Views at their own scale:** each view function draws at its own S (steel: 1:50, 1:20, 1:10, 1:5, 1:1). RC
  typical details are N.T.S. and all use S = 25.

## 3. Title block `TB-A3-NRW`

The drawing area is a rectangle on `S-TB-AREA`; the paper edge is on `S-SHEET` (both no-plot). The frame is
`FX0, FY0, FX1, FY1` = 20, 10, 410, 287 (A3; binding margin 20).

| Attribute tags | Content |
|---|---|
| `DWG_NO`, `SHEET`, `SCALE`, `DATE` | Drawing no., "SHEET x OF y \| A3", scale, date |
| `TITLE_1` – `TITLE_3` | Drawing title lines (from `SHEETS`) |
| `PROJECT`, `LOCATION`, `OWNER`, `OFFICE`, `OFFICE_ADDR` | Project data (from `PROJ`) |
| `REV_1` … `REV_4`, with `_DESC` and `_DATE` | Revision rows (REV_1 = top row). A description must fit its 38 mm column: 36.5 mm of text, about 26 – 30 characters |
| `KEYPLAN_1`, `KEYPLAN_2` | Key-plan text |
| `STATUS_1`, `STATUS_2` | Status stamp ("FOR REVIEW / NOT FOR CONSTRUCTION") |

**Every value is measured against its cell** (`tb_check`, called by `tb_values`; 2026-10-22). `tb_define()` gives each
attribute its room through `att(..., room=)`: from the insertion point to the cell line less `TB_CLEAR` (0.5 mm), or
the cell less 0.5 mm each side for a centred field; `TB_FIELDS` holds (room, height, style) per tag. A value wider
than its room is a `!!` line, once per field and value, naming the first sheet - shorten the text, never the check.
Widths come from the Arial Narrow metrics of the notes (`fonts.text_w`); a field in another font (a Thai office name)
or with characters outside Latin-1 is not measured. A project title block (above, BANWA2) records no rooms, so its
fields are not checked unless its own code calls `att(..., room=)`. Case: RPM issue R3 (22/10/2026), the description
"FOR SUBMISSION: F1 MID LANDING ON PILES" (50.7 mm) ran into the date column on all 29 sheets with a clean build. The check
also found the engine's own default: "AS SHOWN" (Arial Narrow Bold 2.0, 12.6 mm) in a SCALE room of 12.0 mm; the
SCALE | DATE divider of the office strip moved from 14 to 15 mm right of the drawing-number column (23/11/2026,
`steel_roof_truss`, `steel_portal_frame`; the DATE value keeps 18 mm). The office standard sets, issued before it,
show this 1 mm move on their next build: it goes out with their next revision.

**A project title block** is a new block with the same attribute tags and an `S-TB-AREA` rectangle. In AutoCAD,
INSERT the project DWG under the name `TB-A3-NRW` and choose to redefine; the attribute values on every sheet are
kept (`ATTSYNC` if needed). The sheet layouts are designed for A3; an A1 set switches the paper with `use_paper()` (§6) and lays out its
own sheets (positions only; the details do not change).

A project title block can also be set up **in job code**, without touching the engine: BANWA2 (`plans/bw_engine.py`)
imports the office's `Head_satoA1` DXF (DXFOUT of the DWG) into a block `TB-A1-SATO`, adds attribute definitions
with the engine's tags at the office fields, sets `td_engine.TB_NAME`, the frame globals `FX0 … FY1`, `TBW = 0` and a
`dwg_no` function for the project series; `new_sheet()` / `finish()` then fill it as usual.

## 4. Linetypes and pens

- **Linetypes:** AutoCAD `acadiso.lin` definitions, verbatim, kept in `ACADISO` so a build needs no AutoCAD profile.
  - LTSCALE = `LTS` = 3.75 (model), **PSLTSCALE 0**, MSLTSCALE 0 (set by `plot.py` and saved into the DWG).
  - Plotted dash = pattern × 3.75 / 25 = 0.15 × the .lin value.
  - Hidden = HIDDENX2 (1.9 / 0.95 plotted), fine hidden = HIDDEN (0.95 / 0.48), centre and cutting plane = CENTER
    (4.8 / 0.95 / 0.95 / 0.95), property = PHANTOM. Steel adds `EIT_GRID` (12 / 2 / 2 / 2) in `drafter/steel.py`.
  - Keep paper-space linetypes continuous: PSLTSCALE 0 applies LTSCALE there too.
- **Pens by colour** (`drafter/pens.py`, `PEN`): each ACI colour is one lineweight, and the plot scripts build the CTB
  (`NRW-EIT-R2.ctb`) from it. Layer lineweights are generated from the same table (screen only), never set by hand.

  | Colour | Pen | Used for |
  |---|---|---|
  | 1 red | 0.50 | Main bars, dowels |
  | 30 orange | 0.35 | Ties, stirrups, secondary bars |
  | 4 cyan | 0.35 | Concrete cut, steel outline (cut / subject), title text |
  | 5 blue | 0.25 | Concrete seen, steel seen beyond, joints, soil |
  | 6 magenta | 0.25 | Cutting plane, symbols, bolts, detail callouts |
  | 3 green | 0.18 | Leaders, centre lines |
  | 2 yellow | 0.18 | Dimensions |
  | 7 white | 0.18 | Text, detail inserts |
  | 10 | 0.70 | Sheet frame |
  | 8 grey | 0.18, screened 50 % | Breaks, zone grid, dimension extension lines, steel centre lines and hollow-section walls |
  | 252 grey | 0.25, screened 50 % | Hidden concrete and steel, background elements |
  | 9 grey | 0.13, screened 50 % | Hatch, weld hatch, viewport, sheet edge |

## 5. Functions a job calls

| Group | Functions |
|---|---|
| **Views** | `capture(fn, ox, oy)` runs a view function at a model-space origin (views sit far apart, e.g. 10 m), lays out its leader notes, checks its dimensions, stores its extents in `EXT[key]` and turns it into a `DET-TMP…` block |
| **Sheets** | `new_sheet(i)` (0-based) inserts the title block and returns paper coordinates 0 – 420 × 0 – 297; `viewport(ps, key, scale, px, py_top)` inserts the view block at the given scale (returns x, width, height); `view_title(ps, x, y, name, scale_txt, (id, sheet))` titles the view just placed and renames it `DET-<sheet>-<id>` (x = None aligns to that view); `finish()` closes the last sheet and adds the layouts |
| **Paper blocks** | `tbl(ps, x, y_top, widths, heads, rows, align, title=TABT(key))`, `table`, `notes_block`, `bar_end_legend`; `group(prefix, fn, …, g_kind=, g_title=, g_scale=)` turns anything a job draws on the sheet into a block (the `g_` prefix keeps the index keywords apart from the function's own) |
| **Annotation** | `note_cfg(...)` per view; `leader(sp, tip, knee, text, S, side, width, mark=, ring=, bolt=, dot_tip=, fixed=)`; `callout`, `callout_list`; `level`; `TABT`, `TAB` |
| **Dimensions** | `dim(sp, p1, p2, base, S, angle=, text=, tside=)`, `row_label` (tier labels), `zone_band` (stirrup zones) |
| **Drawing** | `line`, `pline`, `text`, `mtext`, `hatch` / `pscale`, `dot`, `arrowhead`, `zbreak`, `zigzag`, `earth_band`, `nf_hatch`; bars `bar`, `strip`, `rdot`, `stirrup`, `crosstie`, `lap_crank`, `dist_line`, `dowel_end`; `grid_bubble`, `pour_header`; steel helpers in `drafter/steel.py`; revisions: `REVS` (the A3 block has `TB_REV_ROWS` = 4 rows; more gives a `!!` warning - list the latest four); stairs, guards and ladders in `drafter/steel_access.py` (opt-in: work points, detail boxes, member breaks, stringers with hidden treads, tubes with bends, bolts and anchors as built, ladder views, cage plan) |
| **Checks** | `warn(msg)` records a `!!` problem; `check_dims()` runs inside `capture()` |
| **Output** | `index_csv(path)`: every block with its kind, sheet, title and scale (the library index) |

The full symbol list with layers is in `SYMBOLS.md`.

## 6. Opt-in options

Off by default, so a set that does not set them is unchanged. SRT sets both.

- `LEADER_ORTH = True`: straight or orthogonal L leaders, routed so none crosses another leader, a note or a dimension
  (guide §9.1). `ORTH_RISE` = 5 mm puts the note off a horizontal edge on the free side; `ORTH_LEG_MIN` = 3 mm is the
  shortest vertical leg an L may have.
- `leader(..., bolt=hole Ø)`: the tip is the bolt centre and the leader starts on an open circle of `BOLT_RING_K` =
  1.25 × the hole (guide §2.1).
- `WRAP_UNITS = True`: notes wrap with `drafter.fonts.wrap(..., keep_units=True)`, so a number never leaves its unit
  on the next line (guide §2.4.2).
- `drawn_conventions()` (user rule, 2026-11-28; first on NSO A85): `DRAW_COVER` 35, `BAR_FILLET` 20, `DOT_PAPER`
  0.55, `HATCH_EDGE` True (RC §19.4.1, EIT §19.2.1). The job places bar lines with `bar_line(true_offset)` (35 when
  set, else the true offset it passes), bend-centre dots with `bend_r(db)`, and dots on a bar or stirrup line with
  `dot_off(r, d_line)` (20 when set: the fillet-centre line; it is also the stirrup corner radius); `bar()`, `rdot()`,
  `beam_schedule.draw_section` and `hatch()` follow the options themselves. `hatch()` then draws a grey boundary
  polyline per path and moves boundary and hatch to the front of the layout's entity space (drawn first; the order
  survives the per-scale DWG copy), and warns on a hatch layer that is not grey. A job that turns the options on also
  makes `S-HATCH-SAND` grey. The issued standard sets do not call it until their next revision. A project that
  builds against a toolkit branch not yet merged sets `$env:DRAFTER` to that worktree (`paths.py` of the project
  template reads it; NSO's does).

- `use_paper("A1", ctb="STRUCT-A1-A2.ctb", colour_map=STRUCT_A1_A2, ltscale_equiv=45)` (2026-10-04, first on
  `jobs/steel_portal_frame`): A1 sheets (EIT §3.2 margins 15 / 30, a 100 mm title strip drawn from the A3 strip
  scaled by 100 / 70, zones 12 x 8, title block `TB-A1-NRW`), the office plot style named in every page setup,
  the engine colours moved to the office pens by `finish()` (`STRUCT_A1_A2`: the greys kept), and LTSCALE = the
  office 45-at-1:100 rule in this 1:SC composition (45 x 25 / 100 = 11.25). Call it after `from drafter import
  td_engine` and **before** the star imports of `td_engine` and `steel`. A3 sets never call it and are unchanged
  (verified by DXF diff of every job). The job's plot script passes `paper=acad.PAPER_A1`.

- **Second language** (`drafter.i18n`; engineer 07/12/2026: "create another drawing as Thai version with some
  specific word can be in english"; first on NSO, Thai edition of A95). Set by the environment, not by the job, so the
  same build makes either edition: `DRAFTER_LANG=th` draws every label and note paragraph from the dictionaries in
  TH Sarabun New (style `AN` -> `THS`, `ANB` -> `THSB`, shaped by `thai.cad_thai`; the English-only labels and the
  dimension values too, `i18n.style_for` / `i18n.dim_style`: one font on the sheet, engineer 08/12/2026), and the
  build names its files
  `..._TH` (the standard sets' `build.py`, NSO `nso_sheets.BASE` / `plot.py`). Dictionaries: the toolkit's
  `drafter/i18n/th.json` (the standard sets' strings) and the project's own file in `DRAFTER_I18N` (NSO
  `04 Code\drawings\i18n_th.json`); terms in `docs/general/THAI_TERMS.md`. The hooks: `text()` / `mtext()` draw the
  translation; `fonts.wrap`, `wrap_s` and `gn_notes.wrap_s` translate a paragraph **before** wrapping it, at the
  spaces the Thai keeps between phrases; `fonts.text_w` measures the translated string in its own font, so every
  layout check sees the Thai. A Thai string with a character TH Sarabun New lacks (Ω, ρ, Σ, Δ, α, →) is drawn as
  TEXT runs side by side on one baseline, that run in Arial Narrow (`i18n.fallback` / `mixed_text`), so the plot's
  font check stays clean. Three things AutoCAD does differently with Thai (engineer's markup of the Thai A95,
  07/12/2026: "check text alignment, space, gap"):
  - a BOTTOM-aligned TEXT sits on its font's descender line, and TH Sarabun New's descender is 0.96 of the text
    height against Arial Narrow's 0.30: a bottom-aligned Thai line rose 1.3 mm into the table or line above, while the
    item numbers and reference lines (Arial Narrow) stayed. `i18n.place` draws it on its baseline at the English
    baseline instead; TOP and MIDDLE are cap-height based in both fonts and stay. A Thai title a job draws itself in
    `THS` with a BOTTOM alignment (NSO view titles, the drawing-list headings) gets the same lift, 0.96 x its height
    above the point: leave that room above it (NSO 3001: the 5.5 mm heading ran 4.4 mm into the table over it, markup
    of A97 "refine alignment");
  - AutoCAD re-wraps Thai MTEXT inside its box at its own word breaks (a leader note one line longer than measured):
    Thai MTEXT gets width 0 (the lines are wrapped already) and "exactly" line spacing;
  - Thai has no spaces between words, so a word wider than its column cannot wrap: `i18n.check_lines` prints
    `!! i18n: '<word>' is n mm in a w mm column` and the translation gets a shorter word or a space.
  `DRAFTER_LANG=collect` builds the English set and records every string it writes (labels and paragraphs apart) to
  `DRAFTER_I18N_DUMP`, the list to translate; a Thai build writes the strings it left in English to
  `DRAFTER_I18N_MISSING`. Off, the output is byte-identical (standard sets and NSO checked by DXF diff, 07/12/2026).
  Text written past `text()` (an imported block's TEXT, e.g. NSO's TABLE 1 fill) calls `i18n.draw` itself; so does a
  dimension text with words ("5 PANELS @ 1000 = <>", KHP `khp_roof.hdim`: `cad_thai(i18n.tr(t))`), which is not in the
  missing list: search the Thai DXF for English words left over.

Without `LEADER_ORTH` the leader form is chosen per target (the R2 rule): a target on a vertical line, a corner, a dot
or an area gets one horizontal leader at its height; a target on a horizontal line gets the inclined 45° / 60° leg
(`_target_kind`, `_rise`, `_snap_tip`).

## 7. Checks and review tools

- `check_dims()` flags dirty dimensioning in every view (guide §2.4.1). It ignores weld hatch (`S-WELD`) and hatch
  boundaries (`Defpoints`), and treats collinear dimension lines as one chain.
- **Layout guards:** `notes_block` warns when a block runs below the frame; `tbl` when a table runs into the title
  strip or has no number; `viewport` when a detail leaves the drawing area; `view_title` when its note falls below the
  frame. A text change on one view can push a neighbour out, so rebuild the whole set and read every `!!`.
- `build.py` prints in UTF-8, because the warnings quote ≥, ℓ, ≈.
- Review a single detail: `python jobs/standard_set_R2/crop_det.py <set> DET-xxxx-n` crops it from the plotted PDF;
  `render_block.py` renders a block without AutoCAD (its dimension text placement is approximate).
- The plot scripts remove library DWGs of details that no longer exist in the set.

## 8. Working with the output in AutoCAD

| Task | How |
|---|---|
| Edit a detail | BEDIT `DET-1112-2`; every sheet that uses it updates. A change that should last goes into the generator, or it is lost on the next build |
| Move a detail to another sheet or title block | Move the `DET` insert together with its `VT` title |
| Use a detail in a project drawing | INSERT `library/DET-xxxx-x.dwg` at 1/scale (scale in `library/INDEX_<set>.csv`) into a paper-size sheet. For full-size model work insert at 1 and set LTSCALE for the line types |
| New title block for a project | Section 3 |
| Change a detail's scale | In the generator: the view's `S` and its `viewport(…, scale, …)` call. Scaling a block by hand scales its text and arrows too |

**Per-scale model space: the CAD the engineer edits.** One DWG per base scale (user, PK61 2026-11-05: "do not make
as block let me able to edit"; NSO 2026-11-08: "keep plan element explode for me to edit ... we do 1:100 for plan
then scaled 2 times for 1:50 section block and 10 times for 1:10 block").
- **Model space:** every sheet is laid out as on paper and scaled by B / `SC` about its corner, with the sheets side
  by side. A view at the base scale B is exploded at full size (1 unit = 1 mm of the building), and so are the view
  titles, notes and tables (at × B).
- **Other scales:** a view at another scale S stays one `DET` block inserted at B / S. In AutoCAD a scaled block's
  linetypes are drawn at world size, so one LTSCALE (`project.LTSCALE` × B / 100) serves the whole file.
- **Layouts:** each one keeps the title block and one locked viewport at 1:B.
- **Which sheets go in which file is the engineer's choice.** On NSO the plans and the roof section share the 1:100
  file (the 1:50 section × 2, the 1:10 detail × 10), and the beam schedule is a 1:25 file. On PK61 the base was the
  smallest view scale on each sheet.
- **Checks:**
  - the DXF audit;
  - every exploded dimension measures its own text (a value written in m, "~1.0 m", is read as mm);
  - AutoCAD plots each file, and every page is compared with the composed plot (ink XOR, 1 px tolerance).
- **Exploded pattern hatches** (NSO Rev C, 2026-11-08). ezdxf's explode can leave a pattern hatch with its pattern
  lines scaled a second time. On 3304 the ANSI31 spacing went from 28.3 to 4489, and AutoCAD plots the stored lines,
  so the sections came out near empty. Set each exploded hatch's lines (base point, offset, dashes) from the block's
  own hatch through the insert matrix (`keep_patterns` in NSO `scale_cad.py`). Do not rebuild them from the pattern
  library: the office hatches set their own spacing, and a rebuilt phase fails the plot comparison.
- **Delivery:** to `07 Review\<print> - CAD\`, with the plot style, any xref re-pathed to `xref\` and a README.
- Worked examples: PK61 and NSO `04 Code\drawings\scale_cad.py`.

## 9. Pitfalls (all met on real sets)

- **ezdxf 1.4.4 `Hatch.translate()` scales the pattern a second time.** A pattern hatch drawn at its pitch and then
  moved (a view built at the origin and translated to its model-space place) gets its pattern-line offsets multiplied
  by the pattern scale again: ANSI31 at `pscale(.., 25, 1.6)` plotted at 20 mm instead of 1.6 mm (NSO 3303 and 3306,
  markup of A76, 2026-11-22: "proper hatch seen beam B6"; 3201's AR-CONC came out denser). Move views with a helper
  that measures the first pattern line's offset before and after and scales the pattern back
  (`e.pattern.scale(factor=before / after)`): NSO `nso_engine.move()`. A `transform()` with a real scale is fine; check
  a new view's hatch in the built DXF (`hatch.pattern.lines[0].offset`).

- **A picture pasted into a provided title block is an OLE object** (OLE2FRAME, "Picture (Device Independent
  Bitmap)"; NSO title block of 2026-11-19, the client's logo). ezdxf cannot transform or draw it, and the per-scale
  conversion cannot carry it. Extract its bitmap (the first BITMAPINFOHEADER in the OLE data) to a PNG, record the
  frame's rectangle, and place an IMAGE on that rectangle on every layout (`doc.add_image_def` once,
  `add_image` per layout). On an issue the PNG travels in `xref\` with a relative IMAGEDEF path, as the AR xref
  does. Received in a block drawn at another scale (NSO: 1/20 inside an insert at x 2), the title block is copied
  out at full size with every entity, ATTDEFs and nested blocks included, and the received file is never edited.
  Worked example: NSO `04 Code\drawings\title_block.py`, `nso_engine.LOGO`, `publish_issue.py`.
- **Drop a received drawing's frame by its layer and type, never by size alone.** A filter that took every line
  wider than 0.9 x the drawing for the frame also took the long-span slab top line of the engineer's slab
  detail (4.0 m, layer 0, 0.91 x the width): the section printed without its top (user, 2026-11-27, markup of
  NSO A82: "line missing"). Full-width polylines on the frame layers only (`nso_slab.frame`); list what the
  filter drops and look at it.
- **ezdxf's Importer drops DIMENSION entities.** A received detail imported into the set lost all 12 of its
  dimensions (NSO slab detail S1, 2026-11-19). Explode each DIMENSION in the source copy into its drawn lines,
  arrows and text before importing (`dim.explode(target_layout=src.modelspace())`); the detail then plots as
  drawn. A received detail is used as drawn - bars, dimensions, leaders, its layers and colours (restored
  after `finish()` with the title block's) - and only its own frame and title band give way to the set's view
  title (FP1.4). **Its texts take the office style** (Arial Narrow, `AN`; user, 2026-11-19: "check font for slab
  detail not align to office standard" - the received styles were on cordia.shx): every TEXT and MTEXT set to
  `AN`, width 1.0, MTEXT font codes removed, the heights kept. Worked example: NSO `04 Code\drawings\nso_slab.py`,
  on 3302.

- **PSLTSCALE is stored per layout** (bit 1 of the LAYOUT flags). A layout created by ezdxf defaults to 1, and a
  `PSLTSCALE 0` typed once only reaches the current layout: only page 1 plotted right and the other pages plotted
  every pattern × 25 (R2, "weird linetype scale in 1123"). `finish()` sets `layout_flags = 0` on every layout and the
  plot script sends `PSLTSCALE 0` after each `CTAB`. Check dash lengths on a page other than the first.
- **CTB lineweights:** ezdxf `PlotStyle.set_lineweight()` appends a new table entry on a float mismatch (0.35, 0.18 …),
  and AutoCAD ignores entries past its 27 standard ones (the ties plotted at maximum width). The plot scripts set the
  index of the nearest standard entry.
- **Never set an entity `ltscale` inside a detail block:** dashes would plot scale × too long, and short dashed lines
  become continuous.
- **One set per process** (section 1).
- **A keyword that collides with a wrapper's own:** an early `title=` keyword of `group()` silently swallowed
  `tbl(title=…)`; wrapper keywords now start with `g_`.
- **Layout is set by the notes:** at 1:25 the height of a view is often set by its stacked leader notes, not by its
  geometry. Widening the note column is the cheapest fix; shorten lengths next; move notes or tables to a
  continuation sheet last.
- **Wipeouts do not plot** in AutoCAD's PDF of these sets (BANWA2): a mark over a member is cleared by cutting the
  member geometry round it, not by a wipeout. Slab tags are the exception the other way: they stay transparent and
  nothing under them is cut (FLOOR_PLAN FP10.3).
- **Dimension pens are fixed when the dimension is rendered**: `render()` writes the anonymous block with the style's
  colours at that moment; changing the DIMSTYLE colours later (at `finish()` or plot) leaves the cached lines on the
  old, heavier pen (BANWA2 SG02, 08/10/2026). Set the dimension colours before the first `dim()`, and check the stroke
  widths in the PDF, not only the style.
- **Full-size model space** (user instruction for BANWA2 CAD deliverables, 08/10/2026: "DWG model space is drawn at
  1:1"): one unit = one mm and every plan or detail inserted at scale 1, with paper-space layouts and locked viewports
  at the view scales. The engine's composed sheets do not do this (a 1:200 plan is a block inserted at SC / 200 in
  model space, section 2). **`drafter/fullsize.py` `convert()`** does it as a post-step on a built DXF, without
  changing the build (CHATAM, 16/10/2026: "make 1:1 scale on all cad file"): each `DET-*` view at insert scale 1 in
  its own place, a locked viewport per view at its scale where it was on the sheet, the paper-level items into the
  layout at 1:1, LTSCALE x ref_scale / SC with each view's entities at ltscale x S / ref_scale (PSLTSCALE 0), so the
  plot is unchanged. Check after converting: a known dimension in model space (CHATAM grid 1 - 5 = 29 650), no
  overlap (`fullsize.overlaps`), and the AutoCAD plot of the converted file against the issued PDF page by page
  (CHATAM: largest difference 3.8 % of the ink, from hatch phase and sub-pixel edges). Compare with a 1 px tolerance (ink of one plot with no ink of the other within 1 px at 100 dpi): on a page of dense thin lines the raw XOR reached 7.2 % with nothing changed (RPM 3102, 16/10/2026), 1.7 % with the tolerance, the rest grey 50 % lines rasterised either side of the threshold and identical at 300 dpi (RPM `04 Code\publish_issue.py`, limit 3 %). A report, the PDF set and the full-size CAD may go out in one issue folder with one transmittal (`REPORT\`, `PDF\`, `CAD\`) when the engineer asks for them together. Use in a CAD transmittal:
  CHATAM `04 Code\drawings\transmit_cad.py`. In a DXF that AutoCAD writes back, the viewports of layouts not opened
  in that session have id 0: count them per layout, not by `id > 1`.
- **Xrefs in a CAD transmittal travel as files**, re-pathed relative (`xref\<file>`) beside the drawings, as
  eTransmit does. Binding them with Core Console (`-XREF B`, either BINDTYPE) gave a DWG that Core Console could not
  reopen (ErrorStatus 53, CHATAM plans, 16/10/2026); a bound file is not sent unless it reopens.
- **`place_tag` samples 9 points of the tag box**: a thin member (a CHS web at 1:50) can cross the box between them.
  Where members are thin and dense, check the clearance on the exact geometry (BANWA2 `truss_details.best_spot`).
- **Text that is known only after the layout** (the sheet number of a detail drawn on a later sheet, inside a view
  captured earlier): write a placeholder (BANWA2 `S-2JJ`) and replace it in the blocks once the sheets are numbered;
  the text width must not change the layout.
- **A `level()` line on another layer** (grey grid linetype): draw the triangle and value and the line yourself
  (BANWA2 `truss_details.level_grey`); `level(ext=(0, 0))` would leave a zero-length line.
- **Reading back what is drawn** (to place a tag or symbol clear of it, BANWA2 `bw_plans._geoms`): in ezdxf 1.4
  `TEXT.get_placement()` returns three values (alignment, point, align point) and a `Vec3` cannot be sliced
  (`e.dxf.start[:2]` raises); use `get_placement()[:2]` and `.x` / `.y`. Dimensions and blocks are read through
  `virtual_entities()`, never by their extents (a grid dimension's extension lines span the whole plan). **Never
  swallow an exception there**: a skipped entity is a missed obstacle and a clash on the sheet - collect the failures
  and raise a `!!` warning (on BANWA2 every text was skipped silently until the warning was added).
- **MTEXT copied from a project title block** (BANWA2 `Head_satoA1`: project name and location, middle-centre MTEXT
  in a 125 mm box) plotted in AutoCAD left-aligned from the cell centre, running into the next cell, while the ezdxf
  preview showed it centred. Write such fields as single-line TEXT (or attributes) centred on the cell, from the
  project data, and check the title block in the **AutoCAD** PDF; centre every value in its cell (user, 2026-10-07:
  "adjust title block text alignment"; BANWA2 `bw_engine.define_title_block`).
- **A fine hatch drawn straight on the sheet plots solid grey in AutoCAD** (CHATAM legend, 2026-10-12): the sheets sit
  in model space far apart, and a pattern at a paper-size scale (AR-CONC 0.02, ANSI31 at 0.35 mm) is too dense for
  those extents, so AutoCAD drops the pattern and fills the boundary; the ezdxf preview shows it right. Draw a legend
  sample at the view scale inside a small block and insert it at 1 / scale, as the plans themselves are drawn
  (CHATAM `ch_sheets.hatch_sample`), and judge every hatch on the AutoCAD PDF.
- **AutoCAD refuses the DXF: "non-unique entity handle"** (CHATAM detail set, 2026-10-12): a dimension style whose
  arrow block (`_DOT`, `_ARCHTICK` ...) was never used by a dimension gets that block made by ezdxf while it writes
  the DIMSTYLE table, after `$HANDSEED` is written, so the new handles lie above the seed. Create the arrow blocks of
  every dimension style before the save (`ezdxf.render.arrows.ARROWS.create_block`; CHATAM `build.py`).
- **The AutoCAD Core Console does not plot raster images** (RPM Staircase, 14/10/2026): an IMAGE (a client logo in the
  title block) shows in the ezdxf preview but is missing from the AutoCAD PDF, with an absolute or a relative path
  and no message in the log. Draw a logo as vector: trace the bitmap's dark pixels into closed loops (matplotlib
  `contour` on the grey image) and fill them with one SOLID hatch in the title-block definition (RPM
  `rpm_engine.logo_loops`); it plots black with the monochrome CTB and needs no external file.
