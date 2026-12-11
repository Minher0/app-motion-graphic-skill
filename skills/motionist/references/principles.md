# Principles: why Metrolist's UI feels the way it does

Use this file to understand the reasoning behind the laws in `SKILL.md`, to make judgment
calls the tables do not cover, and to explain a design decision to someone else. Each pillar
lists what it means, why it matters, the evidence in Metrolist, how to apply it in any stack,
and the smell that tells you it is being violated.

## Contents

1. Physical: motion has mass and velocity
2. Continuous: things transform, they do not teleport
3. Interruptible: the user can always change their mind
4. Choreographed: one hero, clear order, quick exits
5. Restrained: small amplitudes, no decoration for its own sake
6. Honest: never flash, never pretend
7. Respectful: of settings, attention, battery and bodies
8. Synchronized: media time beats animation time
9. Performant by design: the frame budget is a design constraint
10. Adaptive: layout follows the window and the input, not the device name
11. Tonal and legible: color is a system, contrast is verified
12. A short glossary

---

## 1. Physical

**What.** Spatial motion is modelled as a damped spring with stiffness and damping, not as a
curve with a duration. Release velocity from gestures is passed to the spring that settles
the motion.

**Why.** A spring always starts from where the object is and how fast it is moving, so motion
stays continuous even when the target changes mid-flight. A curve with a fixed duration has
to restart, which produces visible kinks and "dead" pauses.

**Evidence.**
- The whole app runs on `MotionScheme.expressive()`; sheets settle with
  `defaultSpatialSpec`, popups scale with `fastSpatialSpec`, shared elements use
  `BoundsTransform { _, _ -> defaultSpatialSpec }`.
- The player bottom sheet keeps an `Animatable<Dp>`; when the window resizes mid-animation it
  maps the value proportionally into the new bounds and restarts the spring *with the old
  velocity* (`animateTo(target, spatialSpec, initialVelocity = velocity)`).
- The artwork pager settles with `initialVelocity = velocityX.coerceIn(0, paneWidth * 1.5)`,
  so a hard flick lands faster but never shoots past the neighbour.

**Apply.** Use spring APIs everywhere a value can be retargeted: Compose `spring`/`Animatable`,
SwiftUI `.spring`, Flutter `SpringSimulation`, Reanimated `withSpring`, Motion `type:"spring"`.
Clamp release velocities. Map old progress into new bounds on resize.

**Smell.** A sheet that "restarts" when you flick it again; a card that jerks when tapped
twice; a hard-coded `duration = 300` on something the user drags.

## 2. Continuous

**What.** If an element exists in both the before and after states, it morphs: bounds, corner
radius, color and shape interpolate. New screens grow from the control that opened them.

**Why.** Continuity tells the user "this is the same thing, now bigger" without words. It
removes the cognitive cost of re-finding content after a transition.

**Evidence.**
- Mini-player to full player: one container whose bounds lerp from the mini-player rect to
  the screen, whose corner radius goes from the mini-player radius to 0, whose color lerps
  from the mini-player container color to `surfaceContainer`, whose border fades out and whose
  shadow fades during the first half (`PlayerSheetContainer.kt`, `BottomSheet.kt`).
- The Expressive mini-player's squircle smoothing (60 %) fades linearly to a plain rounded
  rectangle over the first 20 % of progress, so the smoothed shape never fights the expansion.
- Album card -> album page: the cover is a shared element keyed by album id *plus a per-card
  token* (so two cards of the same album never collide), its corner radius animates from the
  card radius to the header radius, and it is clipped by its scroll container during flight.
- Page transitions capture the press position on `PointerEventPass.Initial` and use it as the
  scale pivot, so a page visibly grows out of the tapped card; keyboard Enter uses the focused
  element's center.
- The current queue row morphs from a 12 dp rounded rectangle to a pill and its thumbnail
  morphs into a 9-sided cookie (`Morph(roundedRect, Cookie9Sided)`).
- The search button expands horizontally from its own 40 dp width into the full search field.

**Apply.** Shared element / container transform APIs (Compose `sharedElement`, SwiftUI
`matchedGeometryEffect`/zoom transitions, Flutter `Hero`, web View Transitions or FLIP).
Derive all visual properties of a morphing container from one progress value.

**Smell.** A thumbnail disappears and a big image fades in somewhere else; a dialog fades in
the middle of the screen when it was opened from a corner button.

## 3. Interruptible

**What.** Any animation can be reversed or retargeted at any time without a jump, and old
asynchronous work can never overwrite newer state.

**Why.** Users tap twice, change their mind mid-swipe, rotate the device, or the data updates
while an animation runs. Without these guards you get flicker, lost state, or double
navigation.

**Evidence.**
- Color-scheme animation: on a new target it restarts *from the currently displayed
  interpolated scheme* (`start = current`), not from the previous target.
- Popups track a `generation`; an interrupted animation only releases its input guard if no
  newer request exists ("An interrupted animation must not release a newer request's input
  guard").
- The artwork pager increments `settleGeneration` on each gesture; only the active settle
  may clear held artwork; cleanup runs in `finally` and snaps to rest under `NonCancellable`.
- Popups and sheets keep their content composed (`retained`) until the exit animation ends,
  even if the data that produced them is already gone (`PopupContent` keeps the last value).
- Predictive back uses a seekable transition: the gesture scrubs the exact transition that a
  normal back would play; cancel animates back from the scrubbed point.
- Lyric line looks store a *segment* (from current look to target look); retargeting starts a
  new segment from the interpolated current look.

**Apply.** Retarget from current value and velocity; use cancellable jobs or tokens; release
locks in `finally`; separate "visible" from "composed/mounted" so exits can finish.

**Smell.** Fast double taps open two pages; a dismissed menu vanishes without animation
because its data became null; reversing a drag snaps.

## 4. Choreographed

**What.** At any moment there is one primary motion. Effects (fades) are faster than spatial
moves. Outgoing content leaves before or faster than incoming content arrives. Secondary
items follow with a small stagger.

**Why.** The eye can follow one movement. Quick exits clear the stage so the entrance reads
as the main event; staggers communicate order and hierarchy.

**Evidence.**
- Page transition = `fastEffects` fade + `fastSpatial` scale; the fade completes well before
  the scale settles.
- Lyrics toggle fade-through: outgoing fades 400 ms immediately, incoming waits 90 ms.
- Navigation icon swap: incoming 180 ms with a bouncy pop, outgoing 120 ms.
- The active-lyrics block: the artwork moves back first, the text fades in 300 ms later; when
  hiding, the text fades out (200 ms) and only then the artwork slides (delay 200 ms).
- Mini-player/full player: collapsed content fades out over the first half of the gesture,
  expanded content fades in over the second half; they never overlap at full opacity.
- List entrance: 70 ms stagger per item; lyrics scroll: 10 % of the scroll duration per line.

**Apply.** Give each transition a lead element; schedule fades on the effects scale and moves
on the spatial scale; delay incoming content slightly; cap staggers (12 steps max).

**Smell.** Everything moves at once at the same speed; two layers are fully visible on top of
each other mid-transition (muddy crossfade).

## 5. Restrained

**What.** Small amplitudes, short distances, and no decorative motion that competes with the
content. Bounce is reserved for small, delightful, infrequent feedback.

**Why.** Large or bouncy motion is tiring when repeated hundreds of times a day, and it slows
the user down.

**Evidence.** Page scale 0.96; popups 0.95; press 0.98; entrance rise 24 dp; overshoot of
the main spatial spring is 1.5 %. The 10 % overshoot spring (`fastSpatial`) only drives small
things. Decorative loops (artwork rotation 20 s per turn, liquid background 70-130 s per
turn) are slow enough to be ambient. Onboarding's ambient motion repeats twice and stops.

**Apply.** Start from the amplitude table in `motion-tokens.md`; if a motion needs to be
noticed, make it *earlier* or *better placed*, not bigger.

**Smell.** Cards that bounce on every tap; pages sliding a full screen width on every push;
infinite pulsing badges.

## 6. Honest

**What.** The interface never shows something that is not true: no empty flashes between
states, no success before completion, no stale content mixed with new content.

**Why.** Flashes and lies erode trust faster than any slowness.

**Evidence.**
- Expanded player keeps the displayed track and decoded cover until the next cover (or the
  mini-player preview) is ready; title and artist crossfade *together*.
- The mini-player publishes its already decoded artwork to the full player
  (`PlayerArtworkHandoff`) so expanding never shows an empty frame.
- After a swipe to the next track, the neighbour pane is *held* in place until the new
  track's artwork is ready, with a 5 s timeout; a queue change that selects a different cover
  releases the hold immediately.
- Images fade in only when they came from network or disk; memory-cache hits snap.
- Copy actions confirm only after the clipboard write completed.
- Skeletons reproduce the real layout (same grid math, same tile sizes), so content
  replaces them without a jump; background reloads never shift the header.

**Apply.** Keep "previous" and "next" separately until "next" is ready; gate success UI on the
real completion; build skeletons from the same layout code as the content.

**Smell.** White flash between two covers; text that changes before the image; "Copied!"
when the copy failed; a list that jumps when data arrives.

## 7. Respectful

**What.** Honour system motion settings, let users disable haptics, and do not spend battery
or attention on things nobody sees.

**Evidence.**
- `rememberNavigationMotion()` returns `enabled = false` when the duration scale is 0; all
  navigation transitions become `None` and shared elements are skipped.
- iOS reduce-motion is observed live; color-scheme animation, cookie rotation, translation
  shimmer and confetti are disabled with it.
- Every loop checks lifecycle state (`RESUMED`/`STARTED`), window visibility
  (`LocalVisualWorkActive`), and whether an overlay covers the content
  (`LocalContentObscured`).
- Haptics go through one semantic API with a global setting.

**Apply.** See `accessibility.md` for each platform's flag, `performance.md` for gating.

## 8. Synchronized

**What.** Motion that represents media time runs on the media clock, not on the animation
clock, and anticipates slightly so it is perceived as on time.

**Evidence.** Lyrics animations run inside `withLyricsMotion`, which pins the duration scale
to 1 (a user with 0.5x animator scale still needs words lit on the beat); highlights look
ahead 190 ms; scrolling starts 350-500 ms before a line; durations are divided by playback
speed; a position jump > 250 ms is treated as a seek and every word animation resumes at its
correct progress instead of replaying.

**Apply.** See `timed-sync-motion.md`.

## 9. Performant by design

**What.** Visual quality includes frame stability. The design chooses techniques that are
cheap to render: transforms instead of layout, cached shapes, layers only while needed.

**Evidence.** Sheet content is not placed at all when its alpha is 0; offscreen compositing
is enabled only while 0 < progress < 1; outlines are memoized per progress value; artwork
blur is downsampled to 128 px and cached; decorative loops step on a 50 ms grid that all loops
share; desktop marquees move in whole pixels at most 30 times a second.

**Apply.** See `performance.md`.

## 10. Adaptive

**What.** Layout and navigation are chosen from window size classes (and posture), never
from "phone/tablet" or orientation. Interaction adapts to the input: touch gets sheets, mouse
gets cursor menus, keyboard/D-pad gets focus rings and focus restoration.

**Evidence.** Bottom bar only at compact width; rail otherwise; two panes from expanded width
or medium width with compact height; content capped at 1400 dp; hinge-aware pane split;
menus opened by mouse appear at the cursor, by touch as sheets.

**Apply.** See `components-layout.md` and `ux-patterns.md`.

## 11. Tonal and legible

**What.** Colors are roles in a generated tonal scheme; the scheme can be seeded from content
(album art) and is validated for contrast before use; text over imagery samples the image to
pick its color.

**Evidence.** `themeColorScheme` rejects illegible generated schemes (text 4.0:1, controls
2.5:1 floors) and falls back to the default seed; artwork seeding uses Material's Score on
exact color counts from a 128 px sample; full-screen artwork titles sample the pixels under
their own bounds to choose a foreground; status-bar icons follow the player foreground.

**Apply.** See `design-system.md`.

## 12. Glossary

- **Spatial / effects**: the two motion families (geometry vs appearance).
- **Retarget**: changing an animation's target while it runs, keeping current value/velocity.
- **Progress-driven**: visuals computed from a 0..1 progress (gesture, scroll, transition)
  instead of being separately animated.
- **Container transform**: a container morphs between two layouts (bounds, shape, color).
- **Shared element**: one element animates its bounds between two screens.
- **FLIP**: First, Last, Invert, Play - measure layout before/after a change, apply the
  inverse offset, animate it to zero.
- **Fade-through**: outgoing fades out, then incoming fades (and optionally scales) in.
- **Input guard**: blocking pointer/key/semantics input on content that is mid-transition.
- **Visibility gating**: stopping animation work when content is not visible.
