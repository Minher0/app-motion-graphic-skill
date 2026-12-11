---
name: motionist
description: Always-on motion + UI/UX design system distilled from the Metrolist app (Material 3 Expressive, Compose Multiplatform). Use it for ANY task that creates, changes or reviews user-facing UI in any stack - Jetpack Compose/KMP, Android Views, SwiftUI/UIKit, Flutter, React/Vue/Svelte/plain CSS, React Native - screens, components, animations, transitions, gestures (drag, swipe, sheets, pagers, reorder), loading states, theming and color, typography, spacing, adaptive layout, haptics, focus and accessibility. Gives exact spring/duration/easing tokens, physics and gesture recipes, transition and component specs, performance and reduced-motion rules, so the result feels as polished as Metrolist. Use it even for vague asks like "make it smoother", "add an animation", "polish this screen" or "build a player/bottom sheet".
---

# Motionist - motion & UI design system (Metrolist-grade)

This skill is a distilled, platform-neutral version of how **Metrolist** (an open-source
Material 3 Expressive music client for Android, iOS and desktop, built with Compose
Multiplatform) designs and animates its UI. Every number below comes from its source code or
from the Material 3 tokens it uses; the platform files translate them to other stacks.

Treat it as the house style for any UI you touch: when you write or review interface code,
apply the laws, pick tokens from the tables, follow the matching recipe, and run the
checklist before you call the work done. When a codebase already has its own design system,
keep its visual identity (colors, fonts, brand shapes) and still apply the motion laws,
the interaction rules and the quality bar - map its tokens onto the roles described here
instead of replacing them.

## Workflow

1. **Read the context.** Identify the stack and any existing theme/motion tokens. Reuse them;
   add the missing roles (spatial vs effects springs, shape scale, color roles) next to them.
2. **Classify every change.** For each thing that moves, decide: is it *spatial*
   (position, size, scale, rotation, shape, bounds) or an *effect* (opacity, color, blur)?
   Is it *user-driven* (gesture, scroll) or *state-driven* (tap, data)? This picks the token.
3. **Pick the pattern** from the decision table below and open its reference file.
4. **Implement** with the platform file (`references/platform-*.md`). Convert any spring
   with `scripts/spring_tokens.py` (`--token defaultSpatial`, `--table`, `--css-only`).
5. **Verify** with the checklist at the end (interrupt, reverse, reduced motion, slow
   animations, RTL, large font, light/dark, keyboard, low-end device).

## The laws

These are the reasons Metrolist feels "expensive". Each one prevents a specific class of jank.

1. **One motion scheme, two families.** *Spatial* properties use springs that may overshoot
   slightly (they read as physical). *Effects* (alpha, color, blur) use critically damped
   springs, because an overshooting opacity or color flickers. Never animate a position with a
   linear tween; never bounce an opacity.
2. **Springs for anything interruptible, tweens only on purpose.** Springs keep velocity
   when retargeted, so a reversed gesture or a double tap never jerks. Use tweens only for:
   media-synced timing, choreographed sequences with explicit delays, full-screen image
   crossfades (linear), marquees and decorative loops.
3. **Always retarget from the current value.** Start every animation from what is on screen
   (value *and* velocity), never from the old start. Guard async animations with a
   generation counter or cancellation so a stale animation cannot overwrite newer state, and
   release locks/guards in `finally`.
4. **Under the finger, track 1:1; on release, decide by velocity then position.** No easing
   while dragging. On release: if |velocity| exceeds the fling threshold, go in the fling
   direction; otherwise compare position to the threshold (often the midpoint). Hand the
   release velocity to the settling spring (clamped to a sane maximum).
5. **Continuity over replacement.** What persists across two states should morph (shared
   element, container transform, shape morph, color lerp), not vanish and reappear. Things
   grow from where the user touched (page and popup transform origins = tap point/trigger).
6. **Drive related properties from one progress value.** A sheet's offset, corner radius,
   container color, shadow, scrim and both content layers all derive from a single
   `progress` (0..1). That keeps them synchronized and makes reversal free.
7. **Exits are quicker and quieter than entrances.** Outgoing content fades faster
   (e.g. 120 ms vs 180 ms) or leads by ~90 ms; incoming content takes the time. Only one
   primary motion per moment; secondary elements follow with small stagger (~45-70 ms).
8. **Small, purposeful amplitudes.** Page enter scale 0.96 (0.8 only for an origin-aware
   "expressive" open), popup 0.95 -> 1, press 0.98, icon swap 0.8 -> 1, entrance rise 24 dp,
   nudge 12 dp. Large travel is reserved for large state changes (sheet, pager).
9. **Never flash or jump.** Keep the previous image/text/palette until the next one is
   ready; skip fade-ins for content already in memory; hold old artwork until the
   replacement is decoded; crossfade related metadata (title + artist) together; reserve
   space so text changes do not resize their container.
10. **Respect the user's motion settings - but keep media in sync.** Animator duration scale
    0 or "reduce motion" => snap transitions (`None`/`snap()`), stop decorative loops, keep
    functional feedback. Motion tied to a media clock (lyrics, progress) runs at scale 1 on
    the media clock, because it encodes timing, not decoration.
11. **Do not animate what nobody can see.** Gate loops on lifecycle (resumed/started), window
    visibility and overlays covering the content; snap instead of animating while hidden
    (`if (!visible) snap() else spring()`); resume loops from their current phase.
12. **Animate in the draw phase.** Read animated values inside layer/draw lambdas
    (`graphicsLayer {}`, `transform`, `opacity`), never in layout. Cache paths/outlines per
    progress value, use offscreen compositing only while a fade is in progress, and step
    decorative loops on a shared 20-30 fps clock instead of every vsync.
13. **Block input while content moves.** Pages and popups that are entering or leaving
    consume pointer, key and accessibility input until settled, so a double tap cannot
    navigate twice or hit a ghost.
14. **Feedback is visual + semantic haptics.** Pressed state (shape morph, 0.98 scale or 8 %
    state layer) plus haptics named by meaning: PRESS, TOGGLE_ON/OFF, CONFIRM, REJECT,
    DRAG_START, DRAG_SNAP (threshold crossed, slot swapped), SEGMENT_TICK (slider detent),
    LONG_PRESS. One user-facing switch turns haptics off.
15. **Accessible by construction.** Animated states expose `stateDescription`/live regions;
    focus is restored one frame after a transition settles; keyboard focus rings are drawn
    inside the bounds; contrast is validated (text >= 4.5:1 target, 4.0 floor; controls
    >= 3:1 target, 2.5 floor); targets >= 48 dp; gestures always have a button equivalent.
16. **Design is tonal, rounded and adaptive.** Color comes from roles (`container`/`onContainer`),
    optionally seeded from content (artwork) and validated for legibility; type is the M3
    scale with heavier weights; shapes are generous (16-32 dp) with segmented groups and
    pill/cookie shapes for "current"; spacing sits on a 4/8 grid; layout follows M3 window
    size classes, never orientation.

## Motion tokens (cheat sheet)

Springs are `(dampingRatio ζ, stiffness k)`, mass 1. Settle = time to stay within 0.1 %.
Full conversions (SwiftUI, Flutter, Reanimated, Motion, CSS `linear()`): `references/motion-tokens.md`.

| Role | ζ / k | Overshoot | Settle | Use it for |
|---|---|---:|---:|---|
| `fastSpatial` | 0.6 / 800 | 9.5 % | 360 ms | small parts: press squish, popup scale, chips, toggles, segment corners |
| `defaultSpatial` | 0.8 / 380 | 1.5 % | 435 ms | sheets, shared elements, shape morphs, bounds, seek feedback, icon emphasis |
| `slowSpatial` | 0.8 / 200 | 1.5 % | 600 ms | large/full-screen moves, staggered entrances |
| `fastEffects` | 1.0 / 3800 | 0 | 150 ms | popup/dialog/page fades, list "current" colors |
| `defaultEffects` | 1.0 / 1600 | 0 | 230 ms | content-swap fades, theme/color-scheme interpolation, state colors |
| `slowEffects` | 1.0 / 800 | 0 | 325 ms | large background opacity |
| `chrome` (M3 standard default) | 0.9 / 700 | 0.15 % | 315 ms | nav bar / mini-player show-hide and bound changes, floating bar items |
| `controlSquish` | 0.6 / 500 | 9.5 % | 455 ms | connected button weights on press |
| `pagerSettle` | 1.0 / 1500 | 0 | 240 ms | artwork/carousel settle after release |
| `dragReturn` | 1.0 / 200 (0.5 / 200 playful) | 0 (16 %) | 650 ms | swipe-to-skip card returning to center |

| Timed specs (tweens) | Value |
|---|---|
| Full-screen artwork/background crossfade | 500 ms **linear** (ambient "liquid" art: 1000 ms) |
| Image fade-in after network/disk load | 220 ms; **snap** when served from memory cache |
| Fade-through (swap two whole views in one slot) | in 400 ms delayed 90 ms, out 400 ms |
| Icon swap (selected/unselected) | in: fade 180 ms + scale 0.8 -> 1 (bouncy); out: fade 120 ms + scale 0.85 |
| Expand/collapse a section | fade 300 + size 300, or `defaultEffects` + `defaultSpatial` |
| Sequenced layout move | 450 ms FastOutSlowIn, delayed 200 ms when it must wait for a fade-out |
| Material easings | standard (0.2,0,0,1), emphasized-decelerate (0.05,0.7,0.1,1), standard-decelerate (0,0,0,1), legacy FastOutSlowIn (0.4,0,0.2,1), LinearOutSlowIn (0,0,0.2,1) |
| Predictive-back progress easing | cubic-bezier(0.1, 0.1, 0, 1) |
| Smooth scroll to a target | 500 ms cubic-bezier(0.41, 0, 0.12, 0.99) |
| Marquee | 30 dp/s, one pass per item, after 3 s (10 s in a mini-player) |
| Decorative loops | 20 fps step (50 ms) on a shared clock; 5 fps when window unfocused; paused when hidden |
| Entrance stagger | 70 ms per item, rise 24 dp, scale 0.96 -> 1, alpha 0 -> 1, `slowSpatial` |

| Geometry & thresholds | Value |
|---|---|
| Page transition | scale 0.96 + fade (fast specs), pivot center; expressive open: 0.8 from tap origin |
| Popup/dialog | alpha `fastEffects` 0 -> 1, scale 0.95 -> 1 `fastSpatial`; exit to alpha 0 / scale 0.95 |
| Sheet fling | velocity > 250 px/s expands, < -250 collapses; otherwise nearest midpoint |
| Pager fling / distance | 500 px/s; distance = 18-42 % of pane width (sensitivity), 32 dp gap between panes |
| Swipe-to-skip card | 100 dp x sensitivity factor (0.73-1.73), CONFIRM haptic on commit |
| FAB label collapse | after 48 dp of scroll in one direction; hide near list end |
| Predictive back (sheet) | shrink 48 dp horizontally, 24 dp vertically at full progress, pivot bottom-center |
| Press feedback | scale 0.98 (`defaultSpatial`) or M3 shape morph; state layer 8 % (hover/press) |

## Design tokens (cheat sheet)

Details and rationale: `references/design-system.md`, `references/components-layout.md`.

- **Color:** M3 roles only, never raw hex in components. Dynamic scheme from a seed
  (wallpaper, brand or artwork) via tonal palettes (TonalSpot by default; Neutral if seed
  chroma < 24, Vibrant if >= 48). Validate legibility and fall back to the default seed.
  Selected/current = `primaryContainer`/`onPrimaryContainer`; secondary emphasis =
  `secondaryContainer`; surfaces = `surfaceContainer{Low,,High,Highest}`; disabled = 38 %.
  Animate the whole scheme on change with `defaultEffects`. Optional pure-black dark mode.
- **Type:** M3 scale, heavier: display/headline **Bold**, title **SemiBold**, body Normal,
  label Medium (57/45/36 - 32/28/24 - 22/16/14 - 16/14/12 - 14/12/11 sp). System font
  resolved per locale; disable ligatures for karaoke-style per-letter text.
- **Shape:** extraSmall 16, small 20, medium 24, large 28, extraLarge 32 dp. Cards 20, sheets
  top 32, menus 28 outside / 20 groups, thumbnails 8-12, cover art 28-32, player art 12.
  Segmented groups: outer 20, inner 5 (or 16/4), gap 2-4 dp; pressed item morphs to outer.
  Current/selected item: pill; current artwork: 9-sided "cookie" (morph + slow spin).
- **Spacing:** 4 / 8 / 16 / 24 / 32 / 48. Screen margin 16 (24 at wide outer edges).
  List item 64 dp, thumbnail 48, touch target 48, icon 24 (20 compact).
- **Elevation:** tonal containers first; shadows only for floating things (3-6 dp).
- **Layout:** compact < 600 dp (bottom bar), medium >= 600, expanded >= 840 (two panes),
  large >= 1200, extra-large >= 1600; content max width 1400 dp; fixed pane 360 dp.

## Decision table

| You are building | Recipe (tokens) | Reference |
|---|---|---|
| Page push / pop | scale 0.96 + fade, `fastSpatial`/`fastEffects`; block input until settled | `transitions.md` |
| Detail opened from a card/cover | origin-aware scale 0.8 + shared element (art) + corner-radius morph | `transitions.md` |
| Back gesture (predictive back) | seekable transition scrubbed by gesture; commit animates the rest; cancel springs back | `transitions.md` |
| Dialog, menu, popup | alpha `fastEffects`, scale 0.95 `fastSpatial`, anchored at trigger, kept mounted for exit | `transitions.md` |
| Mini-player <-> full player, bottom sheet | progress-driven container morph + `defaultSpatial` settle + fling 250 px/s + nested scroll | `gestures-physics.md`, `media-ambient.md` |
| Swipe between items (cover pager, carousel) | 1:1 drag, velocity/distance commit, `pagerSettle` with clamped velocity, hold until ready | `gestures-physics.md` |
| Swipe-to-delete, reorder | threshold emphasis + DRAG_SNAP haptic; DRAG_START/DRAG_SNAP on reorder; anchor viewport | `gestures-physics.md` |
| Buttons, toggles, connected groups | shape morph on press, weights squish `controlSquish`, play/pause pill <-> rounded square | `components-motion.md` |
| Navigation bar / rail / FAB | show/hide `chrome`; selected icon pop; label collapse on scroll | `components-motion.md` |
| Swap content in place (title, label, counter) | fade `defaultEffects` + size transform without clipping, keyed by identity | `components-motion.md` |
| Lists: current item, entrance, skeleton | pill + `primaryContainer` lerp; 70 ms stagger; layout-faithful skeleton + gated shimmer | `components-motion.md` |
| Collapsing header | one title, typography lerp driven by scroll fraction, reversible | `components-motion.md` |
| Images, artwork, backgrounds, palettes | crossfades, blur/gradient/liquid backgrounds, palette extraction, theme interpolation | `media-ambient.md` |
| Anything synced to audio/video time | media clock, look-ahead, FLIP stagger, depth-of-field lines, karaoke wipe | `timed-sync-motion.md` |
| Performance problems, battery, jank | draw-phase reads, caching, visibility gating, frame pacing | `performance.md` |
| Reduced motion, focus, TV, screen readers | snap rules, input guards, focus restore, rings, live regions | `accessibility.md` |
| Colors, type, shapes, density, icons | tonal roles, artwork seeding, legibility, type/shape scales | `design-system.md` |
| Component specs and adaptive layout | sizes, paddings, panes, navigation suite, insets | `components-layout.md` |
| Menus, selection, feedback, states | input-aware menus, selection bars, confirmations, empty/loading/error | `ux-patterns.md` |

## Done checklist

Run through this before reporting UI work as finished. Say which items you could not verify.

- [ ] Every animation uses a named token (spatial/effects/chrome...), no stray magic numbers.
- [ ] Opacity/color animations never overshoot; spatial ones never use linear tweens.
- [ ] Interrupt each animation midway (tap again, reverse the drag): no jump, no restart.
- [ ] Gestures track 1:1, commit by velocity then distance, settle with release velocity.
- [ ] Shared/persistent elements morph; pages/popups originate from their trigger.
- [ ] Nothing flashes: images, palettes and text keep the previous value until ready.
- [ ] Input is blocked on entering/leaving content; guards are released in `finally`.
- [ ] Reduced motion / duration scale 0: transitions snap, loops stop, feedback remains.
- [ ] Loops pause when hidden, off-screen, obscured or backgrounded; resume in phase.
- [ ] Animated values are read in draw/layer scope; no per-frame layout or allocation.
- [ ] Haptics are semantic, sparse and globally switchable.
- [ ] Contrast checked over every background (including artwork), states have semantics,
      focus rings visible with a keyboard, targets >= 48 dp, RTL mirrored, large fonts fit.
- [ ] Layout adapts by window size class; content width capped; insets respected.

## Anti-patterns (fix on sight)

- `transition: all`, animating `width/height/top/left/margin` per frame, or layout-driven
  animations where a transform would do.
- Bouncy opacity/color; linear position tweens; easing curves on drag-following values.
- Restarting an animation from its initial value on every state change (`snapTo(0)` then
  animate) when the user can retrigger it.
- Infinite animations without lifecycle/visibility gating; timers driving animations.
- Fading in images that were already cached; spinners where a skeleton fits the layout.
- Disabled-looking clutter for unavailable actions (hide them) or success toasts before the
  operation actually completed.
- One-off colors/radii/durations scattered through components instead of tokens.
- Gestures without a non-gesture alternative; motion with no reduced-motion path.

## Reference map

Load only what the task needs; each file stands alone.

| File | Read it when |
|---|---|
| `references/principles.md` | you need the reasoning behind a law, or must argue a design choice |
| `references/motion-tokens.md` | converting tokens to another stack, choosing durations/easings, CSS springs |
| `references/transitions.md` | navigation, shared elements, predictive back, dialogs/popups, content swaps |
| `references/gestures-physics.md` | drags, flings, sheets, pagers, swipe actions, reorder, nested scroll, haptics |
| `references/components-motion.md` | buttons, toggles, nav bar/rail, FAB, lists, loaders, skeletons, headers, marquee |
| `references/media-ambient.md` | artwork, image loading, player morph, blurred/gradient/liquid backgrounds, palettes |
| `references/timed-sync-motion.md` | lyrics, karaoke, captions, anything driven by a media clock |
| `references/performance.md` | jank, battery, rendering cost, loops, caching, frame pacing |
| `references/accessibility.md` | reduced motion, screen readers, focus, keyboard/TV, contrast |
| `references/design-system.md` | color (incl. artwork seeding), typography, shapes, spacing, density, icons |
| `references/components-layout.md` | component dimensions and anatomy, adaptive layout, panes, navigation suite |
| `references/ux-patterns.md` | menus, sheets vs popups, selection, feedback, empty/loading/error states |
| `references/platform-compose.md` | Jetpack Compose / Compose Multiplatform / Android Views code |
| `references/platform-swiftui.md` | SwiftUI / UIKit code |
| `references/platform-web.md` | CSS, React, Vue, Svelte, Motion/Framer Motion, GSAP, View Transitions |
| `references/platform-flutter.md` | Flutter code |
| `references/platform-react-native.md` | React Native (Reanimated, Gesture Handler) code |

For an audit of an existing app, use the companion `motionist-audit` skill (`/motionist-audit`).
