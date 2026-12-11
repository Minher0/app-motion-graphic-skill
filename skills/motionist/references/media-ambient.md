# Media and ambient motion

Images, artwork, video covers, player backgrounds, palettes extracted from artwork, and the
text that sits on top of them. This is where Metrolist's "premium" look mostly comes from.

## Contents

1. Image loading without flashes
2. Artwork continuity across player states
3. Track-change crossfades driven by audio
4. Background styles (solid, gradient, animated gradient, blurred, liquid, full-screen)
5. Blur: native, fallback, budgets
6. Palette extraction: theme seed and player gradient
7. Animating color schemes
8. Text and controls over imagery
9. Video and animated covers
10. Visibility and battery
11. Checklist

---

## 1. Image loading without flashes

- Keep the **previous successful painter as a preview** while a new request for the same slot
  loads; replace it only on success; clear it on error.
- Fade in only real loads: `tween(220)` when the image came from network or disk; `snap()`
  when it came from the memory cache (no pointless fade when re-showing a screen).
- Show a loading indicator only while nothing is displayable; fade it with `1 - imageAlpha`
  so the two crossfade instead of stacking.
- On error show a neutral placeholder icon (music note on `onSurfaceVariant`), never a broken
  image.
- Decode at the displayed size (size resolver from constraints) with the right scale mode
  (fit vs fill); prefetch neighbours you are likely to show next (adjacent covers in a pager).
- Square, centered crops for covers; video thumbnails use the letterbox-free variant.

## 2. Artwork continuity across player states

- **Hand-off**: the mini-player publishes its decoded artwork for the current URL; the full
  player uses it immediately while its own (larger) request loads. Match URLs after
  normalizing size buckets so two sizes of the same cover count as the same image.
- **Hold during skips**: when skipping in the expanded player, keep the displayed track and
  decoded cover until the next cover (or mini-player preview) is ready. On first open, show
  metadata immediately. If the next cover fails or is missing, advance anyway (do not keep
  stale metadata).
- **Crossfade title and artist together** (one `AnimatedContent` keyed by track id), so text
  never belongs to a different track than the image.
- Pager hold (see `gestures-physics.md` section 5): after a swipe, the neighbour pane stays
  on top until the new artwork is decoded.

## 3. Track-change crossfades driven by audio

When playback crossfades between tracks, the visuals follow the *audio* progress:

- The artwork component draws current and next covers stacked; alpha of the next =
  `crossfadeProgress()`, alpha of the current = `1 - crossfadeProgress()`, read in the layer
  lambda (no recomposition per audio frame).
- The background uses a seekable transition with three modes:
  - **Seek**: during an audio crossfade, `seekTo(progress, nextUrl)` - the background
    dissolve is scrubbed by the audio.
  - **Animate**: a normal track change, `animateTo(newUrl)` with `tween(500, LinearEasing)`.
  - **Snap**: when the target is already displayed.
- Retain the prepared artwork bitmap for each crossfading layer so neither layer reloads
  mid-dissolve.

## 4. Background styles

All styles share one rule: **the background changes slower than the content**, so it feels
ambient, never like a flashing state.

| Style | Recipe |
|---|---|
| Solid | `surface` / player background color; colors animate with the theme. |
| Gradient | three stops from the artwork palette at 0, 0.5, 1 (`[c, c x 0.6, black]`), each stop color animated `tween(500)` on change, plus a 20 % black overlay for text contrast. |
| Animated gradient | same stops, the color assignment rotates: phase += elapsed x 0.00025 per ms (one color step every 4 s), stepped every 50 ms on the shared clock, only while visible; stops lerp between neighbouring colors. |
| Blurred artwork | artwork blurred with a 150 dp radius (180 dp behind lyrics), 30 % scrim (50 % while the blur is still being produced), crossfaded on change. Mini-player blur 60 dp. |
| Liquid | 3 copies of the artwork (256 px source), scaled to 1.3 x the largest side, saturated x 2.5, rotating at different speeds and directions (-360 deg / 130 s, +360 deg / 90 s, +360 deg / 70 s) around offset pivots, heavily blurred (GPU shader on recent Android, otherwise a 128 px stack blur radius 20), then a 50 % black scrim and a 5 % white veil; light theme adds a 60 % white wash and dark controls. Crossfade 1000 ms between artworks. Rotation time is stored globally so reopening continues where it stopped. Steps every 50 ms, only while playing, visible and started. |
| Full-screen artwork | the cover fills the top; below it a "continuation" (progressively blurred bleed) extends the image with fades and no uncovered band; backdrop blur 48 dp, bottom blur 24 dp; continuation buffers capped at 1080 px. |
| Expressive mini-player | solid `primaryContainer` container (no artwork background by design). |

Light theme specifics: Liquid uses a white wash and dark controls; video backdrops keep light
controls; lyrics use the same foreground polarity for their contrast scrims.

## 5. Blur: native, fallback, budgets

- Use native blur where it exists (Android API 31+ `RenderEffect`, iOS materials, CSS
  `filter: blur()`/`backdrop-filter`). Compose's blur modifier silently does nothing on
  Android <= 30: provide a fallback.
- Fallback: copy and **downsample to <= 128 px** on the longest side, blur pixels on a
  background thread, cache a few results (Metrolist: 4 entries keyed by source, generation and
  radius; concurrent requests share one computation), and fade the result in (200 ms) instead
  of popping. Never blur inside a draw callback.
- Bucket blur radii (a few discrete values) so caches hit.
- Desktop/software renderers: snapshot the blurred static backdrop once per (artwork, size,
  style) instead of re-blurring every repaint.
- Progressive (gradient) blur for edges: blur only above/below the area of interest (lyrics:
  everything outside the active line group), boundaries animate in 350 ms, only while
  enabled, visible and not manually scrolling.
- Fading edges: offscreen layer (`alpha = 0.99` forces it) + destination-in gradient mask at
  the top/bottom (`BlendMode.DstIn`), or the platform's mask image.

## 6. Palette extraction

**Theme seed from artwork** (drives the whole UI's dynamic color):
1. Request a fixed, small source (128 px decode, dedicated cache key, letterbox-free video
   thumbnail) so the sampled colors do not depend on which size happened to load first.
2. Sample up to 128 x 128 pixels; drop pixels with alpha < 50 %.
3. Count *exact* colors (no pre-quantization merging sparse accents into neutrals) and run
   Material's **Score** to pick a seed. No usable color (grayscale art) -> Google Blue
   `#4285F4` fallback, which maps to the Monochrome style in Dynamic mode.
4. Dynamic palette style from the seed chroma: < 24 -> Neutral, < 48 -> TonalSpot, else
   Vibrant.
5. Cancel the previous request on track change and **keep current colors until the new
   palette is ready**.

**Player gradient from artwork**:
1. Downsample to ~10 000 pixels; keep opaque pixels whose lightness is between 5 % and 95 %
   and that are not in the "skin" hue band 10-37 deg unless very saturated (> 0.82) - faces on
   covers otherwise produce muddy beige gradients.
2. Quantize (Celebi) to 8 colors.
3. Score each color: `population x (1.5 if S > 0.3 and V > 0.3 else 1) x (S + V)`.
4. If the best color is vibrant (S > 0.25 and 0.2 < V < 0.9) use it with saturation x 1.3;
   otherwise use the dominant color with saturation x 1.1. Clamp value to `V x 0.9` within
   [0.4, 0.85] so white text stays readable.
5. Gradient `[primary, primary x 0.6 (RGB), black]`; cache palettes per source (LRU 32).

Animated covers do not supply palette frames; sample the static cover.

## 7. Animating color schemes

- Interpolate *every* role of the scheme from the currently displayed scheme to the new one
  with one `defaultEffects` progress (see `transitions.md` section 11).
- The main window, player controls, dialogs and snackbars share **one animated scheme**, so
  they change color together.
- Reduce motion / duration scale 0: switch instantly.
- Validate the generated scheme before using it (`design-system.md`), and fall back to the
  default seed if illegible.

## 8. Text and controls over imagery

- Default foreground over artwork: white text; controls on a translucent container (white or
  black at 60 % depending on the foreground luminance).
- **Sample the image under the text**: for full-screen artwork, Metrolist samples the pixels
  under the title/artist bounds (and separately under the favorite icon), computes contrast
  against every sampled area, and picks the foreground; when no foreground works across the
  icon area it adds a local wash behind just that icon. Samples are tied to the artwork URL;
  missing artwork restores the normal foreground. Text gets no background fill.
- Animate foreground color changes with `spring()` while visible, `snap()` while hidden.
- Text shadows for boxless text over bright art: black 85 %, 2 px offset, 12 px blur (lyrics
  caption); badges: black 55 %, 1 dp offset, 6 dp blur.
- Blend modes: player action groups use **Screen** blending over non-solid dark backgrounds
  (they pick up the artwork's color) and normal SrcOver in light mode or over solid
  backgrounds; static full-screen artwork uses normal compositing so bright covers cannot wash
  out controls. Use alpha *modulation* (not a separate layer) on Screen-blended controls so
  they can still sample what is behind them.
- **Status bar icons** follow the player's foreground contrast while the player is visible;
  release the override when the player collapses, enters PiP or the activity pauses.
- Landscape: a horizontal contrast wash covers only the controls half on phones; on tablets
  or with the queue open, it fades in over the artwork too.

## 9. Video and animated covers

- Keep the static artwork (with its crop) until the first video frame is rendered, then
  crossfade (300 ms).
- Mini-player video crops to its artwork slot; expanded video fits its aspect ratio with the
  player background outside the frame and controls inside; full-screen video fits with
  letterboxing.
- Animated artwork runs only while visible; hidden players release frame work but keep
  playback; resume at the current position after backgrounding.

## 10. Visibility and battery

Every ambient element above is gated: lifecycle `STARTED/RESUMED`, window visible, not
covered by an overlay, player expanded where relevant, playback playing where the motion
represents playback (liquid rotation, cover spin, wave). Paused -> stop and keep phase.

## 11. Checklist

- [ ] No empty frame between two images; memory hits snap; network loads fade 220 ms.
- [ ] Title and artist crossfade together with the cover; next track held until ready.
- [ ] Background dissolves linearly (500 ms) or follows the audio crossfade.
- [ ] Ambient backgrounds slower than content, stepped at 20 fps, gated by visibility.
- [ ] Blur has a downsampled cached fallback; no blur in draw callbacks.
- [ ] Palette: fixed small source, exact counts + Score, skin-tone filter for gradients,
      keep old colors until ready, whole scheme animated together.
- [ ] Foreground over images chosen by sampling, with shadows/washes only where needed.
