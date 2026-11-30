---
name: concrete-detailing
description: Draw reinforced concrete (typical details, member details, slabs, stairs, retaining walls, foundations, general notes) as script-built EIT drawing sets in this repo. Use for any new RC job or change to jobs/standard_set_R2, jobs/nooker_rw, jobs/stair_demo or the general notes - bars, ties, laps, bar marks, tables, N.T.S. typical details, focus rule.
---

# Concrete detailing (structural-drafter repo)

RC sets follow the pipeline in `docs/general/DRAWING_PRODUCTION.md`:

1. data (design calc or the member catalogue `members.py`);
2. engine (`drafter/td_engine.py`);
3. views and sheets (`td_<member>.py`);
4. `build.py`, which exits 1 on any `!!`;
5. `plot.py`.

Reference jobs:
- `jobs/standard_set_R2`: typical details, **issued** F-A (with the general notes in `jobs/standard_set`). A change is a
  new revision: set it in `issue.py` / `gn_notes.py` and issue through `standard_drawings/publish.py --issue`;
- `jobs/nooker_rw`: a complete project set with its calc. It is **issued**, so change it only by a revision;
- `jobs/stair_demo`: a stair.

## Before you start

- **A real project** has its folder from the office template (`project_template\new_project.py`,
  `docs/general/PROJECT_WORKFLOW.md`): read its `STATUS.md` and `PROJECT.md` first. The drawing job goes in
  `04 Code\drawings`, the project data in `04 Code\project.py`, review prints in `07 Review`.

1. Read `AGENTS.md`, then `docs/general/` (drawing standard, annotation guide, symbols, production).
2. Read `docs/concrete/README.md`, which describes the RC presentation approach, then
   `docs/concrete/RC_DRAWING_RULES_EIT-011006-19.md` (bar graphics and notation §12, required content §14 – §15,
   office bar rules §19.4 / §19.7).
3. Read the instruction for the sheet type:
   - `TYPICAL_DETAILS_INSTRUCTION.md`;
   - `STAIRCASE_DRAWING_INSTRUCTION.md`;
   - floor, foundation and roof plans: `docs/general/FLOOR_PLAN_DRAWING_INSTRUCTION.md` (FP0 project settings first);
   - `GENERAL_NOTES_STRUCTURAL_CONCRETE.md` with `docs/general/GENERAL_NOTES_DRAWING_INSTRUCTION.md`.
4. Check a value in `docs/concrete/reference/` (EIT 011008 / 011014 digests, DPT / TATA / ACI extracts), and in the
   code itself when the value matters.

## Workflow

1. **Members and values from one source.** Typical details take sizes from `members.py`. Laps, cover and tie spacing
   come from the general-notes tables, cited as "TABLE n".
2. **Bars with the helpers** (`bar`, `strip`, `dot` / `rdot`, `stirrup`, `crosstie`, `lap_crank`, `dist_line`,
   `dowel_end`):
   - new and project sets call `td_engine.drawn_conventions()` (RC §19.4.1, EIT §19.2.1, user rule 2026-11-28):
     bar lines 35 mm from the face they run along (`bar_line`), bends and hooks R 20 mm (`bend_r`), one 1.1 mm dot,
     hatches grey with a grey boundary; the issued standard sets keep R = 3.5 db and true-size dots until revised;
   - stirrups wrapping their corner bars;
   - plain bar ends and cranked laps.
3. **Focus rule.** Only the subject of a detail is at full weight. Other elements go through `nf_hatch` with grey
   bars. The RC section of the subject is not hatched.
4. **Annotation.**
   - Standard-angle leaders.
   - Rings 2 × dot on cut bars, bar marks in Ø4 bubbles, numbered callouts on dense details.
   - Units on every measured value in notes.
   - Dimensions in tiers, with nothing through their text.
5. **Build, look, plot, test.** Run `python build.py <set>` with no `!!`, then `python plot.py <set> --ezdxf`. Render
   and **look at every sheet**, then plot with AutoCAD and run `pytest -q`.
6. **Record rules.** A user correction is fixed in the job and written into `docs/`, in material-neutral words where it
   is about presentation (`AGENTS.md` §3).

## Office rules to keep (ask before changing)

- A3 originals; Arial Narrow 2.0 / 2.8; EIT pens unreduced; cut concrete 0.35, seen 0.25; greys screened.
- Hidden 3.0 / 1.5 and fine hidden 1.5 / 0.75 (the office values).
- Filled 2 mm arrows on dimensions; grey extension lines.
- Tables numbered "TABLE n - NAME" in one sequence; notes cite the number only.
- Every typical detail N.T.S. at a dummy 1:25; lengths shortened with breaks.
- Bar ends plain, laps cranked, bar-end key on sheets with elevations.

## Environment pitfalls

- Python run from the Bash tool loses backslashes even in a quoted heredoc (`\\2026` became `\x82`): write the
  patch script to a file and run it, or use `chr(92)`; scan edited files for control characters.
- A project drawn by several sessions: rebuild every set before a merged print, the drawing list S0-01 last (read
  from the title blocks); issue step by step (`docs/general/PROJECT_WORKFLOW.md` W4.1).
- Never edit source files with PowerShell `Get-Content` / `Set-Content` (cp874). Use the Edit tool or Python with
  `encoding="utf-8", newline="\n"`.
- Use a Python with `ezdxf` (a venv from `requirements.txt`).
- Plot from PowerShell, not Git Bash. Set `PYTHONIOENCODING=utf-8`.
- PSLTSCALE is per layout, and the CTB lineweights must be standard entries (`docs/general/DRAWING_ENGINE.md` §9).
