# Transitions

Navigation, shared elements, predictive back, dialogs and popups, modal sheets, in-place
content swaps and show/hide. Code is shown in Compose (Metrolist's stack); see the platform
files for SwiftUI, web, Flutter and React Native equivalents.

## Contents

1. Page navigation (default pattern)
2. Origin-aware "expressive" navigation
3. Shared elements (cover art card -> header)
4. Predictive back
5. Input guards during transitions
6. Dialogs, menus and popups
7. Modal bottom sheets
8. Container transforms (button -> field, card -> page)
9. In-place content swaps
10. Show / hide (expand, collapse, chrome)
11. Theme and color-scheme transitions
12. Checklist

---

## 1. Page navigation (default pattern)

A **scale-fade**: the incoming page scales from 0.96 to 1 while fading in; the outgoing page
scales from 1 to 0.96 while fading out. Both use the *fast* specs, pivot at the center.

```kotlin
val effects = MaterialTheme.motionScheme.fastEffectsSpec<Float>()   // spring(1, 3800)
val spatial = MaterialTheme.motionScheme.fastSpatialSpec<Float>()   // spring(0.6, 800)
(scaleIn(spatial, initialScale = 0.96f) + fadeIn(effects))
    .togetherWith(scaleOut(spatial, targetScale = 0.96f) + fadeOut(effects))
```

Why this instead of horizontal slides: a slide moves the entire screen by its width (huge
amplitude), competes with horizontal gestures (carousels, swipe-to-skip), and must be
mirrored for RTL. A small scale-fade reads as "depth" (forward = closer) at minimal
amplitude, and the same spec works for push and pop.

Rules:
- Disabled motion (duration scale 0 / reduce motion) -> `EnterTransition.None togetherWith
  ExitTransition.None`. Compute an `enabled` flag once per theme and reuse it.
- Save each destination's UI state (scroll position, expanded sections) with a saveable
  state holder keyed by the route, so pop restores exactly what the user left.
- Use `using null` (no size transform) for full pages; pages have the same size.
- Top-app-bar content that depends on the route fades with `fastEffects` (no scale).

## 2. Origin-aware "expressive" navigation

When a page opens *from a specific visual element* (album card, artist header), the page
should grow out of that element:

- Capture the transform origin **at press time**, before click handlers run: listen on the
  initial pointer pass for `Press` and compute the tapped element's center relative to the
  navigation viewport, normalized to 0..1. Also capture it on key down (Enter/Space/D-pad
  center) for keyboard users. Clear it on any other press in the container.
- Push: incoming page scales from **0.8** around that origin, using the Expressive
  `defaultSpatial` spring (0.8 / 380). Pop: the outgoing page scales back to **0.8** toward
  the same origin. Fades stay on `fastEffects`.
- Remember the origin per destination so the pop returns to the place it came from, even
  after rotation.
- If the source element is no longer visible (scrolled away, carousel item masked), fall
  back to the default pattern: an origin animation toward an invisible point looks broken.

```kotlin
fun transition(pattern: Pattern, isPop: Boolean, origin: TransformOrigin): ContentTransform {
    val spatial = if (pattern == Expressive) MotionScheme.expressive().defaultSpatialSpec<Float>() else fastSpatial
    val enterScale = if (pattern == Expressive && !isPop) 0.8f else 0.96f
    val exitScale  = if (pattern == Expressive && isPop) 0.8f else 0.96f
    val pivot = if (pattern == Expressive) origin else TransformOrigin.Center
    return (scaleIn(spatial, enterScale, pivot) + fadeIn(fastEffects))
        .togetherWith(scaleOut(spatial, exitScale, pivot) + fadeOut(fastEffects))
}
```

Metrolist uses the expressive pattern for "album opened from a card" (except from library
grids and some auto playlists) and "artist -> about this artist". Everything else uses the
default pattern. Reserve the expressive pattern for hero relationships; using it for every
push makes navigation feel heavy.

## 3. Shared elements (cover art card -> header)

The album cover flies from the card into the album header:

1. **Key** = `"album-artwork-$albumId:$token"` where `token` is a random id created per card
   instance. Two cards showing the same album (e.g. in two shelves) must not share a key.
2. **Bounds** animate with the Expressive `defaultSpatial` spring
   (`BoundsTransform { _, _ -> spatial }`).
3. **Corner radius** animates between the card's radius and the header's radius on the
   same spatial spec, driven by the enter/exit transition (`transition.animateDp`), and is
   applied as the layer's clip shape.
4. **Clip in flight**: while flying, clip the element to its scroll container (and to the
   carousel item's mask if it is in a carousel), so it never draws over a top bar or a
   neighbouring rail. Metrolist computes a clip path from the resting element's visible
   bounds and the content viewport.
5. **Visibility check**: only use the shared element when the source card is actually laid
   out and visible (non-empty bounds, carousel mask not empty). Otherwise use the default page
   transition.
6. **Disabled motion**: skip `sharedElement` entirely; just clip the image to its radius.
7. **Desktop variant**: shared player artwork bounds use a deterministic
   `tween(300, FastOutSlowIn)`, and render outside the overlay when animated covers are on so
   late-arriving frames stay in the right layer tree.

In-player artwork between layouts (e.g. artwork beside the title vs large artwork) uses a
shared element with `spring(StiffnessMediumLow = 400, NoBouncy)` and `snap()` when the
user disabled artwork expansion.

## 4. Predictive back

Back must be previewable and cancellable.

**Pages**: drive the page transition with a *seekable* transition state:
- Gesture in progress -> `state.seekTo(progress, previousRoute)`: the same transition a
  normal pop would play is scrubbed by the finger.
- Gesture committed -> `state.animateTo(previousRoute)` from the scrubbed point, then pop the
  back stack.
- Gesture cancelled -> animate back to the current route from the scrubbed point.
- Motion disabled -> `snapTo` and pop.
- Block input on the page while the gesture is in progress or completing.

**Sheets and the full player**: shrink the sheet instead of moving it:
- Ease the raw back progress with cubic-bezier(0.1, 0.1, 0, 1) (fast start, long tail).
- `scaleX = 1 - (48 dp / width) * p`, `scaleY = 1 - (24 dp / height) * p`, pivot at the
  bottom center (offset by the sheet's current translation).
- Counter-scale the sheet's content vertically (`scaleY = scaleX / scaleY`, pivot top) so
  text keeps its aspect ratio while the container shrinks.
- On cancel, spring back to 0 with `defaultSpatial`; on commit, collapse the sheet with
  `defaultSpatial`.
- Only intercept back while the sheet is meaningfully open (progress > 0.2).

## 5. Input guards during transitions

Content that is entering or leaving must not accept input:

```kotlin
fun Modifier.blockInput(blocked: Boolean) =
    then(if (blocked) Modifier.clearAndSetSemantics {} else Modifier)
        .onPreviewKeyEvent { blocked }
        .pointerInput(blocked) {
            if (blocked) awaitPointerEventScope {
                while (true) awaitPointerEvent(PointerEventPass.Initial).changes.forEach { it.consume() }
            }
        }
```

A destination accepts input only when its transition is settled
(`current == target == Visible && !isRunning`, walking up to the root transition) and no
back gesture is in progress. This prevents double navigation from fast taps and clicks
landing on a page that is leaving.

## 6. Dialogs, menus and popups

Metrolist wraps every dialog and button popup in one motion session:

- **Enter**: alpha 0 -> 1 on `fastEffects`; scale 0.95 -> 1 on `fastSpatial`; both launched
  together. **Exit**: alpha -> 0, scale -> 0.95.
- Values are read in `graphicsLayer {}` only: no recomposition or measurement per frame.
- **Retain** the content while the exit animation runs; remove it after. Keep the last
  non-null value so content does not disappear when the data driving it becomes null
  (`PopupContent(value)` keeps `retained` until hidden).
- **Generation counter**: a new show/hide request increments the generation; when an
  animation ends, it only updates `retained/running` if its generation is still current.
- **Input**: accepts input only when visible and not running.
- **Anchor**: popups opened from a button capture the button's window and screen bounds at
  press time and position from them (screen coordinates translated into the popup window,
  because a popup is its own window that the platform may offset). Tapping outside the
  content dismisses.
- Navigation-level popups (screens shown as overlays) use fade + scale from 0.8 on fast specs,
  and fade-only exit.
- Do **not** register shared bounds or hide the opening control for simple popups; a scale
  from the trigger is enough and keeps the control visible.
- Desktop dropdowns use stock Material dropdown motion; keep the selected item composed while
  dismissing so the exit can finish. Cursor menus start at the cursor and flip at window
  edges; button menus open 8 dp from the trigger, below or flipped above, and scroll inside
  the larger space when tall.

## 7. Modal bottom sheets

- Slide from the bottom with the platform's sheet motion; scrim fades with effects timing.
- Support predictive back (section 4) and drag-to-dismiss with fling.
- **Reserve the final height before content arrives** when the content is known to grow
  (Metrolist's devices sheet reserves its expanded height before discovery so it slides once
  instead of sliding then resizing).
- A sheet that hands off to another sheet or dialog keeps its parent alive until the next
  surface takes over; dispose the modal window once it is out of view.
- One scrim only, even with nested pages inside the sheet; pages inside a sheet (e.g. tempo
  and pitch inside an equalizer sheet) animate in both directions and support predictive back.

## 8. Container transforms

**Search button -> search field** (collection pages): the 40 dp icon button expands
horizontally from the end edge into a full-width pill field (`expandHorizontally(defaultSpatial,
expandFrom = End, initialWidth = 40 dp)`, clipped to a 100 dp radius). The sibling order
controls fade out on `fastEffects`. Collapse is the reverse plus a `fastEffects` fade. When
the field closes, return focus to the search button once the transition is idle.

**Card -> page** uses section 2 + 3. **Mini-player -> player** is in `media-ambient.md` and
`gestures-physics.md` (it is gesture-driven).

## 9. In-place content swaps

Use a content-keyed swap (`AnimatedContent` / `matchedGeometryEffect` + `transition(.opacity)`
/ `AnimatedSwitcher`):

- **Text that changes with the item** (track title, artist): fade on `defaultEffects`
  in and out simultaneously, `SizeTransform(clip = false)`, keyed by item id (not by text, so
  identical titles of different items still animate and the same item never re-animates).
- **Fade-through** between two different views in the same slot (artwork vs lyrics):
  `fadeIn(tween(400, delayMillis = 90)) togetherWith fadeOut(tween(400))`.
- **Fixed-height text slots** (a lyric caption): reserve two line heights, center shorter
  text vertically, and crossfade without a size transform so the layout never jumps; measure
  the full content height so translations/romanization stay visible.
- **Labels inside buttons** (Play / Pause): fade on `fastEffects` with
  `SizeTransform { fastSpatial }` so the button width springs to the new label.
- **Icons with selected/unselected variants**: fade + scale 0.8 in, 0.85 out (see
  `components-motion.md`).

## 10. Show / hide

- **Content blocks**: `expandVertically(defaultSpatial) + fadeIn(defaultEffects)` /
  `shrinkVertically(defaultSpatial) + fadeOut(defaultEffects)`. Use one `updateTransition`
  when several blocks depend on the same state so they move together.
- **Chrome** (bottom navigation, floating bar): `expandVertically(spring(0.9, 700),
  expandFrom = Bottom)` / shrink toward the bottom. Report the bar's measured height so
  content padding animates with it.
- **FAB**: `fadeIn(fastEffects) + slideInVertically(fastSpatial) { it / 2 }`; label
  `expandHorizontally(fastSpatial, from = Start) + fadeIn(fastEffects)`.
- **Overlays on media** (seek badge, play badge): `scaleIn(0.7, defaultSpatial) +
  fadeIn(defaultEffects)` / `scaleOut(0.9) + fadeOut`.
- **Indicators for transient states**: delay appearance (~300 ms) so a fast state never
  flashes; fade out before collapsing their space.

## 11. Theme and color-scheme transitions

When the color scheme changes (artwork seed, dark mode, palette style), interpolate every role
with one progress animation on `defaultEffects`:

```kotlin
LaunchedEffect(target) {
    start = displayed          // start from what is on screen
    end = target
    progress.snapTo(0f)
    progress.animateTo(1f, motionScheme.defaultEffectsSpec())
}
displayed = lerpScheme(start, end, progress.value)  // lerp each role
```

Skip the animation (snap) when motion is disabled or reduced. Components that sample the
scheme for interaction indications (focus rings) should read it through
`rememberUpdatedState` so they do not restart while colors animate.

## 12. Checklist

- [ ] Default pages: scale 0.96 + fade on fast specs; disabled motion -> None.
- [ ] Hero opens: origin captured at press; 0.8 scale on defaultSpatial; fallback if source hidden.
- [ ] Shared elements: unique keys per source instance; radius morph; clipped in flight.
- [ ] Predictive back scrubs the real transition; cancel springs back; sheets shrink 48/24 dp.
- [ ] Input blocked on entering/leaving content; focus restored after settle.
- [ ] Popups: fastEffects alpha + fastSpatial 0.95 scale, anchored, retained for exit, generation-guarded.
- [ ] Content swaps keyed by identity, effects-speed fades, no size jumps.
