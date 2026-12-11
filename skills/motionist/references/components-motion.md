# Component motion

Specs for the motion of everyday components: buttons, connected button groups, toggles,
navigation bar/rail, FAB, lists and the "current item", loaders and skeletons, text
(marquee, collapsing header), sliders and progress, status indicators and celebrations.
Dimensions and anatomy are in `components-layout.md`.

## Contents

1. Buttons and press feedback
2. Connected transport controls (play / previous / next)
3. Toggle buttons and icon state swaps
4. Navigation bar, floating bar, rail
5. Extended FAB that reacts to scroll
6. Lists: insertion, removal, placement, entrance
7. The "current item" treatment
8. Segmented groups (settings, menus)
9. Loading: indicators, skeletons, shimmer, pull to refresh
10. Text: marquee, collapsing header, expandable text
11. Sliders and progress
12. Status indicators: now-playing bars, live badges, overlays
13. Celebrations and playful moments
14. Charts
15. Checklist

---

## 1. Buttons and press feedback

- **Shape morph on press** for every Material button and icon button: Metrolist passes
  `shapes = ButtonDefaults.shapes()` (725 call sites) or `IconButtonDefaults.shapes()` (249)
  everywhere. The M3 Expressive button becomes squarer while pressed and springs back
  (`fastSpatial`), which is the primary press feedback - more legible than a ripple on
  colored containers.
- **Custom shapes keep the morph**: `ButtonDefaults.shapes(shape = custom, pressedShape =
  customPressed)`.
- **Static shapes** when the button sits on artwork with a special blend mode or inside a
  connected group whose shapes must not jump (`asStaticShape()` wrappers).
- **Button groups widen the pressed member**: `Modifier.animateWidth(interactionSource,
  12.dp)` inside `ButtonGroup` grows the pressed button by 12 dp and compresses neighbours.
- **Cards and big tappables**: scale to 0.98 on press with `defaultSpatial`, no ripple
  (`indication = null`) when the scale is the feedback; otherwise an 8 % state layer of the
  content color composited over the container for hover and press.
- **Haptic PRESS** on primary actions (transport, menu rows, settings rows), TOGGLE_ON/OFF on
  toggles. Not on every tap in a list.
- Keyboard/D-pad: a focus ring (see `accessibility.md`) is drawn in addition; TV may scale the
  focused item (1.08 for round buttons) and bring it into view.

## 2. Connected transport controls

Three buttons in a row - previous (pill), play/pause (large), next (pill) - whose *weights*
react to presses with `spring(dampingRatio = 0.6, stiffness = 500)`:

| State | previous | play/pause | next |
|---|---:|---:|---:|
| idle | 0.6 | 1.9 | 0.6 |
| pressing play | 0.4 | 2.2 | 0.4 |
| pressing previous | 0.9 | 1.3 | 0.5 |
| pressing next | 0.5 | 1.3 | 0.9 |

(Multiply play weights by 0.55 for compact rows < 48 dp high.)

- Play/pause **shape communicates state**: playing = rounded square (20 dp corners;
  14 dp compact), paused = pill (48 dp; 28 dp compact), optional fixed 16 dp "rounded rect"
  style. The shape change runs through the button's shape animation.
- Height 96 dp by default; minimum play width 160 dp (100 dp compact, 80 dp < 48 dp high,
  44 dp < 40 dp high); side buttons are pills (`height / 2` radius).
- Colors: side buttons `primaryContainer`/`onPrimaryContainer`, center
  `primary`/`onPrimary`.
- Label (Play/Pause) swaps with `fadeIn/Out(fastEffects)` and
  `SizeTransform { fastSpatial }`; a `LoadingIndicator` replaces the icon while buffering.

## 3. Toggle buttons and icon state swaps

- Like / favorite: TOGGLE haptic; swap outlined <-> filled icon.
- **Icon swap** (`AnimatedContent(selected)`):
  - Bottom navigation: `(fadeIn() + scaleIn(0.8)) togetherWith (fadeOut() + scaleOut(0.8))`
    with default springs.
  - Rail (more expressive): in `fadeIn(tween(180)) + scaleIn(0.8, spring(0.5, 400))`; out
    `fadeOut(tween(120)) + scaleOut(0.85, tween(120))`. Key the content by the boolean so
    only real changes animate.
- Lyrics-expand toggle in a connected group: static shapes + `animateWidth(12.dp)`.

## 4. Navigation bar, floating bar, rail

- **Show/hide** the bar with a progress on `spring(0.9, 700)` (chrome). For the floating bar:
  `expandVertically(from = Bottom)` / `shrinkVertically(towards = Bottom)` with the same
  spring, and report its measured height so content padding follows.
- **Floating bar** (pill, 64 dp, 6 dp shadow, `surfaceContainer`): items are 48 dp pills; the
  selected item gets a `secondaryContainer` indicator (color animated with the default spring,
  from transparent) and its icon *expands in* to the left of the label:
  `fadeIn() + expandHorizontally(spring(0.9, 700))` / `fadeOut() + shrinkHorizontally(...)`.
  Labels stay visible (labelLarge, Medium). Search is a separate 64 dp circle 12 dp apart
  whose container animates to `secondaryContainer` when selected.
- **Wide rail** width 96 <-> 220 dp with `spring(0.82, 380)`; item spacing 4 dp collapsed.
- **Slim bottom navigation**: hides labels (all of them, including the selected one) and
  uses a 56 dp content height; screen readers keep the names and selected state.

## 5. Extended FAB that reacts to scroll

- State machine: Expanded / Collapsed / Hidden.
  - Accumulate scroll distance in the current direction; reset when the direction flips.
  - >= 48 dp downward -> Collapsed; >= 48 dp upward -> Expanded; at the very top -> Expanded.
  - Near the end of the list while scrolling down and collapsed -> Hidden (it would cover the
    last item).
- Motion: FAB `fadeIn(fastEffects) + slideInVertically(fastSpatial) { it / 2 }` (and the
  reverse); label `expandHorizontally(fastSpatial, expandFrom = Start) + fadeIn(fastEffects)`.
- When collapsed, move the label into the icon's content description.
- Never show playback FABs where a header already has Play/Shuffle buttons.

## 6. Lists: insertion, removal, placement, entrance

- Lazy list item changes: `animateItem(fadeInSpec = defaultEffects, placementSpec =
  defaultSpatial, fadeOutSpec = fastEffects)` - removals fade faster than insertions.
- **Entrance** of a freshly loaded block (`expressiveEntrance(index)`): alpha 0 -> 1,
  translationY 24 dp -> 0, scale 0.96 -> 1 on `slowSpatial`, delayed `index * 70 ms`.
  Use it for the first appearance of a screen's sections, not for every scroll.
- Keep item keys stable (ids, not indexes) so placement animations are meaningful.
- Keep the viewport anchored when items above the viewport change.

## 7. The "current item" treatment

The row representing what is playing (queue, lists, grouped lists):

- **Colors** lerp toward `primaryContainer` / `onPrimaryContainer` with one progress on
  `fastEffects` (container, title, subtitle and links share the progress so they never
  desync).
- **Row shape** morphs from its resting radius (12 dp) to a pill (`CircleShape`) with
  `defaultSpatial` (custom `CornerSize` lerping between the two).
- **Thumbnail** morphs from a 6 dp rounded rectangle into a 9-sided "cookie" polygon
  (`Morph(RoundedPolygon.rectangle(...), MaterialShapes.Cookie9Sided)`), `defaultSpatial`,
  `snap()` under reduced motion.
- **Slow spin while playing**: 20 s per revolution, stepped at >= 50 ms (20 fps) on the
  shared playback clock - a display-rate spin would repaint the whole list (including its
  blur) every frame. When paused, spring (`defaultSpatial`) forward to the next symmetric
  angle (multiple of 40 deg for 9 lobes) so the shape rests aligned. Resume from the current
  angle. Disabled when duration scale is 0 or reduce motion is on.
- Accessibility: `stateDescription` "Playing"/"Paused" on the row; no repeating animation
  announcement.

## 8. Segmented groups (settings, menus)

- Rows in a group share a column with 2-4 dp gaps. Outer corners 20 dp (first top, last
  bottom), inner corners 5 dp. While a row is pressed its inner corners animate to the outer
  radius (`fastSpatial`) - the row "detaches" under the finger.
- Container `surfaceContainerHigh`, pressed `surfaceContainerHighest` (animated color).
  With pure-black themes the container tokens collapse to black, so use tonal elevation
  (`surfaceColorAtElevation(6 dp)`, 12 dp pressed) to keep rows visible.
- Group content changes: `fadeIn(300) + expandVertically(300)` per row; whole-list swaps
  crossfade 300 ms; cards use `animateContentSize()` when their description grows.

## 9. Loading

- **Indeterminate**: Material 3 Expressive `LoadingIndicator` (morphing polygon) rather than a
  circular spinner; `ContainedLoadingIndicator` when it sits on imagery or needs a container.
  Over artwork, darken the artwork with a 45 % black scrim only behind a white indicator.
- **Pull to refresh**: `PullToRefreshDefaults.LoadingIndicator`; hide it from accessibility
  while idle at distance 0.
- **Skeletons over spinners** for screens with known layout:
  - Build them from the same layout math as the content (same columns, tile sizes, shelf
    titles, carousel counts) so the swap does not move anything.
  - Blocks use `surfaceContainerHighest`; text lines are pills at 85 % and 55 % width, titles
    168 x 22 dp with 8 dp corners, chips with varied widths (72, 96, 64, 88, 76, 104, 68 dp).
  - Shimmer only while the screen is resumed, visible and not covered by an overlay.
  - Expose one merged "Loading" description as a polite live region.
- **Wavy progress** (`LinearWavyProgressIndicator`, `WavyCircularProgressIndicator`) for
  playback progress in expressive surfaces; the wave animates only while playing.
- **Background loading** of a screen that already shows content: a small indicator at the top
  center that does not shift the content.

## 10. Text

- **Marquee** for single-line titles that overflow: speed-based (30 dp/s), one pass per item
  (restart only when the item changes), initial delay 3 s (10 s in a mini-player), only while
  resumed. Ellipsize before and after the pass. Desktop moves in whole pixels at <= 30 fps.
- **Collapsing header title**: one title, not two crossfading ones. Its typography is
  `lerp(displaySmall, titleLarge, fraction)` and its position lerps from the expanded baseline
  to the toolbar center, driven directly by the scroll fraction (no time animation), so
  reversing a drag reverses the title. Finish the horizontal inset change before the title
  reaches the toolbar controls vertically, reserve the controls' widths, ellipsize long titles
  (RTL included).
- **Expandable text**: `animateContentSize()` with the default spatial spring; never animate
  text size per frame.
- **Swapping text in a fixed slot**: see `transitions.md` section 9.

## 11. Sliders and progress

- The default seek bar is the stock Material 3 `Slider` (Metrolist forbids restyling its
  thumb/track); only colors are themed. Custom styles (wavy/squiggly) are opt-in variants.
- **Squiggly progress** (Android-13-style): wavelength 10 x stroke, amplitude 0.75 x stroke,
  phase speed 4 strokes per second (2.5 s cycle); played part full color, remaining 30 %,
  buffered 38 %; the wave fades into a flat line over 1.5 wavelengths at the playhead;
  amplitude flattens when paused or dragged (550 ms standard-decelerate) and grows back when
  playing (800 ms emphasized-decelerate, 60 ms delay). Reuse one Path (rewind) every frame.
- **Seek labels** update when the displayed second changes, in the same frame as a progress
  step. Desktop seek bars step once per pixel of travel (16-250 ms interval).
- **Detents**: SEGMENT_TICK haptic when crossing a step.

## 12. Status indicators

- **Now-playing bars** (3 bars in 20 dp): bar width 20 % of the box, rounded caps; heights
  ping-pong 0.45 <-> 1 (400 ms, FastOutSlowIn), 1 <-> 0.3 (500 ms, FastOutSlowIn), 0.7 <-> 1
  (350 ms, linear) from one shared phase; drawn in a single Canvas; pause icon when paused;
  animate only while resumed and visible.
- **Overlay badges** on thumbnails: fade with `fastEffects`; scrim 60 % black when active.
- **Live / pulse badges**: decorative loops at 20 fps on desktop, 5 fps unfocused, none hidden.

## 13. Celebrations and playful moments

- **Confetti** on a successful subscribe: 32 rectangles (4 x 7 dp) in primary, secondary and
  tertiary; ballistic paths (x = vx * t, y = (vy * t + t^2) scaled), rotation, alpha 1 - t,
  1000 ms linear, only when the success count increases and animations are enabled.
- **Dice roll** (random pick): rotation 0 -> 360 with squash and stretch
  (scaleX 1 + 0.18 sin(2 pi p), scaleY 1 - 0.14 sin(2 pi p)) and a shape morph peaking at
  half-way (sin(pi p)), on `fastSpatial`; result highlight pulses on `fastEffects`; DICE_ROLL
  haptic; snap when motion is disabled.
- Keep playful motion rare and attached to rare events.

## 14. Charts

- Bars animate their value fraction with `defaultSpatial`, colors with `fastEffects`; the
  selected bar widens (0.55 -> 0.7 of its slot) with `fastSpatial`.
- Heat-map cells: selected corner radius 12 % -> 40 % of the cell and inset 4 -> 2 dp on
  `fastSpatial`.

## 15. Checklist

- [ ] All buttons morph on press (or have an explicit, consistent alternative).
- [ ] Transport controls squish with (0.6, 500); play shape reflects state.
- [ ] Icon swaps are keyed, quick out / bouncier in.
- [ ] Chrome shows/hides with (0.9, 700); FAB collapses after 48 dp and hides near the end.
- [ ] List insert/remove/move animated; removals faster than insertions.
- [ ] Current item: color lerp + pill + cookie morph + gated slow spin.
- [ ] Skeleton mirrors layout; shimmer gated; spinners only for unknown layouts.
- [ ] Marquee speed-based, once per item; collapsing title scroll-driven.
