# Timed and media-synced motion

Lyrics, karaoke, captions, beat-synced visuals, chapter markers: motion whose *timing is the
information*. Metrolist's lyrics engine is the reference implementation. The same techniques
apply to subtitles, transcripts, guided workouts, rhythm UIs and presentation timers.

## Contents

1. Two clocks: media time vs animation time
2. A smooth, monotonic media clock
3. Anticipation (look-ahead) budgets
4. Seeks, speed changes, pauses
5. Auto-scroll with a FLIP cascade
6. Depth of field: focus by distance
7. Word-level karaoke styles
8. Secondary vocals, gaps and translations
9. Manual scrolling and selection
10. Rendering cost
11. Checklist

---

## 1. Two clocks

- Decorative and UI motion runs on the **animation clock** and honours the user's duration
  scale.
- Synced motion runs on the **media clock**: an animation that says "this word is being
  sung" must take exactly as long as the word, whatever the animator scale. Metrolist wraps
  every lyrics animation in `withLyricsMotion { }`, which installs a fixed duration scale of 1
  (and, on Linux/macOS desktop, a frame clock paced to a 16 ms grid).
- Still respect *reduce motion* for decorative extras around synced content (shimmers, glows,
  confetti), and offer a "no animation" lyrics style.

## 2. A smooth, monotonic media clock

Players report position coarsely (often 4-10 Hz). Drawing directly from that jitters.

- Keep an **anchor** (last reported position + monotonic timestamp). Render position =
  `anchor + elapsed x playbackSpeed`, clamped to the duration.
- **Monotonic**: never render a smaller position than the last one unless a *discontinuity*
  (seek) is detected; small backward corrections from the player are swallowed.
- **Discontinuity tolerance**: a new sample that disagrees with the extrapolated position by
  more than the tolerance is a seek: reset the anchor *and* the monotonic floor. Use a larger
  tolerance while casting (network latency) and speed 1 for remote players.
- Do not interpolate while paused or buffering; just forward the reported value.
- Tick on a fixed grid (16 ms) aligned to a shared origin so all synced elements repaint in
  the same frames; tick only while visible.
- Positions are observable state: a paused line still redraws after a seek.

## 3. Anticipation budgets

Humans perceive a highlight as late if it starts exactly on the timestamp. Metrolist budgets:

| What | Lead |
|---|---|
| Line highlight look-ahead | 190 ms |
| Start auto-scroll before the next line | 350-500 ms (derived from the scroll duration) |
| Default suggested line offset | -660 ms (500 + 160 pre-center stagger lead) |
| Scroll animation duration cap | 450 ms (default derives 750 x 0.65, clamped 350-500, then capped) |
| Hold after a line ends before treating it as past | 1000 ms (800 ms for the last line) |
| Instrumental-gap indicator show delay | 300 ms |

Also respect per-song and global user offsets, and keep them consistent with tap-to-seek
(tapping a line must seek to the time the UI shows for it).

## 4. Seeks, speed changes, pauses

- Divide every synced duration by the playback speed (`tween(duration / speed)`).
- Treat a position jump > 250 ms as a seek: bump a "seek generation" so every word
  animation restarts *at its correct progress* (`snapTo(elapsed / span)` then animate the
  remaining time) instead of replaying from 0 or finishing late. Backward jumps > 80 ms and
  forward jumps > 1000 ms reset line timing state.
- First display (opening the lyrics mid-song): **snap** everything to the current state; do
  not animate the history.
- When a line stops being active before its wipe finished (scroll focus moved, or the next
  line started early), finish the remaining wipe in 250 ms linear instead of jumping.
- Pause: stop requesting frames; keep the current visual state.

## 5. Auto-scroll with a FLIP cascade

Instead of animating the scroll offset of the whole list, Metrolist scrolls the list
**instantly** to the new anchor and animates each line's *visual* offset back to zero (FLIP):

1. **First**: each line remembers its last top position.
2. **Last**: after the instant scroll/layout change, each line reads its new top.
3. **Invert**: apply `translationY = oldTop - newTop`.
4. **Play**: animate that offset to 0 with a custom spring curve, **delayed per line**.

Details that make it feel like Apple Music:
- **Stagger**: lines after the reference line start `steps x delayIncrement` later, where
  `delayIncrement = 10 % of the scroll duration` (~45 ms) and steps are capped at 12 (6 when
  the scroll came from a seek). Lines before the reference move without delay when scrolling
  down (and vice versa), so the active line leads and the rest cascade behind it.
- **Spring curve with a fixed peak time**: the offset follows the easing
  cubic-bezier(0.41, 0, 0.12, 0.99) up to the overshoot peak at `durationMs`, then settles back
  with a half-cosine over 1.5 x that duration. The overshoot amount comes from a damped
  spring with ζ = 0.78 by default, **0.85 when lines are close together and 0.73 when there is
  a wide gap** (more breathing room = more bounce). Curves are cached per
  (duration rounded to 10 ms, ζ rounded to 0.02).
- **Additive layers**: if a new shift starts while an old one is still running, it is added as
  another layer (sum of `offset x (1 - progress)` of all layers). Nothing is cancelled, so
  rapid line changes never jump.
- Ignore shifts smaller than 0.5 px.
- Lines that change height (background vocals appearing) report the delta so lines below
  receive a FLIP shift instead of jumping.
- Anchor the active line at 50 % of the viewport height.
- Programmatic "jump to current" uses a real smooth scroll: 500 ms with the same
  (0.41, 0, 0.12, 0.99) easing, and suppresses FLIP for its duration + 250 ms.

## 6. Depth of field: focus by distance

Every line has a target "look" and moves toward it on one clock (`FastOutSlowIn`), starting
from the currently interpolated look (interruptible):

| Distance from active line | Scale (synced lyrics) | Alpha |
|---|---:|---:|
| 0 (active) | 1.00 | 1.00 |
| 1 | 0.97 | 0.55 |
| 2-3 | 0.93 | 0.55 |
| 4 | 0.90 | 0.55 |
| >= 5 | 0.85 | 0.55 |
| unsynced lyrics (any inactive) | 0.92 | 0.55 |

- Unlit alpha 0.55 keeps lines readable over artwork (0.2 when using additive "plus lighter"
  blending). Translations: 0.5 when active, otherwise unlit.
- Alpha duration 750 ms + the line's stagger delay; scale 800 ms + 2 x stagger; secondary
  line visibility 250 ms.
- Scale pivot on the text alignment edge (start, center or end) so lines shrink toward their
  own alignment.
- Disable the scale while manual scrolling, selecting, or when auto-scroll is off (everything
  at 1.0).
- Progressive blur (optional, native blur only): blur grows with distance outside the active
  group up to 8 dp; its boundaries animate in 350 ms.

## 7. Word-level karaoke styles

Metrolist offers several styles; pick one per product and keep it consistent.

**Wipe (shared by all styles)**
- A horizontal gradient band crosses each syllable: lit color 0-10 %, transition 10-90 %,
  unlit 90-100 % of the band, band width ~1 x font size.
- Band position = linear interpolation between the syllable's start and end x, by
  `(position - start) / (end - start)`. Minimum animation duration per word 100 ms.
- Joining scripts (Arabic etc.) are wiped as whole clusters with masks so letters keep their
  joins; RTL lines wipe right to left.
- Past text: lit brush; future text: unlit brush; only the active cluster draws a gradient.

**"Apple" style (subtle lift + emphasis on long words)**
- Each syllable rises by 5 % of the font size when it starts (`tween(1000, FastOutSlowIn)`)
  and settles back when the line ends.
- Words longer than 1 s are "heavy": their letters get an emphasis that is staggered per
  letter (`delay = min(wordDuration / letters x 0.4, 0.4 s)` per index), lifting by 0.05 em,
  scaling by up to +10 %, and glowing. Lift/pulse follow a critically damped step response
  `1 - (1 + wt) e^-wt` with response time `min(3 s, wordDuration)`; pulse = rise x (1 - fall
  after the hold). Glow opacity envelope: 0 -> 0.8 (0-15 %), -> 1 (15-30 %), -> 0.3
  (30-60 %), -> 0 (60-100 %); max glow 0.45 x clamp((duration - 1 s) / 0.5 s).
- Releasing an emphasized glyph early uses smoothstep `t^2 (3 - 2t)` over <= 500 ms.
- Precompute each cluster's curves into a 61-sample table and interpolate at draw time.

**"Braccato" style (letter swipes, wave and wobble)**
- Letters light with an overlapping swipe (swipe duration 1.6 x the syllable duration, lead
  10 %), a vertical wave (900 ms, crest at 40 %, peak -0.05 em, settle -0.02 em, emphasis scale
  1.11 for words > 1.5 s), and a small whole-word wobble (1000 ms, translate 0.05 em,
  scaleX 1.025) for words of <= 20 characters; glow lasts max(1.2 x duration, 1200 ms).
  Uses CSS-like curves: ease (0.25, 0.1, 0.25, 1), ease-in-out (0.42, 0, 0.58, 1), ease-out
  (0, 0, 0.58, 1). Fade in 330 ms, fade out 500 ms.

**"Expressive" / "Simple" / "None"**
- Expressive: letters lit in the theme's expressive accent color (lit/unlit accent tones),
  with per-letter wobble and crescendo scaling (scaleX up to +2.5 %, scaleY up to +1.5 %
  for the wobble, plus a small nudge on attack) and an accent-tinted glow mask (blur
  ~0.1 x font size). When the line ends, the accent drains back to the normal line color in
  500 ms instead of switching off.
- Simple: whole-line color lerp toward the accent while the line is active
  (`spring(1, 200)`), past lines to the past color (`spring(1, 400)`).
- None: static text, still scrolls and highlights by line.

## 8. Secondary vocals, gaps and translations

- **Background vocals** appear under (or above) the main line: scale 0.8 -> 1 (spring-shaped
  easing), alpha in 300-450 ms LinearOutSlowIn, out 260-360 ms FastOutSlowIn; pivot on the
  alignment edge, attached to the main line's top or bottom; their height change is reported
  for FLIP.
- **Instrumental gaps**: dots appear after 300 ms, fade in 200 ms (ease); when the gap ends
  they pop (scale 1 -> 1.2 at 35 % -> 0 over 800 ms), fade out after 500 ms, and the space
  collapses at 850 ms.
- **Pending AI translation**: a highlight band (45 % of the width, 18 % alpha) sweeps across
  the text every 2.4 s (linear), drawn with `SrcAtop` on an offscreen layer so it only tints
  the glyphs; off when reduce motion, duration scale 0, invisible, or lyrics style is None.

## 9. Manual scrolling and selection

- When the user scrolls the lyrics, stop auto-scroll and all FLIP shifts; items appearing
  during manual scrolling fade in 250 ms (otherwise wait 100 ms and fade 200 ms).
- Resume auto-scroll after the user is done (button or timeout), with a smooth programmatic
  scroll.
- Selection mode (to share lines) disables scale/blur so selected text is legible.

## 10. Rendering cost

- Draw words in a single canvas per line; do not compose one element per letter.
- Cache glyph masks (padded) with the line layout; cache wipe gradients by (colors, band
  width) and *translate* them instead of rebuilding per frame.
- Use derived state with structural equality for "is this line active" so recomposition
  happens only on changes, and pass position as a lambda read during draw.
- Request wall-clock frames only while playing and visible; animation visibility is
  separate from playback ownership (hiding lyrics never touches the player).
- Disable font ligatures in lyrics so per-letter effects do not merge glyphs.

## 11. Checklist

- [ ] Synced motion runs on the media clock with duration scale fixed at 1.
- [ ] Position is interpolated, monotonic, discontinuity-aware, ticked on a grid, visible-only.
- [ ] Highlights and scrolls anticipate (190 ms / 350-500 ms).
- [ ] Seeks restart animations at the right progress; durations divided by speed.
- [ ] Auto-scroll uses FLIP with a capped stagger and additive layers.
- [ ] Inactive lines scale/fade by distance; manual scroll/selection disable it.
- [ ] Decorative extras respect reduce motion.
