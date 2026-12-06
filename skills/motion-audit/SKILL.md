---
name: motion-audit
description: Command-mode audit of an existing app's motion graphics and UI/UX design against the Metrolist-grade standard of the app-motion-design skill. Use when the user runs /motion-audit or asks to audit, review, grade, score or benchmark the animations, transitions, gestures, micro-interactions, motion performance, reduced-motion support, design system (color, type, shape, spacing), components, layout or UX polish of an app or codebase (Compose/Android, SwiftUI/UIKit, Flutter, React/Vue/Svelte/CSS, React Native), or asks why an app feels janky or cheap and how to fix it. Produces a scored report with file:line evidence and a prioritized fix plan; with --fix it then applies the fixes.
---

# /motion-audit - Metrolist-grade motion & UI/UX audit

Audit an existing application and tell its owners, with evidence, how far its motion and
interface are from the quality bar defined by the `app-motion-design` skill (distilled from
the Metrolist app), what to fix first, and how. Optionally apply the fixes.

## Usage

```
/motion-audit                                   full audit of the current project
/motion-audit apps/mobile --scope motion        only motion categories (M1-M7) for a sub-folder
/motion-audit --quick                           fast triage: scanner + key flows, one-page report
/motion-audit --scope design --out docs/ui-audit.md
/motion-audit --fix                             audit, then fix P0/P1 issues (asks before broad changes)
```

Arguments for this run: `$ARGUMENTS`

If that line is empty or shows a literal placeholder, use the defaults: path = project root,
scope = all, full mode, no fixes, report written to `motion-audit-report.md` at the project
root (or the `--out` path).

Scopes: `motion` = M1-M7, `design` = D1-D2 (+ visual parts of D3), `ux` = D3-D5,
`a11y` = M7 + D4 + contrast (D1) + semantics (D5), `perf` = M6 (+ media loading in M2),
`all` = every category.

## Workflow

### 1. Prepare
- Parse the arguments. Write the report in the language the user writes in.
- Read the doctrine: `../app-motion-design/SKILL.md` (relative to this skill's directory;
  if the skills were installed separately, find `app-motion-design/SKILL.md` among the
  installed skills). Then read `references/rubric.md`. Open other `app-motion-design`
  references only when a category needs them (e.g. `gestures-physics.md` for M3).

### 2. Triage with the scanner
Run the scanner on the target path (use this skill's absolute directory):

```
python3 <this-skill-dir>/scripts/motion_scan.py <path> --format md
```

It reports stacks, motion token files, metrics (spring ratio, distinct durations, corner
radii, reduced-motion signals), project-level flags, and smells with `file:line` examples.
It is a heuristic: nothing goes into the report until you have read the code and confirmed
it. If Python is unavailable, use the grep recipes in `references/detection-patterns.md`.

### 3. Map the UI and pick the hero flows
Find the theme (colors, typography, shapes), motion definitions, navigation host, root
scaffold, and the 3-6 journeys that define how the app feels - typically: list -> detail,
the main media/editor surface, search, a sheet or dialog, settings, and any gesture surface.
Read those flows end to end. Most of the audit's value comes from them, so spend your effort
there rather than enumerating every file.

### 4. Evaluate each category in scope
For each rubric criterion, collect evidence (`path:line`, what happens, how often) and compare
it with the reference behavior and token from `app-motion-design`. Discard scanner false
positives and keep a count of them for the appendix. Group repeated issues into one finding
with an occurrence count and representative locations.

Judge quality, not resemblance: a different brand style is fine when it is consistent,
physical, interruptible, accessible and fast. Penalize the absence of those properties, not
the absence of Metrolist's look.

Optional dynamic checks (only if you can actually run the app; never claim checks you did not
perform): reduced motion on, animation scale 0 and 10x, CPU throttling and a performance
trace, keyboard-only navigation, 200 % font, RTL. Commands are in
`references/detection-patterns.md` section "Dynamic checks".

### 5. Score
Score each category 0-4 with the anchors in `references/rubric.md`, compute the weighted
score /100 (renormalize over the categories in scope) and the grade. Give a one-line
justification per category. Mark categories without enough evidence as "not assessed"
instead of guessing.

### 6. Report
Write the report with `references/report-template.md` (keep its section order). Every finding
needs: severity (P0/P1/P2), effort (S/M/L), evidence, impact, the Metrolist reference
behavior/token, and a concrete fix in the project's own stack and conventions (use
`references/fix-playbook.md` and the platform files of `app-motion-design`). List strengths
too - they tell the team what to preserve.

### 7. Reply in chat
Give the score and grade, the top 5 issues (severity + one line each), 3 quick wins, and the
report path. Offer `--fix` if it was not requested.

### 8. Fix mode (`--fix`)
1. Turn the report's P0 and P1 findings (and cheap P2s) into an ordered plan:
   foundations first (motion tokens + reduced-motion flag + input guards), then hero flows,
   then polish.
2. Apply changes in the project's idiom: reuse its theme files, naming, architecture and
   libraries. Prefer small, reviewable batches; do not reformat unrelated code.
3. Ask before: adding dependencies, changing navigation architecture, changing brand colors
   or fonts, deleting features, or touching more than ~20 files in one batch.
4. Build, lint and run existing tests after each batch; fix what you broke.
5. Re-run the scanner and append a before/after table (metrics and remaining findings) to the
   report. State clearly what was verified (build/tests/scanner) and what still needs a human
   check on a device (feel, timing, haptics).
6. Do not commit or push unless the user asks.

## Quick mode (`--quick`)

Steps 1-2, then read the theme and two hero flows, score only the categories with evidence,
and write a one-page report: verdict, scorecard, top 10 findings, quick wins.

## Severity and effort (summary)

- **P0** broken or harmful: stuck or double navigation, flashes/flicker in hero flows, jank in
  core interactions, focus indicators removed, no way to reduce vestibular-triggering motion.
- **P1** noticeable quality gap: non-interruptible core motion, gestures without velocity,
  inconsistent transitions, layout-property animation, loops running while hidden, contrast
  failures, missing reduced-motion support.
- **P2** polish and consistency: token drift, magic numbers, amplitude/timing mismatches,
  missing haptics, small anatomy inconsistencies.
- Effort: **S** < 1 h and local, **M** up to half a day across a few files, **L** multi-day or
  architectural.

## Files

| File | Purpose |
|---|---|
| `scripts/motion_scan.py` | multi-stack static triage (stdlib Python) |
| `references/rubric.md` | categories, weights, 0-4 anchors, grade bands |
| `references/detection-patterns.md` | grep recipes per stack and dynamic checks |
| `references/report-template.md` | mandatory report structure |
| `references/fix-playbook.md` | finding -> fix recipes per stack, token migration maps |
| `../app-motion-design/` | the reference doctrine, tokens and platform recipes |
