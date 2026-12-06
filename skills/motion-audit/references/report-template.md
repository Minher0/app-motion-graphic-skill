# Report template

Use this structure for every report (full mode). Quick mode keeps sections 1, 2, 3 and 5.
Write in the user's language; keep code, tokens and file paths as they are.

```markdown
# Motion & UI/UX audit - <App name>

> Date: <YYYY-MM-DD> - Scope: <all | motion | design | ux | a11y | perf> - Mode: <full | quick>
> Stacks: <detected stacks> - Reference: Metrolist-grade (`app-motion-design`)
> Verified: <static analysis | build | tests | dynamic checks performed> - Not verified: <...>

## 1. Verdict

**Score: NN/100 - Grade X** (<one-line label from the rubric>)

<3-5 sentences: what already feels good, what breaks the feel, the single most valuable
change.>

## 2. Scorecard

| Cat. | Category | Weight | Score 0-4 | Points | Justification |
|---|---|---:|---:|---:|---|
| M1 | Motion system & tokens | 10 | 2 | 5.0 | <one line> |
| M2 | Physics, interruptibility & continuity | 10 | | | |
| M3 | Gestures & direct manipulation | 8 | | | |
| M4 | Navigation & spatial transitions | 8 | | | |
| M5 | Micro-interactions & feedback | 7 | | | |
| M6 | Performance & frame discipline | 10 | | | |
| M7 | Motion accessibility | 7 | | | |
| D1 | Color system & contrast | 8 | | | |
| D2 | Typography, shape, spacing tokens | 8 | | | |
| D3 | Components & interaction patterns | 8 | | | |
| D4 | Adaptive layout, input & focus | 8 | | | |
| D5 | Content states, copy & semantics | 8 | | | |
| | **Total** | **100** | | **NN** | |

## 3. Top priorities

1. **[P0] <title>** - impact: <...> - effort: S/M/L - `<path:line>` - fix: <one line>
2. ...
(5-10 items, ordered by impact / effort)

## 4. Findings by category

### M1 - Motion system & tokens - 2/4

**Strengths:** <what to keep>

#### [P1] <finding title> - effort M - N occurrences
- **Evidence:** `<path:line>`, `<path:line>` (+ N more)
- **What happens:** <user-visible effect and technical cause>
- **Reference:** <Metrolist behavior / token, e.g. "sheets settle with defaultSpatial
  spring(0.8, 380) and inherit release velocity">
- **Fix:** <steps in the project's stack>

```<lang>
<minimal patch or snippet using the project's conventions>
```

(repeat per finding; group duplicates)

### M2 - ...

## 5. Quick wins (< 1 h each)

- [ ] <change> - `<path>` - <expected effect>

## 6. Roadmap

| Phase | Goal | Items |
|---|---|---|
| 1. Foundations | one motion system | tokens, motionEnabled flag, input guards, focus ring |
| 2. Hero flows | the flows users feel most | <items> |
| 3. Polish | consistency and delight | <items> |

## 7. Verification plan

- [ ] Interrupt and reverse every hero transition (tap twice, reverse drags)
- [ ] Reduced motion / animation scale 0 and 10x
- [ ] Performance trace of <hero flows> on a low-end device or CPU-throttled browser
- [ ] Keyboard only, screen reader, 200 % font, RTL, light/dark

## Appendix A - Scanner summary

<metrics table and project-level flags from motion_scan.py>

## Appendix B - Discarded scanner hits

<count per rule + one-line reason (e.g. "LinearEasing used for crossfades: correct")>

## Appendix C - Not assessed / limits

<categories or flows not assessed and why>
```

Fix mode appends:

```markdown
## 8. Changes applied

| Batch | Files | Findings fixed | Verification |
|---|---|---|---|

### Before / after (scanner)

| Metric | Before | After |
|---|---:|---:|
| Distinct duration literals | | |
| Spring ratio | | |
| Reduced-motion signals | | |
| P0 / P1 / P2 smells | | |

Remaining human checks: <device feel, haptics, timing>
```
