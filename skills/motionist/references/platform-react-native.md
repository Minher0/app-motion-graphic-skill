# Platform: React Native (Reanimated, Gesture Handler)

Reanimated runs animations on the UI thread with real springs and velocity, which is exactly
what the Metrolist model needs. Gesture Handler provides 1:1 tracking and release velocity.

## Contents

1. Tokens
2. Reduced motion
3. Navigation transitions
4. Draggable sheet with progress-derived styles
5. Pager / swipe to skip
6. Press feedback and connected controls
7. Content swaps, layout animations, lists
8. Loops and visibility
9. Haptics
10. Color and theming
11. TV and keyboard focus

---

## 1. Tokens

```ts
import { WithSpringConfig, ReduceMotion } from 'react-native-reanimated';

const s = (stiffness: number, ratio: number): WithSpringConfig => ({
  mass: 1, stiffness, damping: 2 * ratio * Math.sqrt(stiffness), reduceMotion: ReduceMotion.System,
});

export const Motion = {
  fastSpatial: s(800, 0.6),        // damping 33.94
  defaultSpatial: s(380, 0.8),     // 31.19
  slowSpatial: s(200, 0.8),        // 22.63
  fastEffects: s(3800, 1),         // 123.29
  defaultEffects: s(1600, 1),      // 80
  slowEffects: s(800, 1),          // 56.57
  chrome: s(700, 0.9),             // 47.62
  controlSquish: s(500, 0.6),      // 26.83
  pagerSettle: s(1500, 1),         // 77.46
};
```

## 2. Reduced motion

`ReduceMotion.System` in each config makes Reanimated jump to the end when the OS setting is
on. For JS decisions (skip loops, skip shared transitions) use `useReducedMotion()`.

## 3. Navigation transitions

- Native stack: keep platform transitions (they include predictive back on Android and the
  interactive swipe on iOS); use `animation: 'fade'` for modal-like routes.
- JS stack (`@react-navigation/stack`) scale-fade:

```ts
const scaleFade = ({ current, next }) => ({
  cardStyle: {
    opacity: current.progress,
    transform: [{ scale: current.progress.interpolate({ inputRange: [0, 1], outputRange: [0.96, 1] }) },
                { scale: next ? next.progress.interpolate({ inputRange: [0, 1], outputRange: [1, 0.96] }) : 1 }],
  },
});
// transitionSpec: { open: { animation: 'spring', config: { stiffness: 800, damping: 33.94, mass: 1 } }, close: same }
```

- Shared elements: Reanimated `sharedTransitionTag` (experimental) with a spring transition
  on `defaultSpatial`; tag = `cover-${id}-${token}`.

## 4. Draggable sheet with progress-derived styles

```tsx
const y = useSharedValue(collapsedY); const start = useSharedValue(0);
const pan = Gesture.Pan()
  .activeOffsetY([-8, 8]).failOffsetX([-12, 12])                  // direction lock
  .onBegin(() => { start.value = y.value; })
  .onUpdate(e => { y.value = clamp(start.value + e.translationY, expandedY, dismissedY); })   // 1:1
  .onEnd(e => {
    const v = -e.velocityY;                                         // up positive
    const target = v > 250 ? expandedY : v < -250 ? collapsedY
      : (y.value < (collapsedY + expandedY) / 2 ? expandedY : collapsedY);
    y.value = withSpring(target, { ...Motion.defaultSpatial, velocity: e.velocityY });
  });

const progress = useDerivedValue(() => interpolate(y.value, [collapsedY, expandedY], [0, 1], Extrapolation.CLAMP));
const sheetStyle = useAnimatedStyle(() => ({
  transform: [{ translateY: y.value }],
  borderTopLeftRadius: 16 * (1 - progress.value), borderTopRightRadius: 16 * (1 - progress.value),
  backgroundColor: interpolateColor(progress.value, [0, 1], [miniColor, surfaceContainer]),
}));
const collapsedStyle = useAnimatedStyle(() => ({ opacity: interpolate(progress.value, [0, 0.5], [1, 0], Extrapolation.CLAMP) }));
const expandedStyle  = useAnimatedStyle(() => ({ opacity: interpolate(progress.value, [0.5, 1], [0, 1], Extrapolation.CLAMP) }));
```

Android back while expanded: `BackHandler` collapses with the same spring.

## 5. Pager / swipe to skip

- Pan on `translateX`, commit if `Math.abs(velocityX) >= 500` or distance > width x
  (0.42 - 0.0024 x sensitivity); settle with `withSpring(target, { ...Motion.pagerSettle,
  velocity: clampedVx })`; on completion (`runOnJS(next)()`), reset translateX without
  animation while the next cover stays visible until loaded (`Image.prefetch`).
- Mini-player swipe-to-skip: threshold 100 dp x (173 - sensitivity) / 100, CONFIRM haptic,
  return with `s(200, 1)` (or `s(200, 0.5)` for a playful variant).

## 6. Press feedback and connected controls

```tsx
const pressed = useSharedValue(0);
const style = useAnimatedStyle(() => ({ transform: [{ scale: withSpring(pressed.value ? 0.98 : 1, Motion.defaultSpatial) }] }));
<Pressable onPressIn={() => (pressed.value = 1)} onPressOut={() => (pressed.value = 0)}>
  <Animated.View style={style}>{children}</Animated.View>
</Pressable>
```

Shape morph: animate `borderRadius` (28 -> 12 while pressed) with `Motion.fastSpatial`.
Transport row: animate three `flex` values (0.6/1.9/0.6; pressed variants) with
`Motion.controlSquish` in `useAnimatedStyle`; play radius 20 playing / height/2 paused.

## 7. Content swaps, layout animations, lists

```tsx
<Animated.View key={track.id}
  entering={FadeIn.springify().stiffness(1600).damping(80)}
  exiting={FadeOut.springify().stiffness(3800).damping(123.29)}
  layout={LinearTransition.springify().stiffness(380).damping(31.19)}>
  <TrackTitle track={track} />
</Animated.View>
```

- Lists: `Animated.FlatList` with `itemLayoutAnimation={LinearTransition.springify()...}`;
  removals with the fast effects exit.
- Entrance stagger: `entering={FadeInDown.delay(index * 70).springify().stiffness(200).damping(22.63)}`
  (translate ~24 dp).
- Reorder: `react-native-reorderable-list` / draggable lists with haptics on start and swap.

## 8. Loops and visibility

- `useFrameCallback` for continuous decor; throttle to 50 ms and stop when
  `useIsFocused()` is false, `AppState` is not `active`, or reduced motion is on.
- `cancelAnimation(sv)` on unmount/pause; resume from the stored phase.

## 9. Haptics

| Semantic | expo-haptics |
|---|---|
| PRESS | `impactAsync(ImpactFeedbackStyle.Light)` |
| TOGGLE_ON / OFF | `impactAsync(Medium)` / `impactAsync(Light)` |
| CONFIRM / REJECT | `notificationAsync(NotificationFeedbackType.Success / Error)` |
| DRAG_START, LONG_PRESS | `impactAsync(Medium)` |
| DRAG_SNAP, SEGMENT_TICK | `selectionAsync()` |

Gate behind a user setting.

## 10. Color and theming

- Generate M3 roles with `@material/material-color-utilities`; extract an artwork seed with
  `react-native-image-colors` or by sampling a small resized image, then Score.
- Animate theme transitions on the UI thread with `interpolateColor(progress, [0, 1], [from, to])`
  driven by `withSpring(1, Motion.defaultEffects)`.

## 11. TV and keyboard focus

- `react-native-tvos`: `focusable`, `hasTVPreferredFocus`, scale focused cards 1.08 with
  `Motion.fastSpatial`, draw a two-stroke ring (contrast + primary) inside the bounds.
- Restore focus to the opener after modals close (`nextFocusUp/Down` or refs + `focus()` in
  an effect after the transition ends).
