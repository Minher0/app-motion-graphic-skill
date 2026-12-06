# Motion tokens

Every motion value used by Metrolist, why it exists, and how to express it on any stack.
Regenerate or convert any spring with `scripts/spring_tokens.py`.

## Contents

1. The two families
2. Spring tokens (Material 3 Expressive and Standard)
3. Compose presets and component springs used by Metrolist
4. How to choose a spring
5. Tween durations and easings
6. Where Metrolist uses tweens (and why not springs)
7. Delays, staggers and sequencing
8. Amplitudes: scales, offsets, alphas
9. Thresholds: velocities and distances
10. Clocks and frame rates for loops
11. Cross-platform mapping
12. CSS `linear()` springs

---

## 1. The two families

Material 3 (and Metrolist, which installs `MotionScheme.expressive()` app-wide through
`MaterialExpressiveTheme`) splits motion into two families:

- **Spatial**: anything that changes *where* or *how big/what shape* something is: offset,
  bounds, size, scale, rotation, corner radius, shape morph. These springs may overshoot a
  little because physical objects do; the overshoot is what makes them feel alive.
- **Effects**: anything that changes *how it looks* without moving: opacity, color, blur,
  tint. These springs are critically damped (ζ = 1). An overshooting alpha would go above 1
  or dip below 0 for a frame (visible flicker); an overshooting color would tint the UI with a
  hue that is in neither the start nor the end palette.

Each family has three speeds: **fast** (small things, short distances), **default** (most
component and sheet motion), **slow** (large, full-screen or attention-shaping motion).

## 2. Spring tokens

Mass = 1. Settle = the last moment the value leaves the band (1 % or 0.1 %) around the target.
"Response" is the period of the undamped spring, which is what SwiftUI calls `response`
or `duration` and Motion calls `visualDuration`.

### Material 3 Expressive (Metrolist's scheme)

| Token | Damping ratio ζ | Stiffness k | Overshoot | Peak | Settle 1 % | Settle 0.1 % | Response |
|---|---:|---:|---:|---:|---:|---:|---:|
| `fastSpatial` | 0.6 | 800 | 9.48 % | 139 ms | 221 ms | 359 ms | 0.222 s |
| `defaultSpatial` | 0.8 | 380 | 1.52 % | 269 ms | 326 ms | 435 ms | 0.322 s |
| `slowSpatial` | 0.8 | 200 | 1.52 % | 370 ms | 449 ms | 599 ms | 0.444 s |
| `fastEffects` | 1.0 | 3800 | 0 | - | 108 ms | 150 ms | 0.102 s |
| `defaultEffects` | 1.0 | 1600 | 0 | - | 166 ms | 231 ms | 0.157 s |
| `slowEffects` | 1.0 | 800 | 0 | - | 235 ms | 326 ms | 0.222 s |

### Material 3 Standard

| Token | ζ | k | Overshoot | Settle 1 % | Settle 0.1 % |
|---|---:|---:|---:|---:|---:|
| `standardFastSpatial` | 0.9 | 1400 | 0.15 % | 137 ms | 224 ms |
| `standardDefaultSpatial` ("chrome") | 0.9 | 700 | 0.15 % | 194 ms | 317 ms |
| `standardSlowSpatial` | 0.9 | 300 | 0.15 % | 296 ms | 484 ms |
| effects | same as Expressive | | | | |

Metrolist uses the Standard default spatial spring, written literally as
`spring(dampingRatio = 0.9f, stiffness = 700f)`, for app *chrome*: the navigation bar
show/hide progress, floating navigation items, and re-collapsing the mini-player when its
collapsed bound changes. Chrome should move decisively and never wobble, because it frames the
content instead of being the content.

## 3. Compose presets and component springs used by Metrolist

| Name | ζ | k | Overshoot | Settle 0.1 % | Where |
|---|---:|---:|---:|---:|---|
| `spring()` default | 1.0 | 1500 (Medium) | 0 | 238 ms | every `animate*AsState` without spec, `animateColorAsState`, artwork pager settle (`NoBouncy` + `StiffnessMedium`) |
| NoBouncy + MediumLow | 1.0 | 400 | 0 | 462 ms | default of `fadeIn()`, `scaleIn()`, `expand*()`; player album-art shared bounds; lyrics line color |
| NoBouncy + Low | 1.0 | 200 | 0 | 652 ms | mini-player swipe card returning to center; lyrics karaoke "sung" state |
| MediumBouncy + Low | 0.5 | 200 | 16.3 % | 898 ms | Expressive mini-player swipe return (deliberately playful) |
| MediumBouncy + MediumLow | 0.5 | 400 | 16.3 % | 635 ms | navigation rail: selected icon pops in |
| controlSquish | 0.6 | 500 | 9.48 % | 455 ms | connected play / previous / next buttons re-weighting on press |
| railWidth | 0.82 | 380 | 1.11 % | 442 ms | wide navigation rail width 96 <-> 220 dp |

Compose constants for reference: stiffness High 10000, Medium 1500, MediumLow 400, Low 200,
VeryLow 50; damping HighBouncy 0.2, MediumBouncy 0.5, LowBouncy 0.75, NoBouncy 1.0.

## 4. How to choose a spring

1. Decide the family (spatial vs effects). If in doubt: does the element's geometry change?
   Then spatial.
2. Decide the speed by *distance and size*, not by importance:
   - fast: < ~48 dp travel or component-internal changes (press, toggle, chip, corner).
   - default: component and container changes, sheets, shared elements, icons.
   - slow: full-screen or first-appearance motion where the user should follow the path.
3. Decide personality only for spatial:
   - ζ 0.9-1.0: functional chrome, navigation, anything repeated many times a minute.
   - ζ 0.8: standard expressive feel (default).
   - ζ 0.6: playful *small* feedback (press squish, small pops). Never on large surfaces:
     a 10 % overshoot of a full-screen sheet is 80+ dp of wobble.
   - ζ 0.5: rare, delightful one-offs (a card snapping back after a swipe in the
     "Expressive" mini-player style, a nav icon pop). Not for anything frequent.
4. Never pick a spring for its "duration". Springs have no duration; they have a stiffness.
   If something feels slow, raise k; if it wobbles, raise ζ.

Duration scale: springs in Compose honour the system animator-duration scale through
`MotionDurationScale`; at scale 0 they finish immediately. Mimic this elsewhere
(see `accessibility.md`).

## 5. Tween durations and easings

### Material 3 duration tokens

| Token | ms | Token | ms | Token | ms | Token | ms |
|---|---:|---|---:|---|---:|---|---:|
| short1 | 50 | medium1 | 250 | long1 | 450 | extraLong1 | 700 |
| short2 | 100 | medium2 | 300 | long2 | 500 | extraLong2 | 800 |
| short3 | 150 | medium3 | 350 | long3 | 550 | extraLong3 | 900 |
| short4 | 200 | medium4 | 400 | long4 | 600 | extraLong4 | 1000 |

### Easings

| Name | cubic-bezier | Character / use |
|---|---|---|
| Standard (= Emphasized approximation) | (0.2, 0, 0, 1) | default tween for on-screen moves |
| Standard decelerate | (0, 0, 0, 1) | elements arriving; Metrolist: wavy progress flattening (550 ms) |
| Standard accelerate | (0.3, 0, 1, 1) | elements leaving for good |
| Emphasized decelerate | (0.05, 0.7, 0.1, 1) | hero arrival; Metrolist: wavy progress growing back (800 ms, 60 ms delay) |
| Emphasized accelerate | (0.3, 0, 0.8, 0.15) | hero exit |
| Legacy / FastOutSlowIn | (0.4, 0, 0.2, 1) | Metrolist: lyrics drawer (300 ms), lyrics-space reflow (450 ms), line focus, desktop shared art (300 ms) |
| LinearOutSlowIn | (0, 0, 0.2, 1) | fades that should start immediately and ease out (lyrics background vocals alpha in) |
| Linear | (0, 0, 1, 1) | crossfades between two full-screen images, progress/timed wipes, loops |
| Predictive-back progress | (0.1, 0.1, 0, 1) | maps raw back-gesture progress to sheet shrink |
| Smooth scroll ("LyPlus") | (0.41, 0, 0.12, 0.99) | programmatic scroll to a target (500 ms) |
| CSS ease | (0.25, 0.1, 0.25, 1) | lyrics gap dots fade (200 ms), karaoke glow envelope |
| CSS ease-in-out / ease-out | (0.42, 0, 0.58, 1) / (0, 0, 0.58, 1) | karaoke letter swipes |
| Smoothstep | t*t*(3-2t) | releasing an emphasized lyric glyph |

Why linear for image crossfades: during a crossfade both layers are visible; with an eased
curve the summed opacity of two independent layers dips mid-way and the background looks
like it "breathes". Linear keeps perceived brightness steady.

## 6. Where Metrolist uses tweens (and why not springs)

| Motion | Spec | Reason |
|---|---|---|
| Player background artwork crossfade on track change | 500 ms linear (seekable to the audio crossfade progress) | image dissolve, may be driven by audio crossfade |
| Gradient background stop colors | 500 ms | ambient color drift, never interrupted mid-gesture |
| Animated-cover (Canvas) clip and cover alpha | 300 ms | media layer handoff |
| "Liquid" artwork crossfade | 1000 ms | slow ambient background |
| Image fade-in after load | 220 ms; snap if memory-cached | perceived loading, no fade when instantaneous |
| Lyrics toggle (artwork <-> lyrics) | in 400 ms delayed 90, out 400 | fade-through: outgoing leaves first |
| Active lyric line swap | 400 / 400 fade | text swap in fixed-height slot |
| Filled lyric block appears / leaves | in 300 delayed 300 / out 200 | waits until artwork moved away |
| Lyric block space (artwork slides) | 450 ms FastOutSlowIn, delayed 200 when hiding | sequencing: leave only after lines faded |
| Tablet lyrics drawer | 300 ms FastOutSlowIn | coordinated layout split |
| Settings rows appear | fade 300 + expandVertically 300 | list content change |
| Search field reveal | fade 200 + expand 250 / fade 150 + shrink 200 | exit faster than entrance |
| Navigation icon swap | in: fade 180 + scale 0.8 (bouncy spring); out: fade 120 + scale 0.85 in 120 | outgoing is quicker |
| Recognition screen state swap | in: fade 220 + scale 0.94, delayed 60; out: fade 100 + scale 120 ms | hero swap with lead-out |
| Onboarding welcome | fade 320 | first impression, calm |
| Wavy progress flatten / grow | 550 standard-decelerate / 800 emphasized-decelerate delayed 60 | state, not gesture |
| Desktop player show/hide | fade 200; shared artwork bounds 300 FastOutSlowIn | desktop prefers short deterministic motion |
| Lyrics forced scroll | 500 ms (0.41,0,0.12,0.99) | scroll to a target |
| Lyrics blur boundaries | 350 ms | follows the active line |
| Confetti | 1000 ms linear | particle physics computed per frame |
| Translation shimmer | 2400 ms linear loop | sweeping highlight |

Rule of thumb: if the user can grab it, interrupt it, or retrigger it quickly, use a spring.

## 7. Delays, staggers and sequencing

- **Fade-through**: incoming starts 90 ms after outgoing (M3 fade-through: out 90 ms, in
  210 ms; Metrolist's softer player variant uses 400/400 with a 90 ms lead).
- **Exit-before-enter sequencing**: delay the layout change by the outgoing fade (200 ms)
  so the space only collapses after its content disappeared; reverse order when entering
  (move space first, then fade content in after 300 ms).
- **List entrance stagger**: 70 ms per index on `slowSpatial` (rise 24 dp, scale 0.96).
- **Lyrics scroll stagger**: each following line delayed by 10 % of the scroll duration
  (about 45 ms), capped at 12 steps (6 when the move comes from a seek).
- **Show delays**: transient indicators wait 300 ms before appearing so quick states never
  flash (instrumental-break dots); avoid loaders for operations < 300 ms.
- **Focus after motion**: request focus one frame after the transition settles.

## 8. Amplitudes

| What | Value |
|---|---|
| Page enter / exit scale (default) | 0.96 |
| Page enter / pop-exit scale (expressive, from origin) | 0.8 |
| Navigation popup scale in | 0.8 (fade + scale), exit fade only |
| Dialog / button popup scale | 0.95 -> 1 |
| Seek-feedback badge | scale in from 0.7, out to 0.9; arrow nudges 12 dp toward the seek direction then springs back |
| Press scale | 0.98 (cards, mini-player) |
| Entrance | rise 24 dp + scale 0.96 + alpha |
| Icon swap | 0.8 (in) / 0.85 (out) |
| Swipe-to-delete icon | 0.9 idle -> 1.2 at threshold |
| Lyrics inactive line scale by distance | 0-1: 0.97, 2-3: 0.93, 4: 0.90, >=5: 0.85 (unsynced: 0.92) |
| Lyrics unlit alpha | 0.55 (0.2 with additive blending); translation 0.5 active |
| Background vocals line | scale 0.8 -> 1 with spring-shaped easing |
| Gap/instrumental dots exit | keyframes 1 -> 1.2 (35 %) -> 0 over 800 ms |
| Dice roll | 360 deg, squash/stretch scaleX 1 + 0.18 sin(2 pi p), scaleY 1 - 0.14 sin(2 pi p) |
| Recognition level pulse | scale 1 + 0.06 x smoothed audio level |
| Heat-map cell selection | corner 12 % -> 40 % of cell, inset 4 -> 2 dp (`fastSpatial`) |

## 9. Thresholds

| Gesture | Commit rule |
|---|---|
| Bottom sheet / player | fling > +250 px/s expand, < -250 px/s collapse (or dismiss if below collapsed); else nearest midpoint between anchors |
| Artwork pager | fling >= 500 px/s; else distance >= paneWidth x (0.42 - 0.0024 x sensitivity) (42 % to 18 %); release velocity clamped to +-1.5 x pane width per second |
| Mini-player swipe to skip | distance > 100 dp x (173 - sensitivity) / 100 (1.0 at the default 73 %) |
| Swipe to dismiss row | Material positional threshold; emphasis + DRAG_SNAP haptic the moment the target flips |
| Back gesture on sheet | handled only while sheet progress > 0.2 |
| Seek detection (timed motion) | position jump > 250 ms restarts synced animations from the right phase |
| Direction lock | first movement past touch slop: vertical if |dy| > |dx| |
| Edge exclusion | ignore drags starting inside the system gesture inset at the bottom |
| Double-tap seek multiplier | consecutive double taps within 1 s add one step each |

## 10. Clocks and frame rates for loops

- One monotonic origin shared by every decorative loop; each loop waits until the next
  multiple of its interval, so repaints coalesce into the same frames.
- Decorative rotation, liquid background, animated gradient: 50 ms steps (20 fps).
- Desktop: wavy bars 30 updates/s, pulses and celebration loops 20/s, all reduced to 5/s
  when the window is visible but unfocused, stopped when hidden.
- Media-synced motion (lyrics, progress, seek bar) keeps its own cadence (16 ms grid for
  lyrics on desktop; one progress step per pixel of travel, between 16 and 250 ms).
- Mobile: vsync for functional motion; quantized steps only for decorative loops that would
  otherwise repaint expensive content (blurred lists, shaders) every frame.

## 11. Cross-platform mapping

For stiffness `k`, damping ratio `z`, mass 1: `response = 2*pi/sqrt(k)`,
damping coefficient `c = 2*z*sqrt(k)`, SwiftUI `bounce = 1 - z`.

| Token | Compose | SwiftUI | Flutter `SpringDescription` | Reanimated / Motion | Android Views `SpringForce` |
|---|---|---|---|---|---|
| fastSpatial | `spring(0.6f, 800f)` | `.spring(response: 0.222, dampingFraction: 0.6)` | `withDampingRatio(mass:1, stiffness:800, ratio:0.6)` | `{stiffness:800, damping:33.94, mass:1}` | `setStiffness(800f).setDampingRatio(0.6f)` |
| defaultSpatial | `spring(0.8f, 380f)` | `.spring(response: 0.322, dampingFraction: 0.8)` | `(1, 380, 0.8)` | `{380, 31.19}` | `(380f, 0.8f)` |
| slowSpatial | `spring(0.8f, 200f)` | `.spring(response: 0.444, dampingFraction: 0.8)` | `(1, 200, 0.8)` | `{200, 22.63}` | `(200f, 0.8f)` |
| fastEffects | `spring(1f, 3800f)` | `.spring(response: 0.102, dampingFraction: 1)` | `(1, 3800, 1.0)` | `{3800, 123.29}` | `(3800f, 1f)` |
| defaultEffects | `spring(1f, 1600f)` | `.spring(response: 0.157, dampingFraction: 1)` | `(1, 1600, 1.0)` | `{1600, 80}` | `(1600f, 1f)` |
| slowEffects | `spring(1f, 800f)` | `.spring(response: 0.222, dampingFraction: 1)` | `(1, 800, 1.0)` | `{800, 56.57}` | `(800f, 1f)` |
| chrome | `spring(0.9f, 700f)` | `.spring(response: 0.237, dampingFraction: 0.9)` | `(1, 700, 0.9)` | `{700, 47.62}` | `(700f, 0.9f)` |
| controlSquish | `spring(0.6f, 500f)` | `.spring(response: 0.281, dampingFraction: 0.6)` | `(1, 500, 0.6)` | `{500, 26.83}` | `(500f, 0.6f)` |
| pagerSettle | `spring(1f, 1500f)` | `.spring(response: 0.162, dampingFraction: 1)` | `(1, 1500, 1.0)` | `{1500, 77.46}` | `(1500f, 1f)` |

UIKit: `UISpringTimingParameters(mass: 1, stiffness: k, damping: c, initialVelocity:)`, or
`UIView.animate(springDuration: response, bounce: 1 - z)` on iOS 17+.

## 12. CSS `linear()` springs

A spring's *shape* depends only on ζ; stiffness only stretches it in time. So the web needs
one `linear()` curve per damping ratio plus one duration per token. The curves below were
sampled from the exact step response (tolerance 0.1 %) and simplified to stay within 0.25 %.

```css
:root {
  /* curve per damping ratio */
  --spring-z1:   linear(0, 0.0028 0.8%, 0.0162 2.1%, 0.0386 3.3%, 0.0786 5%, 0.1529 7.5%, 0.3617 13.8%, 0.467 17.1%, 0.5612 20.4%, 0.6334 23.3%, 0.7041 26.7%, 0.7631 30%, 0.8169 33.8%, 0.8596 37.5%, 0.8992 42.1%, 0.9304 47.1%, 0.9538 52.5%, 0.9715 58.8%, 0.9831 65.4%, 0.9913 73.8%, 1);
  --spring-z09:  linear(0, 0.0051 1.2%, 0.0193 2.5%, 0.0494 4.2%, 0.0892 5.8%, 0.1738 8.8%, 0.3907 15.4%, 0.4937 18.8%, 0.5869 22.1%, 0.6684 25.4%, 0.7378 28.7%, 0.7958 32.1%, 0.8434 35.4%, 0.8858 39.2%, 0.9216 43.3%, 0.9499 47.9%, 0.9721 53.3%, 0.9866 59.2%, 0.9954 65.8%, 1 73.8%, 1);
  --spring-z08:  linear(0, 0.0053 1.2%, 0.0267 2.9%, 0.0612 4.6%, 0.1054 6.2%, 0.1981 9.2%, 0.4342 15.8%, 0.5323 18.8%, 0.6338 22.1%, 0.7116 25%, 0.7784 27.9%, 0.8417 31.2%, 0.892 34.6%, 0.931 37.9%, 0.9632 41.7%, 0.9855 45.4%, 1.0024 50%, 1.0117 55%, 1.0148 64.6%, 1);
  --spring-z06:  linear(0, 0.0077 1.2%, 0.029 2.5%, 0.0619 3.8%, 0.1199 5.4%, 0.1716 6.7%, 0.2481 8.3%, 0.5391 14.2%, 0.6567 16.7%, 0.7624 19.2%, 0.8535 21.7%, 0.9287 24.2%, 0.9882 26.7%, 1.0326 29.2%, 1.0636 31.7%, 1.0777 33.3%, 1.0889 35.4%, 1.0944 39.6%, 1.0816 44.6%, 1.0192 58.8%, 0.998 67.1%, 0.991 77.9%, 1);
  --spring-z05:  linear(0, 0.0054 0.8%, 0.0319 2.1%, 0.0771 3.3%, 0.137 4.6%, 0.2083 5.8%, 0.2875 7.1%, 0.6008 11.7%, 0.7348 13.8%, 0.8539 15.8%, 0.9358 17.5%, 1.0046 19.2%, 1.072 21.2%, 1.1193 23.3%, 1.1483 25.4%, 1.1579 26.7%, 1.163 28.3%, 1.1546 31.2%, 1.1272 34.6%, 1.0498 41.7%, 1.0188 45%, 0.9913 49.2%, 0.977 53.3%, 0.9736 56.2%, 0.975 60%, 0.9966 73.3%, 1.0031 80.4%, 1);

  /* tokens = curve + duration (time to settle within 0.1 %) */
  --motion-fast-spatial:     360ms var(--spring-z06);
  --motion-default-spatial:  430ms var(--spring-z08);
  --motion-slow-spatial:     600ms var(--spring-z08);
  --motion-fast-effects:     150ms var(--spring-z1);
  --motion-default-effects:  230ms var(--spring-z1);
  --motion-slow-effects:     330ms var(--spring-z1);
  --motion-chrome:           320ms var(--spring-z09);
  --motion-control-squish:   450ms var(--spring-z06);
  --motion-pager-settle:     240ms var(--spring-z1);
}
```

CSS transitions restart from the current computed value when retargeted, but they do not
carry velocity. For gesture-driven motion on the web use a JS spring (Motion, Framer
Motion, react-spring, GSAP with physics) - see `platform-web.md`.
