# Audit rubric

Twelve categories: seven for motion (60 points) and five for design/UX (40 points). Score each
0-4 using the anchors, multiply by weight / 4, and sum. For a scoped audit, renormalize:
`score = 100 x sum(weighted) / sum(weights in scope)`.

| Grade | Score | Meaning |
|---|---|---|
| S | >= 90 | Metrolist-grade: physical, continuous, interruptible, accessible, fast |
| A | 80-89 | Excellent, a few rough edges |
| B | 65-79 | Solid foundation, inconsistent in places |
| C | 50-64 | Functional motion, noticeable jank or inconsistency |
| D | 35-49 | Motion feels bolted on; several user-visible problems |
| E | < 35 | No motion system; harmful or broken motion |

Anchor scale: **0** absent or harmful, **1** ad hoc, **2** basic and partly consistent,
**3** good and systematic, **4** reference quality (matches the app-motion-design doctrine).

---

## M1 - Motion system & tokens (weight 10)

Check: theme/motion files, scanner metrics (distinct durations, spring ratio, token files),
how call sites reference timing.

| Score | Anchor |
|---|---|
| 0 | Literal durations/curves everywhere; the same kind of motion is timed differently across screens. |
| 1 | A constants file exists but most call sites use literals; > 15 distinct durations. |
| 2 | Tokens used for main transitions; many literals remain; no spatial vs effects distinction. |
| 3 | Central scheme with spatial/effects families and speed tiers used by most call sites; literals only for justified choreography. |
| 4 | Theme-level motion scheme (fast/default/slow x spatial/effects springs) referenced everywhere, named exceptions for media-synced/crossfade/loops, one `motionEnabled` flag computed centrally. |

## M2 - Physics, interruptibility & continuity (weight 10)

Check: retargeting behavior (tap twice, reverse quickly), springs vs tweens, exit lifetimes,
async guards, content handoffs (image/text/palette changes).

| Score | Anchor |
|---|---|
| 0 | Animations restart from the beginning, flicker when retriggered, are sequenced with timers. |
| 1 | Some springs; retargeting jumps; content flashes empty between states. |
| 2 | Springs on main motion; simple retargeting works; gestures settle without velocity; occasional flashes. |
| 3 | Springs + velocity hand-off; exits complete; previous content kept until next is ready; generation guards in async animations. |
| 4 | Everything reversible mid-flight; progress-driven morphs; seekable transitions; holds with timeouts; no stale state can overwrite newer state. |

## M3 - Gestures & direct manipulation (weight 8)

Check: sheets, pagers, swipe actions, reorder, pull-to-refresh, custom drags.

| Score | Anchor |
|---|---|
| 0 | No direct manipulation where expected, or gestures fire only on release. |
| 1 | Tracking with lag (animations during drag); distance-only thresholds. |
| 2 | 1:1 tracking, distance + velocity commit, but no velocity hand-off or direction lock; conflicts with scrolling. |
| 3 | Direction lock, fling thresholds, velocity hand-off, cancel handling, nested-scroll integration. |
| 4 | Plus clamped velocities, RTL mirroring, system-gesture edge exclusion, semantic haptics at thresholds, non-gesture alternatives, swipe disabled under screen readers. |

## M4 - Navigation & spatial transitions (weight 8)

Check: page transitions, back behavior, dialogs/menus/sheets, shared elements, input during
transitions.

| Score | Anchor |
|---|---|
| 0 | Instant swaps or mixed platform defaults; double navigation possible. |
| 1 | One generic transition everywhere; popups appear from nowhere; wrong directions. |
| 2 | Consistent page transitions and animated dialogs; no origin awareness; back not previewable. |
| 3 | Consistent scheme, shared element in hero flows, interactive/predictive back, input guards. |
| 4 | Origin-aware opens, shared elements with radius morph and in-flight clipping, seekable back for pages and sheets, popups scale from their trigger and stay mounted for exit, reduced-motion path. |

## M5 - Micro-interactions & feedback (weight 7)

Check: buttons, toggles, list items, loaders, haptics, small state changes.

| Score | Anchor |
|---|---|
| 0 | No press states; toggles snap; no loading feedback. |
| 1 | Default ripple only; spinners everywhere; inconsistent toggles. |
| 2 | Consistent press states and icon swaps; basic haptics. |
| 3 | Shape/scale press feedback, semantic haptics, animated toggles, list item animations, skeletons. |
| 4 | Expressive details tokenized and gated: connected-control squish, current-item morph, keyed content swaps, marquee rules, rare light celebrations. |

## M6 - Performance & frame discipline (weight 10)

Check: what properties animate, where animated values are read, loops and their gating,
heavy effects (blur/shaders), traces if available.

| Score | Anchor |
|---|---|
| 0 | Layout-property animation, `transition: all`, JS-thread animation, visible jank, hidden loops. |
| 1 | Several of those in hero flows. |
| 2 | Mostly transform/opacity; some per-frame layout/recomposition; loops not gated. |
| 3 | Draw-phase reads, gated loops, cached heavy work, smooth traces. |
| 4 | Plus quantized decorative loops on a shared clock, conditional offscreen layers, path/outline caching, downsampled blur caches, visibility-aware media. |

## M7 - Motion accessibility (weight 7)

Check: reduced-motion handling, duration scale, focus, input guards, live regions.

| Score | Anchor |
|---|---|
| 0 | Reduced motion ignored; focus outlines removed; motion blocks interaction. |
| 1 | Reduced motion handled in a few places. |
| 2 | Most transitions respect reduced motion; focus visible; loops or guards missing. |
| 3 | Central flag; loops stop; input guards; focus restored after transitions; live regions for transient feedback. |
| 4 | Plus media-synced motion handled separately, dual-stroke focus rings inside bounds, gesture alternatives, tested matrix (scale 0/10x, screen reader, keyboard). |

## D1 - Color system & contrast (weight 8)

| Score | Anchor |
|---|---|
| 0 | Hard-coded colors; no dark mode; contrast failures. |
| 1 | Palette exists but many literals; partial dark mode. |
| 2 | Role-based theme; few literals; contrast fine on solid backgrounds. |
| 3 | Full role usage (containers, surface levels), dark/light, contrast validated including over images. |
| 4 | Seeded dynamic color with legibility validation and fallback, animated scheme transitions, foreground sampled over imagery, optional pure black. |

## D2 - Typography, shape, spacing tokens (weight 8)

| Score | Anchor |
|---|---|
| 0 | Arbitrary sizes, radii and spacing. |
| 1 | Some scales defined; > 10 distinct radii or > 12 font sizes in use. |
| 2 | Type scale and spacing grid mostly used; shapes inconsistent. |
| 3 | Consistent type/shape/spacing scales; clear hierarchy; density handled. |
| 4 | Plus a shape language that communicates state (pill/cookie for current, segmented groups, press morphs), locale-aware typography, density scaling that preserves font scale. |

## D3 - Components & interaction patterns (weight 8)

| Score | Anchor |
|---|---|
| 0 | Ad-hoc components; inconsistent controls. |
| 1 | Library components configured inconsistently. |
| 2 | Consistent components with anatomy issues (targets < 48 dp, uneven paddings). |
| 3 | Well-specified lists, cards, menus, sheets, navigation with consistent anatomy and states. |
| 4 | Plus input-aware presentation (sheet vs cursor menu), selection mode replacing the top bar, header action groups instead of duplicate FABs, hidden unavailable actions. |

## D4 - Adaptive layout, input & focus (weight 8)

| Score | Anchor |
|---|---|
| 0 | Phone layout stretched everywhere; no keyboard support. |
| 1 | Breakpoints by orientation/device type; partial. |
| 2 | Window-size based layouts; content max width; keyboard works. |
| 3 | Navigation suite by size class, panes, insets, focus order, pointer affordances. |
| 4 | Plus container-relative breakpoints, posture/hinge awareness, TV/D-pad support, cursor menus, desktop scroll affordances. |

## D5 - Content states, copy & semantics (weight 8)

| Score | Anchor |
|---|---|
| 0 | Blank screens while loading; silent errors; hard-coded strings. |
| 1 | Spinners; generic errors. |
| 2 | Placeholders on main screens; localized strings; basic semantics. |
| 3 | Layout-faithful skeletons, non-shifting refresh, delayed indicators, empty states with actions, semantics and live regions. |
| 4 | Plus honest confirmations (after completion), preserved UI state, offline degradation, consistent copy. |

---

## Severity

| Level | Definition | Examples |
|---|---|---|
| P0 | Broken or harmful | double navigation, stuck UI after interrupted animation, flashes in hero flows, focus removed, vestibular-triggering motion that cannot be reduced, dropped frames in core flows |
| P1 | Noticeable quality gap | non-interruptible core motion, gestures without velocity, inconsistent page transitions, layout animations in lists, hidden loops, no reduced motion, contrast failures |
| P2 | Polish | token drift, magic numbers, mismatched amplitudes, missing haptics, small anatomy inconsistencies |

## Effort

S: under an hour, local change. M: up to half a day, several files. L: multi-day or
architectural (navigation rewrite, theme system introduction across the app).

## Worked example (scoring a category)

M2, evidence: sheet settles with a spring but ignores release velocity
(`PlayerSheet.kt:212`), title and cover update at different times on track change
(`NowPlaying.kt:88`, flash of placeholder), tapping "like" twice quickly restarts the heart
animation from 0 (`LikeButton.kt:40`). Exits complete correctly. -> score **2** ("springs on
main motion, but no velocity hand-off and visible content flashes"), findings: P1 velocity
hand-off (S), P1 metadata/cover desync (M), P2 like animation retarget (S).
