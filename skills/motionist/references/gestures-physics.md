# Gestures and physics

How Metrolist turns touches into motion: the player bottom sheet, the cover pager, swipe to
skip, swipe to delete, drag to reorder, double-tap seek, nested scrolling and semantic
haptics. All thresholds are in `motion-tokens.md` section 9.

## Contents

1. Anatomy of a good gesture
2. Velocity tracking
3. The player bottom sheet (mini-player <-> full player)
4. Sheet visuals derived from progress
5. Cover pager (swipe between tracks)
6. Swipe-to-skip card (mini-player)
7. Swipe to dismiss a row
8. Drag to reorder
9. Double-tap to seek with feedback
10. Nested scrolling and scroll-driven chrome
11. Semantic haptics
12. Accessibility and RTL for gestures
13. Checklist

---

## 1. Anatomy of a good gesture

1. **Down**: record the pointer, reset the velocity tracker, capture context that must not
   change during the gesture (e.g. the queue entry being swiped). Decide early if the gesture
   is allowed at all (collapsed sheet: only from the header strip; ignore downs inside the
   system gesture inset at the bottom of the screen).
2. **Touch slop and direction lock**: wait for the platform touch slop; lock the axis on the
   first movement (`abs(dy) > abs(dx)` -> vertical). Do not consume events in the other axis
   so a horizontal carousel inside a vertical sheet keeps working.
3. **Tracking**: follow the finger 1:1. No easing, no animation, no coroutine per event:
   write the offset to state directly (or `snapTo`) and apply it in a layer transform. Clamp
   in directions where there is nothing to reveal (no previous track -> cannot drag right).
4. **Release**: add the final up event to the velocity tracker (it lets the tracker discard
   movement before a stationary hold), compute velocity, then decide:
   `if (|v| >= flingThreshold) direction = sign(v) else direction = offset beyond distanceThreshold`.
5. **Settle**: animate to the chosen anchor with a spring, passing the release velocity
   (clamped). Commit side effects (skip track, delete row) at the right moment: after the
   settle for visual continuity, or at release when the action must be immediate.
6. **Cancel** (pointer cancelled, gesture stolen): animate back to the resting anchor from the
   current offset.
7. **Cleanup in `finally`**: reset dragging flags, release holds, snap to rest under a
   non-cancellable context if the gesture scope dies.

## 2. Velocity tracking

- Use the platform tracker (`VelocityTracker`, `UIPanGestureRecognizer.velocity`,
  `DragEndDetails.velocity`, Gesture Handler `velocityX/Y`, Pointer Events + your own
  least-squares tracker on the web).
- Velocity is in px/s. Thresholds in dp should be converted with density; Metrolist's
  velocity thresholds (250, 500 px/s) are raw pixels, which makes flings slightly easier on
  dense screens - acceptable, but be consistent across the app.
- Clamp velocity passed to a settle spring (Metrolist: +-1.5 x pane width per second) so a
  violent flick does not overshoot past the target.

## 3. The player bottom sheet

States: **dismissed** (nothing playing), **collapsed** (mini-player strip), **expanded**
(full player). The value is a single `Animatable<Dp>` = visible height, bounded by
[dismissed, expanded].

- **Drag**: `animatable.snapTo(value - delta.toDp())` for each pointer delta. When collapsed,
  only a drag starting inside the collapsed header height can expand the sheet.
- **Release**: velocity (px/s, upward positive):
  - `v > 250` -> expand.
  - `v < -250` -> collapse, or dismiss if already below the collapsed height and dismissal is
    allowed.
  - otherwise by position: below the midpoint between dismissed and collapsed -> dismiss (or
    collapse when not dismissible); below the midpoint between collapsed and expanded ->
    collapse; else expand.
- **Settle** with `defaultSpatial` (0.8 / 380). Tapping the collapsed strip expands with the
  same spring. Back collapses with the same spring.
- **Remember the target anchor** separately from the value and persist it across
  configuration changes; restore at the saved anchor without animating.
- **Window resize mid-motion**: map the value proportionally into the new bounds (by progress
  between the same two anchors), snap there, and continue the spring with the old velocity
  toward the new anchor. Never restart from a bound.
- **Accept input on the expanded content** only when the sheet is settled expanded or being
  dragged (prevents taps on controls while the sheet flies).
- **Focus and keyboard**: clear focus and hide the IME when a vertical drag starts and when
  the sheet expands.
- **Mini-player bound changes** (e.g. nav bar appears) re-collapse with the chrome spring
  (0.9 / 700) if the sheet is not expanded.

## 4. Sheet visuals derived from progress

`progress = (value - collapsed) / (expanded - collapsed)`, clamped 0..1 where used. Everything
below reads `progress` inside layer/draw lambdas.

| Property | Mapping |
|---|---|
| Container bounds (morph mode) | `lerp(miniPlayerRect, fullScreenRect, progress)` |
| Container corner radius | `miniRadius * (1 - progress)`; 0 once settled expanded |
| Expressive squircle smoothing | `60% * (1 - progress / 0.2)` for progress < 0.2, then plain rounded rect |
| Container color | `lerp(miniPlayerColor, surfaceContainer, progress)` |
| Container shadow | `elevation * (1 - 2 * min(progress, 0.5))` (gone at half way) |
| Mini-player border | alpha `1 - progress` |
| Collapsed content alpha (morph) | effects curve sampled at `1 - 2p` (fades out over 0..0.5) |
| Expanded content alpha (morph) | effects curve sampled at `2p - 1` (fades in over 0.5..1) |
| Collapsed content alpha (classic sheet) | `1 - 4p` (gone by 25 %) |
| Expanded content alpha (classic sheet) | `(p - 0.15) * 4` (appears 15 %..40 %) |
| Background scrim (classic sheet) | `1.4 * sqrt(max(p, 0.1) - 0.1)` (fast rise, then gentle) |
| Background (morph mode) | alpha = progress |
| Translation | `translationY = (expanded - value)` in px |

"Effects curve sampled at a phase" means: evaluate the `fastEffects` spring as a
`TargetBasedAnimation` at `phase * durationNanos`. This reuses the motion scheme's own
perceptual curve as an easing for a gesture-driven value, so a scrubbed fade feels identical
to a time-driven one.

Rendering rules that make this cheap:
- Do not *place* a layer whose alpha is 0 (skip it in the layout's placement block); hide it
  from focus and accessibility at the same time.
- Use offscreen compositing for the fading content only while `0 < progress < 1`
  (group opacity must be correct mid-fade), automatic compositing otherwise.
- Draw the container outline once and clip the layer to the same outline; memoize the
  outline per (bounds, style, progress) so the clip and the drawing share one path per frame.
- When the sheet is settled expanded, switch the radius to 0 (no clipping cost).
- Publish the mini-player's decoded artwork to the expanded player (artwork hand-off) so the
  full player never shows an empty cover during expansion.

## 5. Cover pager (swipe between tracks)

Neighbouring covers sit left and right of the current one with a **32 dp gap**, already
loaded (alpha 0 at rest) so they appear instantly when a drag starts.

- **Drag**: horizontal slop, then 1:1 offset, clamped to `+-(paneWidth + gap)` and to 0 on a
  side without a neighbour (no rubber band where there is nothing).
- **Release**:
  `isFling = |vx| >= 500 px/s`;
  `threshold = (paneWidth + gap) * (0.42 - 0.0024 * sensitivity)` (sensitivity 0..100);
  commit toward the fling direction, or toward the side whose threshold was passed.
- **Settle**: `spring(dampingRatio = 1, stiffness = 1500)` to `+-(paneWidth + gap)` with the
  release velocity clamped to `[0, 1.5 * paneWidth]` in the commit direction. Then trigger
  "next/previous", snap the offset back to 0 **while keeping the neighbour pane drawn on top
  in the center** ("hold") until the new track's artwork is ready (timeout 5 s).
- **Freeze** neighbour URLs during the settle so a queue update cannot swap the pane being
  animated.
- **Never skip twice**: if playback already changed during the drag, snap home instead of
  navigating; block a new navigation until playback confirms the requested entry.
- **Generations**: each new gesture increments a generation and cancels the previous settle;
  only the current generation may clear the hold/freeze state.
- **No-artwork neighbour**: still navigate, then spring back to 0 (the pane just recenters).
- **RTL**: left/right panes and callbacks are mirrored.
- **Disabled** on TV and while a screen reader's touch exploration is on (swipes conflict with
  exploration); buttons remain.

## 6. Swipe-to-skip card (mini-player)

- Horizontal drag moves the whole card 1:1 (`translationX`), only in allowed directions; a
  drag back toward center is always allowed.
- Threshold: `100 dp * (173 - sensitivity) / 100` (sensitivity 73 -> exactly 100 dp).
- Past the threshold on release: CONFIRM haptic and skip; then animate the offset back to 0.
- Return animation: `spring(NoBouncy, StiffnessLow)` = (1.0 / 200) for the standard card;
  the Expressive style uses `spring(MediumBouncy, StiffnessLow)` = (0.5 / 200) for a playful
  overshoot. A new drag cancels the return job and starts from the current offset.
- Press feedback on the card: scale 0.98 with `defaultSpatial`, no ripple.

## 7. Swipe to dismiss a row

Material `SwipeToDismissBox` with its positional threshold, plus emphasis:

- Background `errorContainer` at 50 % alpha while dragging, 100 % once the target flips to
  "dismiss" (`defaultEffects`).
- Delete icon tint `onErrorContainer` 70 % -> 100 %, scale 0.9 -> 1.2 at threshold
  (`defaultSpatial`), aligned to the side the row is moving away from.
- DRAG_SNAP haptic exactly when the threshold is crossed (not on release).
- Disable swipe while a multi-selection or a reorder drag is active, and for rows that cannot
  be removed.

## 8. Drag to reorder

- Start the drag from a handle (or long press); DRAG_START haptic on pick-up.
- DRAG_SNAP haptic each time the dragged item swaps slot.
- Keep the viewport anchored while keys move: re-request the current first visible index
  and offset before applying the move, otherwise the list jumps.
- Apply moves locally and **commit** the new order once, when the drag ends.
- Keep the drag handle composed while the committed move awaits the backend, so the row
  does not shift.
- Provide non-drag alternatives: Move up / down / to top / to bottom actions (menu, keyboard,
  TV remote).

## 9. Double-tap to seek with feedback

- Double tap on the left half seeks back, right half forward, by a step (e.g. 10 s).
- Progressive mode: double taps within 1 s of the previous one add one step each
  (x2, x3...).
- Feedback badge (96 dp) centered on the artwork: `scaleIn(0.7) + fadeIn` /
  `scaleOut(0.9) + fadeOut` on `defaultSpatial`/`defaultEffects`. Each new seek increments a
  nonce; the arrow snaps 12 dp toward the seek direction and springs back to 0
  (`defaultSpatial`), so repeated taps "kick" the arrow. Text has a soft shadow
  (black 55 %, 1 dp offset, 6 dp blur); a blurred shadow icon is added only where native blur
  exists. Expose the result as a polite live region ("Forward 10 seconds").

## 10. Nested scrolling and scroll-driven chrome

**Sheet + inner list** ("pre-up, post-down"):
- Pre-scroll, upward, sheet not fully expanded -> the sheet consumes the delta (expands).
- Post-scroll, downward, the list reached its top -> the sheet consumes the remainder
  (collapses), so pulling down at the top of the list drags the sheet.
- Pre-fling: if the sheet was being dragged, decide the anchor with the fling velocity and
  consume it; post-fling returns zero (deciding twice can reverse the animation).

**Collapsing top app bar**: one title whose position and typography follow
`collapsedFraction` directly (reversible by construction); dragging the bar itself also
scrolls it, and the drag end hands its velocity to the bar's fling behavior.

**Extended FAB**: collapse the label after 48 dp of continuous downward scroll, expand after
48 dp upward, always expanded at the top, hidden near the end of the list while scrolling
down. Direction changes reset the accumulated distance (hysteresis).

## 11. Semantic haptics

Define haptics by meaning once and map them per platform. Gate everything behind one user
setting.

| Event | When | Android (`HapticFeedbackConstantsCompat`) | iOS | Flutter |
|---|---|---|---|---|
| PRESS | primary buttons, transport controls, menu rows | VIRTUAL_KEY | light impact | `selectionClick` / `lightImpact` |
| TOGGLE_ON / TOGGLE_OFF | like, switches, toggles | TOGGLE_ON / TOGGLE_OFF | medium / light impact | `mediumImpact` / `lightImpact` |
| CONFIRM | committed swipe-to-skip, success | CONFIRM | success notification | `mediumImpact` |
| REJECT | invalid action, failure | REJECT | error notification | `heavyImpact` |
| DRAG_START | reorder pick-up | DRAG_START | medium impact | `mediumImpact` |
| DRAG_SNAP | threshold crossed, slot swapped | GESTURE_THRESHOLD_ACTIVATE | selection changed | `selectionClick` |
| SEGMENT_TICK | slider detent crossed | SEGMENT_TICK | selection changed | `selectionClick` |
| LONG_PRESS | context menu | LONG_PRESS | medium impact | `heavyImpact` |

Rules:
- Fire threshold haptics when the decision *changes*, not continuously.
- Slider detents: compute `round((value - start) / length * (steps + 1))` and tick only
  when it changes from the previous detent.
- Route the platform `LocalHapticFeedback` through the same semantic layer so Material
  components (which call it internally) respect the user's switch.
- No haptics for scrolling, for decorative animation, or on every frame of a drag.

## 12. Accessibility and RTL for gestures

- Every gesture has an equivalent control (skip buttons, menu actions, move up/down,
  seek buttons). Swipe gestures are disabled while touch exploration is on.
- Mirror horizontal gestures and their meaning in RTL.
- Tap targets that also accept double taps must still expose a single, labeled click action
  for accessibility services (`onClick(label)` semantics, Enter/Space/D-pad center keys).
- Respect the system gesture insets; never start sheet drags in the home-indicator area.

## 13. Checklist

- [ ] Direction lock after slop; other axis not consumed.
- [ ] 1:1 tracking with layer transforms; clamped where nothing can be revealed.
- [ ] Release: velocity first, then distance; velocity handed to the settle (clamped).
- [ ] Cancel animates back from the current offset; cleanup in `finally`.
- [ ] Holds and freezes prevent flashes while the next content loads; generation-guarded.
- [ ] Haptics semantic, on decision changes, globally switchable.
- [ ] Non-gesture alternatives and RTL mirroring exist.
