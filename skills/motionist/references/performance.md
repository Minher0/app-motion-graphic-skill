# Performance: motion that never drops a frame

A beautiful animation that stutters is worse than none. These are the rendering rules
Metrolist follows; each has a cross-platform equivalent.

## Contents

1. Read animated values in the draw phase
2. Prefer transforms over layout
3. Layers and compositing only while needed
4. Cache shapes, paths, gradients and masks
5. Do not place what is invisible
6. One clock for decorative loops
7. Visibility gating (lifecycle, window, overlays)
8. Heavy work off the main thread
9. Allocation-free frames
10. Desktop and software renderers
11. Platform translations
12. Profiling checklist

---

## 1. Read animated values in the draw phase

In Compose, reading an animated `State` during composition recomposes every frame; reading it
during layout re-measures every frame; reading it inside `graphicsLayer { }`, `drawBehind`,
`drawWithContent` or a lambda-based `offset { }` only redraws.

```kotlin
// Good: only the layer is updated per frame
Modifier.graphicsLayer {
    alpha = session.alpha.value
    scaleX = session.scale.value; scaleY = session.scale.value
}
// Good: pass providers, not values
CrossfadeArtwork(progress = { crossfade.progress })  // read inside graphicsLayer
// Avoid: Modifier.alpha(animatedAlpha) with a value read in composition, Modifier.offset(x = animatedDp)
```

Metrolist passes `() -> Float` / `() -> Long` providers (sheet progress, crossfade progress,
lyrics position, line color) down to the draw code everywhere.

Equivalents: SwiftUI - animate `opacity/scaleEffect/offset` (render-time) rather than
`frame`; web - animate `transform`/`opacity` only; Flutter - `Transform`/`Opacity`/
`FadeTransition` driven by an `Animation` (not `setState`); React Native - Reanimated
`useAnimatedStyle` on the UI thread.

## 2. Prefer transforms over layout

- Move with translation, grow with scale, fade with alpha. Animate *size* only when siblings
  must reflow (expand/collapse), and then with the platform's size transition, not per-frame
  width/height writes.
- When a layout change is unavoidable (lyrics block appearing), use FLIP: change layout
  once, then animate an inverse transform to zero (`timed-sync-motion.md` section 5).
- Shape morphs: compute the outline from the progress in `createOutline` (cheap), apply it
  as the layer's clip shape.

## 3. Layers and compositing only while needed

- Group opacity (fading a subtree as one) needs an offscreen layer; enable it **only while a
  fade is in progress** (`CompositingStrategy.Offscreen` when `0 < progress < 1`, `Auto`
  otherwise). Elements that are not overlapping can use `ModulateAlpha` (no offscreen buffer).
- A clipped layer already clips to its outline: do not clip twice (it doubles the path
  mask cost).
- Use four-corner rounded rects for top-rounded clips (extend the rect below the visible
  area by `2 x radius`) instead of generic path clips during drags.
- Fading edges: one offscreen layer + a destination-in gradient; not one per item.

## 4. Cache shapes, paths, gradients and masks

- **Outline memoization**: one shape object per progress value; it remembers its last
  outline for the same size/density/direction, so the clip and the container drawing share
  one path per frame.
- Copy paths before translating them if the source shape may be reused elsewhere.
- Lyrics: glyph masks rasterized once per line layout; wipe gradients cached by
  (colors, band width) and translated rather than rebuilt; spring curves cached by rounded
  (duration, damping); emphasis curves precomputed into 61-sample tables.
- Polygon shapes (cookie, sunny...) are converted to paths once and fitted to bounds; never
  rebuild `RoundedPolygon`s per frame.
- Reuse `Path`/`PathMeasure` objects with `rewind()` for per-frame drawings (wavy progress).

## 5. Do not place what is invisible

- In the player sheet, the expanded content is not placed while its alpha is 0, and the
  collapsed content is clipped to an empty shape when hidden; both are also removed from focus
  traversal and accessibility.
- Hide fully transparent layers instead of drawing them at alpha 0.
- Keep neighbours that must appear instantly (pager panes) composed and loaded but at alpha 0
  only while they are needed (when swipe is enabled).

## 6. One clock for decorative loops

Display-rate loops on 120-180 Hz panels repaint expensive surfaces (blurred lists, shaders)
for no visible benefit.

- Keep one monotonic origin (`playbackAnimationOrigin`).
- Each loop waits `interval - (now mod interval)` then writes its state: loops with the same
  interval tick in the same frame and share repaints.
- Intervals: 50 ms (20 fps) for rotations, liquid backgrounds, animated gradients; 16 ms grid
  for synced lyrics on desktop; vsync only for functional, user-driven motion.
- Write the new value directly (state write schedules the repaint); do not wait on the frame
  clock first (that schedules an extra render of the previous phase).
- Desktop: 30 updates/s for wavy bars, 20 for pulses, 5 for any loop in a visible but
  unfocused window.

## 7. Visibility gating

Gate every continuous animation on all of:
- lifecycle at least `STARTED` (or `RESUMED` for shimmer/bars),
- window/scene visible (desktop workspaces, minimized windows, iOS background),
- content not obscured by an overlay (a full-screen player over a list stops the list's
  decorative loops),
- feature state (playing, expanded, setting enabled).

When gated off: stop requesting frames, keep the phase, and resume from it. Animated
artwork and lyrics run only while visible; hidden players release frame work but keep
playback.

## 8. Heavy work off the main thread

- Blur, palette quantization, bitmap scaling and image decoding run on background
  dispatchers; results are cached and faded in.
- Serialize expensive generation (e.g. blur buffers for crossfading covers) to bound peak
  memory; cap buffers (continuation bitmaps <= 1080 px, palettes 128 px, blur sources 128 px).
- Cancel stale work on change (track changes cancel the previous palette request).

## 9. Allocation-free frames

- No object allocation inside draw lambdas for things that can be remembered (brushes with
  fixed colors, paints, paths, shadows); allocate only what depends on per-frame values.
- Precompute static per-item data (cluster positions, line metrics) when the content
  changes, not per frame.
- Use primitive state holders (`mutableFloatStateOf`, `mutableLongStateOf`) for values
  updated every frame.

## 10. Desktop and software renderers

- Software rasterizers repaint the whole window on the CPU for every change: avoid per-frame
  shaders there, snapshot static backdrops, and quantize marquees (whole pixels, <= 30 fps).
- Pace frames to the content's data rate (lyrics position has a 16 ms grid; animating at
  180 Hz just repeats work).
- Raster snapshots of blur nodes: redraw only when artwork, size, density, theme or
  animation inputs change; release on detach.

## 11. Platform translations

| Concern | Compose | SwiftUI / UIKit | Web | Flutter | React Native |
|---|---|---|---|---|---|
| Draw-phase animation | `graphicsLayer {}`, `drawWithContent`, `offset {}` | `opacity`, `scaleEffect`, `offset`, `drawingGroup()` for complex vectors | `transform`, `opacity`, `will-change` only during motion | `AnimatedBuilder` + `Transform`/`Opacity`, `RepaintBoundary` | Reanimated `useAnimatedStyle` (UI thread) |
| Offscreen only while fading | `CompositingStrategy.Offscreen` conditional | `.compositingGroup()` conditional | add `isolation`/`will-change` during transition | `Opacity` widget only while animating, else `AnimatedOpacity` end state | avoid `renderToHardwareTextureAndroid` permanently |
| Shared loop clock | `withFrameMillis` / delay to grid | `TimelineView(.periodic(from:by:))` | one `requestAnimationFrame` loop, throttled | one `Ticker`, compute phase | one `useFrameCallback` |
| Visibility gating | lifecycle + `LocalVisualWorkActive` | `scenePhase`, `onAppear/onDisappear` | `document.visibilityState`, `IntersectionObserver` | `TickerMode`, `VisibilityDetector`, lifecycle | `AppState`, `useIsFocused` |

## 12. Profiling checklist

- [ ] Record a trace while dragging the sheet and skipping tracks: no frame over budget.
- [ ] Recomposition / re-render counts stay flat during an animation.
- [ ] GPU overdraw: no hidden full-screen layers drawn at alpha 0.
- [ ] CPU near idle when the app is visible but static (no hidden loops).
- [ ] Low-end device (or 4x CPU throttling) remains responsive during transitions.
