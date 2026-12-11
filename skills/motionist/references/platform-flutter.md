# Platform: Flutter

Flutter has real spring physics (`SpringSimulation`) and velocity hand-off
(`AnimationController.animateWith`), which map one-to-one onto Metrolist's model.

## Contents

1. Tokens (springs as simulations and as curves)
2. Reduced motion
3. Page transitions and predictive back
4. Hero / container transform
5. Dialogs and menus
6. Draggable sheet with spring hand-off
7. Pager
8. Press feedback, shape morph, connected controls
9. Content swaps, lists, reorder, entrance stagger
10. Loops, visibility and skeletons
11. Color, dynamic color from artwork, animated theme
12. Haptics and focus

---

## 1. Tokens

```dart
import 'dart:math' as math;
import 'package:flutter/physics.dart';
import 'package:flutter/animation.dart';

class MotionSpring {
  const MotionSpring(this.stiffness, this.ratio, this.settle);
  final double stiffness, ratio; final Duration settle;
  SpringDescription get description => SpringDescription.withDampingRatio(mass: 1, stiffness: stiffness, ratio: ratio);
  Curve get curve => SpringCurve(this);
}

class Motion {
  static const fastSpatial    = MotionSpring(800, 0.6, Duration(milliseconds: 360));
  static const defaultSpatial = MotionSpring(380, 0.8, Duration(milliseconds: 430));
  static const slowSpatial    = MotionSpring(200, 0.8, Duration(milliseconds: 600));
  static const fastEffects    = MotionSpring(3800, 1.0, Duration(milliseconds: 150));
  static const defaultEffects = MotionSpring(1600, 1.0, Duration(milliseconds: 230));
  static const slowEffects    = MotionSpring(800, 1.0, Duration(milliseconds: 330));
  static const chrome         = MotionSpring(700, 0.9, Duration(milliseconds: 320));
  static const controlSquish  = MotionSpring(500, 0.6, Duration(milliseconds: 450));
  static const pagerSettle    = MotionSpring(1500, 1.0, Duration(milliseconds: 240));
  static const standard = Cubic(0.2, 0, 0, 1);
  static const emphasizedDecelerate = Cubic(0.05, 0.7, 0.1, 1);
}

/// Lets implicit widgets (AnimatedScale, AnimatedOpacity...) use a spring shape.
class SpringCurve extends Curve {
  const SpringCurve(this.spring);
  final MotionSpring spring;
  @override
  double transformInternal(double t) {
    final sim = SpringSimulation(spring.description, 0, 1, 0);
    return sim.x(t * spring.settle.inMicroseconds / 1e6);
  }
}
// Implicit usage: AnimatedScale(scale: s, duration: Motion.defaultSpatial.settle, curve: Motion.defaultSpatial.curve)
```

Implicit curves cannot keep velocity on retarget; use controllers + `animateWith` for
anything gesture-driven.

## 2. Reduced motion

```dart
final reduce = MediaQuery.disableAnimationsOf(context);
Duration d(Duration x) => reduce ? Duration.zero : x;
```

Stop decorative tickers when `reduce` is true; keep media-synced progress.

## 3. Page transitions and predictive back

```dart
class ScaleFadePageTransitionsBuilder extends PageTransitionsBuilder {
  const ScaleFadePageTransitionsBuilder();
  @override
  Widget buildTransitions<T>(PageRoute<T> route, BuildContext context, Animation<double> a, Animation<double> s, Widget child) {
    final inScale = Tween(begin: 0.96, end: 1.0).animate(CurvedAnimation(parent: a, curve: Motion.fastSpatial.curve));
    final outScale = Tween(begin: 1.0, end: 0.96).animate(CurvedAnimation(parent: s, curve: Motion.fastSpatial.curve));
    final fadeIn = CurvedAnimation(parent: a, curve: Motion.fastEffects.curve);
    final fadeOut = Tween(begin: 1.0, end: 0.0).animate(CurvedAnimation(parent: s, curve: Motion.fastEffects.curve));
    return FadeTransition(opacity: fadeOut, child: ScaleTransition(scale: outScale,
        child: FadeTransition(opacity: fadeIn, child: ScaleTransition(scale: inScale, child: child))));
  }
}
// ThemeData(pageTransitionsTheme: PageTransitionsTheme(builders: {
//   TargetPlatform.android: PredictiveBackPageTransitionsBuilder(),   // native predictive back on Android
//   TargetPlatform.iOS: CupertinoPageTransitionsBuilder(),
//   TargetPlatform.linux: ScaleFadePageTransitionsBuilder(), ...
// }))
```

Route `transitionDuration`: 360 ms (fast spatial settle); reverse the same.
Origin-aware hero: build the incoming page with `ScaleTransition(alignment: originAlignment,
scale: Tween(begin: 0.8, end: 1)...)` using `Motion.defaultSpatial.curve`, where
`originAlignment` is computed from the tapped widget's `RenderBox` position.

## 4. Hero / container transform

- `Hero(tag: 'cover-${album.id}-$token', child: ...)` with a `flightShuttleBuilder` that
  animates `ClipRRect.borderRadius` from 12 to 28 along the flight animation.
- Card -> page: `OpenContainer` (package `animations`) with `closedShape`,
  `transitionDuration: 430ms`, `transitionType: ContainerTransitionType.fadeThrough`.

## 5. Dialogs and menus

```dart
showGeneralDialog(
  context: context, barrierDismissible: true, barrierLabel: 'Dismiss',
  transitionDuration: const Duration(milliseconds: 360),
  pageBuilder: (_, __, ___) => const MyDialog(),
  transitionBuilder: (_, a, __, child) => FadeTransition(
    opacity: CurvedAnimation(parent: a, curve: Motion.fastEffects.curve),
    child: ScaleTransition(
      alignment: triggerAlignment,
      scale: Tween(begin: 0.95, end: 1.0).animate(CurvedAnimation(parent: a, curve: Motion.fastSpatial.curve)),
      child: child)),
);
```

## 6. Draggable sheet with spring hand-off

```dart
late final AnimationController c = AnimationController.unbounded(vsync: this, value: collapsedH);

void onDragUpdate(DragUpdateDetails d) { c.stop(); c.value -= d.delta.dy; }        // 1:1
void onDragEnd(DragEndDetails d) {
  final v = -d.velocity.pixelsPerSecond.dy;                                        // up positive
  final target = v > 250 ? expandedH : v < -250 ? collapsedH
      : (c.value > (collapsedH + expandedH) / 2 ? expandedH : collapsedH);
  c.animateWith(SpringSimulation(Motion.defaultSpatial.description, c.value, target, v));  // keeps velocity
}
double get progress => ((c.value - collapsedH) / (expandedH - collapsedH)).clamp(0, 1);
```

Build the visuals in an `AnimatedBuilder(animation: c, ...)` using `Transform`, `Opacity` and
`ClipRRect(borderRadius: 16 * (1 - progress))`; see `gestures-physics.md` section 4.
`DraggableScrollableSheet` is fine for simple sheets; the custom controller is needed for the
mini-player morph.

## 7. Pager

`PageView` covers the basics; for Metrolist behavior drive a controller offset with a drag,
commit on `|v| >= 500` or distance > width x (0.42 - 0.0024 x sensitivity), then
`animateWith(SpringSimulation(Motion.pagerSettle.description, x, target, v.clamp(...)))`,
precache neighbours with `precacheImage`, and keep the next cover displayed until its
`ImageStream` completes.

## 8. Press feedback, shape morph, connected controls

```dart
AnimatedScale(scale: pressed ? 0.98 : 1, duration: Motion.defaultSpatial.settle, curve: Motion.defaultSpatial.curve,
  child: AnimatedContainer(
    duration: Motion.fastSpatial.settle, curve: Motion.fastSpatial.curve,
    decoration: ShapeDecoration(color: scheme.primary,
      shape: RoundedSuperellipseBorder(borderRadius: BorderRadius.circular(pressed ? 12 : 28))),   // or RoundedRectangleBorder
    child: label));
```

Connected transport: animate three doubles (weights 0.6/1.9/0.6, pressed variants) with one
controller on `Motion.controlSquish`, and lay out widths with a `LayoutBuilder` (`width =
total * w / sum`). Play shape: radius 20 playing, stadium paused.

## 9. Content swaps, lists, reorder, entrance stagger

```dart
AnimatedSwitcher(
  duration: Motion.defaultEffects.settle,
  switchInCurve: Motion.defaultEffects.curve, switchOutCurve: Motion.fastEffects.curve,
  transitionBuilder: (child, a) => FadeTransition(opacity: a, child: child),
  layoutBuilder: (current, previous) => Stack(alignment: Alignment.centerLeft, children: [...previous, if (current != null) current]),
  child: TitleBlock(key: ValueKey(track.id), track: track),      // key by identity
);
```

- Lists: `AnimatedList`/`SliverAnimatedList` (insert with `SizeTransition` + fade on default
  tokens; remove with the fast effects token).
- Reorder: `ReorderableListView` with `onReorderStart: (_) => HapticFeedback.mediumImpact()`
  and `selectionClick` on each slot change.
- Entrance: one controller, each item uses `CurvedAnimation(curve: Interval(start, end,
  curve: Motion.slowSpatial.curve))` with `start = i * 0.07s / total`; animate opacity,
  `Offset(0, 24)` -> 0 and scale 0.96 -> 1.

## 10. Loops, visibility and skeletons

- Wrap decorative animations in `TickerMode(enabled: visible && !reduce, ...)`; listen to
  `AppLifecycleListener` and pause tickers in background.
- Quantize decorative loops: inside the ticker, update state only when 50 ms passed.
- Skeleton blocks `surfaceContainerHighest`, pill text lines (85 %, 55 %); shimmer only while
  visible and not reduced.

## 11. Color, dynamic color from artwork, animated theme

```dart
final scheme = await ColorScheme.fromImageProvider(
  provider: ResizeImage(NetworkImage(coverUrl), width: 128, height: 128),
  brightness: Brightness.dark,
  dynamicSchemeVariant: DynamicSchemeVariant.tonalSpot,   // vibrant / neutral by seed chroma
);
// MaterialApp(themeAnimationDuration: Motion.defaultEffects.settle, themeAnimationCurve: Motion.defaultEffects.curve)
```

Validate contrast before applying; keep the previous scheme until the new one is ready.

## 12. Haptics and focus

| Semantic | Flutter |
|---|---|
| PRESS | `HapticFeedback.lightImpact()` |
| TOGGLE_ON / OFF | `mediumImpact()` / `lightImpact()` |
| CONFIRM / REJECT | `mediumImpact()` / `heavyImpact()` |
| DRAG_START / LONG_PRESS | `mediumImpact()` |
| DRAG_SNAP / SEGMENT_TICK | `selectionClick()` |

Focus: `FocusableActionDetector` + a custom `CustomPainter` dual ring drawn inside the shape
when `FocusManager.instance.highlightMode == FocusHighlightMode.traditional`;
`FocusTraversalGroup` per sheet/dialog; request focus after `addPostFrameCallback`.
