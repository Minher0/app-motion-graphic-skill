# Fix playbook

How to turn each common finding into a fix, in the project's own stack. Code recipes live in
`../../app-motion-design/references/platform-*.md`; this file gives the decision rules and the
migration maps.

## Contents

1. Order of operations
2. Introduce a motion token module
3. Migration map: literal durations -> tokens
4. Finding -> fix table (motion)
5. Finding -> fix table (design & UX)
6. Migration maps: radii, type sizes, spacing
7. Guardrails for fix mode

---

## 1. Order of operations

1. **Foundations** (unblocks everything else): motion tokens, a single `motionEnabled`
   flag (reduced motion + duration scale), input guards for transitions, focus ring.
2. **Hero flows**: navigation transitions, the main sheet/player/editor surface, list -> detail,
   gestures on the main surface, content handoffs (no flashes).
3. **Polish**: press feedback, icon swaps, list item animations, skeletons, haptics, shape
   and radius consolidation, palette/contrast.

## 2. Introduce a motion token module

Create it next to the existing theme, named in the project's style:

| Stack | Where | Recipe |
|---|---|---|
| Compose | theme file | `MaterialExpressiveTheme(motionScheme = MotionScheme.expressive())` or an `object Motion` with `spring(...)` specs (`platform-compose.md` section 1) |
| Android Views | `res/values` + a Kotlin `Motion` object | `SpringForce` presets, `PathInterpolator` easings |
| SwiftUI | `Motion.swift` | `enum Motion` with `.spring(response:dampingFraction:)` values (`platform-swiftui.md` section 1) |
| Flutter | `motion.dart` | `Motion` class with `SpringDescription` + `SpringCurve` (`platform-flutter.md` section 1) |
| Web | `tokens.css` (+ TS export) | CSS custom properties with `linear()` springs (`platform-web.md` section 1) |
| React Native | `motion.ts` | Reanimated spring configs (`platform-react-native.md` section 1) |

Include: fast/default/slow x spatial/effects, `chrome`, plus named exceptions the app needs
(crossfade 500 ms linear, image fade 220 ms, marquee speed). Add the `motionEnabled` helper in
the same module.

## 3. Migration map: literal durations -> tokens

Decide by *what* animates, then by size:

| Existing literal | Animates position/size/scale/shape | Animates opacity/color |
|---|---|---|
| <= 150 ms | `fastSpatial` | `fastEffects` |
| 150-300 ms | `fastSpatial` (small element) / `defaultSpatial` (container) | `defaultEffects` |
| 300-500 ms | `defaultSpatial` | `slowEffects` |
| > 500 ms | `slowSpatial` (or keep as a named exception if it is ambient/timed) | named exception (crossfade, ambient) |

Keep as named exceptions (do not convert to springs): media-synced timing, linear image
crossfades, marquees, decorative loops, explicit choreography with delays.

## 4. Finding -> fix table (motion)

| Finding | Fix | Reference |
|---|---|---|
| Literal durations everywhere | token module + migration map above; convert hero flows first | `motion-tokens.md` |
| Bouncy opacity/color | switch to the effects token (zeta 1) | `motion-tokens.md` s.1 |
| Linear easing on movement | spatial spring; keep linear only for crossfades/loops/progress | `motion-tokens.md` s.6 |
| Animation restarts from 0 on retrigger | animate from current value (`Animatable.animateTo`, `withAnimation` on state, Motion `animate` from current) | `principles.md` s.3 |
| Async animations overwrite newer state | generation counter / cancel previous job; release guards in `finally` | `transitions.md` s.6 |
| Sheet/pager ignores release velocity | velocity tracker + spring with `initialVelocity` (clamped) | `gestures-physics.md` s.2-5 |
| Distance-only gesture thresholds | add fling threshold (sheet 250 px/s, pager 500 px/s) | `gestures-physics.md` |
| Drag animates while finger is down | write offset directly during drag; animate only on release | `gestures-physics.md` s.1 |
| Page transitions inconsistent / slides everywhere | central scale-fade 0.96 on fast specs; expressive 0.8 from origin for hero opens | `transitions.md` s.1-2 |
| Thumbnail -> detail without continuity | shared element with unique key, radius morph, in-flight clip | `transitions.md` s.3 |
| Back not previewable | predictive back / interactive pop with seekable transition | `transitions.md` s.4 |
| Double navigation on fast taps | input guard on entering/leaving content | `transitions.md` s.5 |
| Popups appear from nowhere / vanish instantly | scale 0.95 + fade from trigger anchor; keep mounted during exit | `transitions.md` s.6 |
| Content flashes (image/text) | keep previous until next ready; fade only network loads; crossfade metadata together | `media-ambient.md` s.1-2 |
| `transition: all` / layout-property animation | explicit transform/opacity properties with tokens; FLIP for layout changes | `performance.md` s.1-2 |
| Animated values read in composition/build | read in draw/layer scope (`graphicsLayer`, `Transform`, `useAnimatedStyle`) | `performance.md` s.1 |
| Loops running while hidden | gate on lifecycle + visibility + overlays; resume in phase | `performance.md` s.6-7 |
| Display-rate decorative loops over heavy content | quantize to 50 ms on a shared clock | `performance.md` s.6 |
| JS-thread animations (RN) | native driver / Reanimated worklets | `platform-react-native.md` |
| No reduced-motion handling | central flag; snap transitions; stop loops; keep feedback | `accessibility.md` s.2-3 |
| Focus outline removed | dual-stroke ring inside bounds, keyboard mode only | `accessibility.md` s.5 |
| No press feedback | shape morph or 0.98 scale + 8 % state layer | `components-motion.md` s.1 |
| Toggles/icons snap | keyed icon swap (in 180 ms + pop, out 120 ms) | `components-motion.md` s.3 |
| Lists jump on insert/remove | item placement animations (removals faster) | `components-motion.md` s.6 |
| Spinner over known layout | layout-faithful skeleton + gated shimmer | `components-motion.md` s.9 |
| No haptics / ad-hoc haptics | semantic haptic layer with a user switch | `gestures-physics.md` s.11 |
| Theme switch flashes | interpolate the scheme with `defaultEffects` | `transitions.md` s.11 |

## 5. Finding -> fix table (design & UX)

| Finding | Fix | Reference |
|---|---|---|
| Hard-coded colors | map to roles (surface/container/onX); move brand colors into the seed | `design-system.md` s.2-4 |
| No dark mode / contrast failures | generate schemes from a seed, validate pairs, fall back if illegible | `design-system.md` s.5-6 |
| Text unreadable over images | scrim or sampled foreground; shadows for boxless text | `media-ambient.md` s.8 |
| Radius sprawl | map to the 5-step shape scale (section 6); pills for current/selected | `design-system.md` s.8 |
| Font-size sprawl | map to the type scale (section 6) | `design-system.md` s.7 |
| Inconsistent spacing | 4/8 grid: 4, 8, 16, 24, 32, 48 | `design-system.md` s.9 |
| Settings/menus as flat lists | segmented groups (outer 20, inner 5, 2-4 dp gaps, press morph) | `components-motion.md` s.8 |
| Layout chosen by orientation/device | window size classes on the container; panes from expanded | `components-layout.md` s.1-3 |
| Phone layout stretched on tablets/desktop | content max width 1400 dp; rail instead of bottom bar | `components-layout.md` |
| Same menu UI for touch and mouse | sheet for touch, cursor menu for pointer, same model | `ux-patterns.md` s.1-2 |
| Disabled-action clutter | hide capabilities the context cannot perform | `ux-patterns.md` s.2 |
| Duplicate primary actions (FAB + header) | keep header button group; FAB only for creation without a slot | `ux-patterns.md` s.4 |
| Success shown before completion | confirm after the operation resolves | `ux-patterns.md` s.5 |
| Blank screen while loading / shifting refresh | skeleton; top-centered non-shifting refresh indicator | `ux-patterns.md` s.6 |
| Hard-coded UI strings | resource catalogs, locale from settings/system | `ux-patterns.md` s.10 |

## 6. Migration maps

**Corner radii -> shape scale** (keep the brand's ratios if it has a scale already):

| Existing | Use |
|---|---|
| 1-5 | 4 (only for tiny marks) or 8 for thumbnails |
| 6-10 | 8 (small thumbnail) |
| 11-14 | 12 (thumbnails, grid cells, list rows) |
| 15-18 | 16 (extraSmall) |
| 19-22 | 20 (small, cards, menu groups) |
| 23-26 | 24 (medium) |
| 27-30 | 28 (large, menus, covers) |
| >= 31 | 32 (extraLarge, sheets) or pill if it equals half the height |

**Font sizes -> type scale**: 57 displayLarge, 45 displayMedium, 36 displaySmall,
32 headlineLarge, 28 headlineMedium, 24 headlineSmall, 22 titleLarge, 16 titleMedium /
bodyLarge, 14 titleSmall / bodyMedium / labelLarge, 12 bodySmall / labelMedium, 11 labelSmall.
Choose the role by function (title vs body vs label), not only by size.

**Spacing**: round to the nearest of 4, 8, 16, 24, 32, 48 (12 is acceptable for intra-row
gaps when the grid needs it).

## 7. Guardrails for fix mode

- Keep behavior identical except for motion/visual changes; do not alter data flow.
- Follow the project's conventions (naming, file layout, lint rules); format changed files
  only.
- Ask before adding dependencies, changing brand identity, navigation architecture, or more
  than ~20 files per batch.
- After each batch: build, lint, tests; re-run the scanner; note what still needs a device.
- Never claim visual or haptic verification you did not perform.
