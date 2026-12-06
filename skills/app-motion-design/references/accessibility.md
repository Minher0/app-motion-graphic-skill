# Accessibility and motion preferences

Motion and design that work for everyone: people who get motion sick, use screen readers,
keyboards, D-pads or switch access, need large text or higher contrast, or read right to left.

## Contents

1. Functional vs decorative motion
2. Reading the user's motion preference on every platform
3. What to do when motion is reduced
4. Input guards and focus management
5. Focus rings, keyboard, D-pad and TV
6. Screen readers: semantics for animated UI
7. Gestures need alternatives
8. Contrast and color
9. Text size, targets and density
10. RTL
11. Haptics
12. Test matrix

---

## 1. Functional vs decorative motion

- **Functional** motion explains a change (where a page came from, that a sheet can be
  dragged, that an item was deleted). Under reduced motion, replace it with an instant change
  or a short crossfade - keep the information, drop the movement.
- **Decorative** motion (spinning cover, liquid background, shimmer, confetti, marquee,
  animated gradient) carries no information. Under reduced motion, stop it entirely.
- **Synced** motion (lyrics highlight, progress) is information on the media timeline; keep
  it running on the media clock but avoid large spatial effects (offer a "no animation"
  lyrics style, disable scale/blur extras).

## 2. Reading the user's motion preference

| Platform | Signal | Notes |
|---|---|---|
| Android (Compose) | `coroutineContext[MotionDurationScale]?.scaleFactor` (0 when "Remove animations"/duration scale off) | Compose springs/tweens already honour it; check it for loops and custom clocks: `rememberCoroutineScope().coroutineContext[MotionDurationScale]?.scaleFactor ?: 1f` |
| Android (Views) | `Settings.Global.ANIMATOR_DURATION_SCALE`, `ValueAnimator.areAnimatorsEnabled()` | |
| iOS / iPadOS | `UIAccessibility.isReduceMotionEnabled` + `reduceMotionStatusDidChangeNotification`; SwiftUI `@Environment(\.accessibilityReduceMotion)` | Observe live changes (Metrolist registers an observer and updates state) |
| macOS | `NSWorkspace.shared.accessibilityDisplayShouldReduceMotion` | |
| Web | `@media (prefers-reduced-motion: reduce)`, `matchMedia(...).addEventListener('change')` | Also `prefers-reduced-transparency`, `prefers-contrast` |
| Flutter | `MediaQuery.disableAnimationsOf(context)`, `MediaQuery.accessibleNavigationOf(context)` | |
| React Native | `AccessibilityInfo.isReduceMotionEnabled()` + listener; Reanimated `useReducedMotion()`, `ReduceMotion.System` | |

Compute a single `motionEnabled` (or `reducedMotion`) value once at the theme level and pass it
down, as Metrolist does with `rememberNavigationMotion().enabled`.

## 3. What to do when motion is reduced

- Page and popup transitions: `None` (Compose `EnterTransition.None`), or a <= 150 ms
  crossfade on platforms where an instant swap is disorienting.
- Shared elements: skip them (just show the destination), keep the clip radius.
- Shape morphs, cookie rotation, color-scheme interpolation: snap.
- Decorative loops: do not start; release clocks.
- Celebrations (confetti) and shimmers: do not run.
- Springs with overshoot: use the effects (critically damped) variant or snap.
- Keep: state colors (instant), focus rings, haptics (they are not visual motion), progress
  updates, synced highlights without spatial flourish.

## 4. Input guards and focus management

- Content that is entering or leaving consumes pointer and key events and clears its
  semantics until its transition settles (`transitions.md` section 5). This also prevents
  screen readers from landing on a page that is disappearing.
- Hide off-screen or alpha-0 layers from focus traversal and accessibility (the collapsed
  mini-player while the full player is open, the expanded content while collapsed).
- After a transition, **restore or move focus one frame later** (wait a frame, then request
  focus) - requesting during the transition targets nodes that are not attached yet.
  Examples: return focus to the play button after closing the lyrics offset editor; focus the
  queue when its sheet settles on TV and give it back to the player when it collapses;
  return focus to the search button when the search field closes.
- Clear focus and hide the keyboard when a sheet starts being dragged or expands.
- Group focus inside sheets and dialogs (`focusGroup`, focus restorers) so D-pad navigation
  stays inside the active surface.

## 5. Focus rings, keyboard, D-pad and TV

- Draw a **dual-stroke focus ring** only in keyboard input mode: an outer contrast stroke
  (border + 2 dp, `onPrimary` or `primary` whichever contrasts more with the ring color)
  and an inner `primary` stroke (>= 3 dp), both **inset inside the bounds** so scrolling
  containers cannot clip them. Use the element's own shape.
- Provide it once as the app's default indication (so every clickable gets it) and keep the
  ring color in an updated state so it does not restart while the theme animates.
- TV: focused items may scale (e.g. 1.08) with a higher z-index, are brought into view
  automatically, and show the ring; pressed state adds an 18 % primary overlay.
- Keyboard shortcuts for gestures: Enter/Space/D-pad center activates; arrows move;
  dedicated keys for seek/skip where relevant.
- Mouse/trackpad: right-click opens context menus at the cursor; hand cursor on clickable
  non-button elements; horizontal scrolling with Shift+wheel on carousels.

## 6. Screen readers: semantics for animated UI

- **State, not animation**: expose `stateDescription` ("Playing", "Paused", "Update
  available") on elements whose look encodes state (current row, play button shape).
- **Live regions (polite)** for transient feedback: seek badge text ("Forward 10 seconds"),
  "Loading" placeholders, "No lyrics" messages, snackbars.
- Decorative images and repeated icons: `contentDescription = null`; merge descendants on
  composite rows so one swipe reads one item.
- Roles: `Role.Button` on custom tappables, `Role.Tab` on navigation items, `Role.Switch`
  on toggle rows; `heading()` on screen titles (the collapsing title keeps its heading role).
- When a FAB collapses to an icon, move its label into the icon's description.
- Pull-to-refresh indicators at rest are hidden from accessibility.
- Animated counters/labels should announce the final value only.

## 7. Gestures need alternatives

- Swipe to skip -> previous/next buttons; drag to reorder -> move up/down/top/bottom
  actions; swipe to delete -> menu action; double-tap seek -> seek buttons and a labeled
  single tap action.
- Disable conflicting swipe gestures while touch exploration is on.
- Expose custom accessibility actions for gesture-only affordances where possible.

## 8. Contrast and color

- Text >= 4.5:1 (target) with a hard floor of 4.0:1 for generated palettes; non-text
  controls and focus indicators >= 3:1 (floor 2.5:1). Metrolist validates every generated
  scheme (`onSurface/surface`, `onBackground/background`, `onPrimary/primary`,
  `onPrimaryContainer/primaryContainer`, `onSecondaryContainer/secondaryContainer`,
  `onSurfaceVariant/surface`, `primary/surface`, `onSurface/surfaceContainerHighest`) and
  falls back to the default seed when it fails.
- Over images, sample the pixels behind the text (`media-ambient.md` section 8).
- Never rely on color alone for state: pair with shape (pill/cookie), icon fill or text.
- Disabled content: 38 % alpha of `onSurface`.
- Support a high-contrast setting by feeding the contrast level into scheme generation.

## 9. Text size, targets and density

- Minimum touch target 48 x 48 dp, even for 24 dp icons.
- Derive heights that contain text from the current font scale (Metrolist computes the
  modern mini-player height from `16.sp + 14.sp + paddings`, at least 66 dp).
- Reserve line height for text that swaps (two lines for lyric captions) so large fonts do
  not cause jumps; ellipsize single-line labels before and after a marquee.
- Grid captions reserve a safe space (8 dp) so tall scripts (Arabic, Thai) and descenders
  are not clipped.
- If the UI scales density for small or large windows, compensate `fontScale` so the user's
  text-size choice is preserved.

## 10. RTL

- Mirror horizontal gestures (swipe right = previous in LTR, next in RTL), pager neighbours,
  slide directions, progress bars and directional icons (auto-mirrored arrows).
- Wipes and karaoke highlights run right-to-left for RTL text; mixed-direction lines are
  handled per run.
- Ellipsis and marquee direction follow the text direction.

## 11. Haptics

- One global switch; route platform-internal haptics (Material components) through it.
- Never use haptics as the only feedback.

## 12. Test matrix

| Scenario | Expectation |
|---|---|
| Animator duration scale 0 / Reduce motion on | instant transitions, no loops, app fully usable |
| Animator scale 10x (Android dev option) or slow animations (iOS simulator) | no logic depends on animation end timing; interrupts are smooth |
| TalkBack / VoiceOver | every control labeled; states announced; no focus on leaving pages; swipes disabled |
| Keyboard only / D-pad / TV remote | every action reachable; ring visible; focus restored after sheets and dialogs |
| Font scale 200 % | no clipped text, no overlapping controls, sheets still draggable |
| RTL locale | gestures and visuals mirrored |
| High contrast / light and dark | all text over images readable |
