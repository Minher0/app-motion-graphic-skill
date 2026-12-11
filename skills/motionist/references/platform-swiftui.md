# Platform: SwiftUI and UIKit

Translating the Metrolist system to Apple platforms. Spring conversions come from
`scripts/spring_tokens.py` (`response = 2*pi/sqrt(k)`, `dampingFraction = zeta`,
`bounce = 1 - zeta`, damping coefficient `c = 2*zeta*sqrt(k)`).

## Contents

1. Tokens
2. Reduced motion
3. Page and hero transitions
4. Shared elements and radius morph
5. Popups and dialogs
6. Draggable sheet with velocity hand-off
7. Pager / swipe between items
8. Press feedback and connected controls
9. Icon and text swaps
10. Lists, entrance stagger, current item
11. Decorative loops and visibility
12. Haptics
13. Focus, keyboard and tvOS
14. Color, materials and blur
15. UIKit equivalents

---

## 1. Tokens

```swift
import SwiftUI

enum Motion {
    // Spatial (may overshoot)
    static let fastSpatial    = Animation.spring(response: 0.222, dampingFraction: 0.6)
    static let defaultSpatial = Animation.spring(response: 0.322, dampingFraction: 0.8)
    static let slowSpatial    = Animation.spring(response: 0.444, dampingFraction: 0.8)
    // Effects (critically damped)
    static let fastEffects    = Animation.spring(response: 0.102, dampingFraction: 1.0)
    static let defaultEffects = Animation.spring(response: 0.157, dampingFraction: 1.0)
    static let slowEffects    = Animation.spring(response: 0.222, dampingFraction: 1.0)
    // Specials
    static let chrome         = Animation.spring(response: 0.237, dampingFraction: 0.9)
    static let controlSquish  = Animation.spring(response: 0.281, dampingFraction: 0.6)
    static let pagerSettle    = Animation.spring(response: 0.162, dampingFraction: 1.0)
    // Timed
    static let imageFadeIn    = Animation.linear(duration: 0.22)
    static let backdropFade   = Animation.linear(duration: 0.5)
    static let standardEase   = Animation.timingCurve(0.2, 0, 0, 1, duration: 0.3)
    static let emphasizedDecelerate = Animation.timingCurve(0.05, 0.7, 0.1, 1, duration: 0.4)
}
// iOS 17+: Animation.spring(duration: 0.322, bounce: 0.2) is equivalent to defaultSpatial.
```

## 2. Reduced motion

```swift
struct MotionGate: ViewModifier {
    @Environment(\.accessibilityReduceMotion) private var reduce
    func body(content: Content) -> some View { content.environment(\.motionEnabled, !reduce) }
}
extension EnvironmentValues { @Entry var motionEnabled: Bool = true }   // iOS 18 @Entry; else a custom key

func withMotion(_ enabled: Bool, _ animation: Animation, _ body: () -> Void) {
    if enabled { withAnimation(animation, body) } else { var t = Transaction(); t.disablesAnimations = true; withTransaction(t, body) }
}
```

When reduced: replace scale/slide transitions with `.opacity` (<= 0.15 s) or none; stop
`TimelineView` loops; skip `matchedGeometryEffect` flights; keep state colors instant.
Media-synced highlights keep running on the player clock.

## 3. Page and hero transitions

- Default container switch (tabs, in-place routes): scale-fade.

```swift
extension AnyTransition {
    static var page: AnyTransition {
        .asymmetric(insertion: .scale(scale: 0.96).combined(with: .opacity),
                    removal: .scale(scale: 0.96).combined(with: .opacity))
    }
}
// content.id(route).transition(.page) ; withAnimation(Motion.fastSpatial) { route = next }
```

- Hero open from a card (origin-aware): iOS 18 zoom navigation transition.

```swift
@Namespace private var ns
NavigationLink(value: album) { Cover(album).matchedTransitionSource(id: album.id, in: ns) }
// destination:
AlbumPage(album).navigationTransition(.zoom(sourceID: album.id, in: ns))
```

  The zoom transition grows from the source, supports the interactive back swipe and pinch to
  dismiss - the closest native equivalent of Metrolist's expressive pattern. Before iOS 18,
  use `matchedGeometryEffect` inside a custom container.
- Interactive back is native in `NavigationStack`; keep pages lightweight so it scrubs smoothly.
- Block taps during your own transitions: `.allowsHitTesting(isSettled)`.

## 4. Shared elements and radius morph

```swift
@Namespace var cover
Image(art).resizable().aspectRatio(1, contentMode: .fill)
    .clipShape(RoundedRectangle(cornerRadius: expanded ? 28 : 12, style: .continuous))
    .matchedGeometryEffect(id: "cover-\(album.id)-\(cardToken)", in: cover)
// withAnimation(Motion.defaultSpatial) { expanded.toggle() }  -> bounds and radius move on one spring
```

Use a unique id per source instance (album id + card token). `.continuous` corners are
Apple's squircle - a good match for Metrolist's smoothed expressive shapes.

## 5. Popups and dialogs

```swift
if showMenu {
    MenuCard()
        .transition(.scale(scale: 0.95, anchor: triggerAnchor).combined(with: .opacity))
        .zIndex(1)
}
// withAnimation(Motion.fastSpatial) { showMenu = true }
// Opacity uses the same transaction; for a separate effects curve animate opacity explicitly:
// .opacity(visible ? 1 : 0).animation(Motion.fastEffects, value: visible)
```

SwiftUI keeps the removed view alive until its removal transition ends (exit lifetime is
automatic). Compute `triggerAnchor` (UnitPoint) from the trigger's frame
(`GeometryReader`/`onGeometryChange`) relative to the overlay.

## 6. Draggable sheet with velocity hand-off

```swift
struct PlayerSheet: View {
    @State private var height: CGFloat = 64            // visible height
    @GestureState private var drag: CGFloat = 0
    let collapsed: CGFloat = 64, expanded: CGFloat

    var progress: CGFloat { ((height - drag) - collapsed) / (expanded - collapsed) }

    var body: some View {
        content
            .frame(height: max(collapsed, height - drag))
            .clipShape(RoundedRectangle(cornerRadius: 16 * (1 - progress.clamped()), style: .continuous))
            .gesture(DragGesture()
                .updating($drag) { v, s, _ in s = v.translation.height }          // 1:1 tracking
                .onEnded { v in
                    let vy = -v.velocity.height                                      // iOS 17+, points/s (up positive)
                    let current = height - v.translation.height
                    let target: CGFloat
                    if vy > 250 { target = expanded }
                    else if vy < -250 { target = collapsed }
                    else { target = current > (collapsed + expanded) / 2 ? expanded : collapsed }
                    height = current
                    let distance = target - current
                    let relVelocity = distance == 0 ? 0 : vy / distance              // SwiftUI wants velocity relative to distance
                    withAnimation(.interpolatingSpring(mass: 1, stiffness: 380, damping: 31.19, initialVelocity: relVelocity)) {
                        height = target
                    }
                })
    }
}
```

Derive container color, shadow, scrim and the two content layers' opacity from `progress`
(see `gestures-physics.md` section 4). Before iOS 17 use `predictedEndTranslation` to infer
velocity.

## 7. Pager / swipe between items

- Simple: `ScrollView(.horizontal) { LazyHStack { ... } }.scrollTargetBehavior(.paging)`
  with `scrollPosition(id:)`; add 32 pt spacing between covers.
- Custom (Metrolist behavior): offset with `DragGesture`, commit if `|velocity| >= 500` or
  distance > width x (0.42 - 0.0024 x sensitivity), animate with
  `.interpolatingSpring(mass: 1, stiffness: 1500, damping: 77.46, initialVelocity: rel)`,
  then advance the model and reset the offset without animation while keeping the next cover
  displayed until its image is loaded.

## 8. Press feedback and connected controls

```swift
struct PressScale: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.98 : 1)
            .animation(Motion.defaultSpatial, value: configuration.isPressed)
    }
}

struct MorphButton: ButtonStyle {   // M3-like shape morph: rounder at rest, squarer when pressed
    var rest: CGFloat = 24, pressed: CGFloat = 12
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .padding(.horizontal, 24).frame(minHeight: 48)
            .background(.tint, in: RoundedRectangle(cornerRadius: configuration.isPressed ? pressed : rest, style: .continuous))
            .animation(Motion.fastSpatial, value: configuration.isPressed)
    }
}
```

Connected transport row: compute widths from weights (idle 0.6/1.9/0.6, play pressed
0.4/2.2/0.4, side pressed 0.9/1.3/0.5) and animate with `Motion.controlSquish`; play button
corner radius 20 when playing, height/2 (pill) when paused.

## 9. Icon and text swaps

```swift
Image(systemName: isLiked ? "heart.fill" : "heart")
    .contentTransition(.symbolEffect(.replace))              // iOS 17
// or a keyed transition:
Image(systemName: icon).id(icon).transition(.scale(scale: 0.8).combined(with: .opacity))

VStack { Text(track.title); Text(track.artist) }
    .id(track.id)                                            // key by identity, not text
    .transition(.opacity)
    .animation(Motion.defaultEffects, value: track.id)
```

## 10. Lists, entrance stagger, current item

```swift
ForEach(Array(sections.enumerated()), id: \.element.id) { i, s in
    SectionView(s)
        .opacity(appeared ? 1 : 0)
        .offset(y: appeared ? 0 : 24)
        .scaleEffect(appeared ? 1 : 0.96)
        .animation(Motion.slowSpatial.delay(Double(i) * 0.07), value: appeared)
}
// List changes: .animation(Motion.defaultSpatial, value: items) ; removals faster with .transition(.opacity.animation(Motion.fastEffects))
// Current row: background color lerp to accent container with Motion.fastEffects;
// clipShape Capsule when current, RoundedRectangle(12) otherwise (Motion.defaultSpatial).
```

## 11. Decorative loops and visibility

```swift
@Environment(\.scenePhase) private var phase
@Environment(\.accessibilityReduceMotion) private var reduce
let running = phase == .active && isPlaying && !reduce

TimelineView(.animation(minimumInterval: 0.05, paused: !running)) { ctx in   // 20 fps, paused when hidden
    let t = ctx.date.timeIntervalSinceReferenceDate - pausedTotal             // subtract paused time to resume in phase
    Cover().rotationEffect(.degrees(t.truncatingRemainder(dividingBy: 20) / 20 * 360))
}
```

Track the time spent paused (`pausedTotal`) so the phase resumes where it stopped instead of
jumping; when stopping, animate to the nearest symmetric angle with `Motion.defaultSpatial`.

## 12. Haptics

| Semantic | SwiftUI (iOS 17) | UIKit |
|---|---|---|
| PRESS | `.sensoryFeedback(.impact(weight: .light), trigger:)` | `UIImpactFeedbackGenerator(style: .light).impactOccurred()` |
| TOGGLE_ON / OFF | `.impact(weight: .medium)` / `.impact(weight: .light)` | medium / light impact |
| CONFIRM / REJECT | `.success` / `.error` | `UINotificationFeedbackGenerator().notificationOccurred(.success/.error)` |
| DRAG_START, LONG_PRESS | `.impact(weight: .medium)` | medium impact |
| DRAG_SNAP, SEGMENT_TICK | `.selection` | `UISelectionFeedbackGenerator().selectionChanged()` |

Gate all of them behind an app setting.

## 13. Focus, keyboard and tvOS

- `@FocusState` for programmatic focus; restore focus after a sheet dismisses
  (`.onChange(of: isPresented)` then set focus on the next run loop).
- Custom focus ring: `.focusEffectDisabled()` and overlay a two-stroke ring
  (contrast stroke + accent stroke) inset inside the shape when focused.
- tvOS: `.focusable()`, `.hoverEffect(.highlight)`, scale focused cards ~1.08.
- Keyboard shortcuts: `.keyboardShortcut(.space, modifiers: [])` for play/pause etc.

## 14. Color, materials and blur

- Build a `Theme` struct with M3 roles (primary, onPrimary, primaryContainer...,
  surfaceContainer levels) generated from a seed with a tonal-palette library
  (material-color-utilities Swift port) and validate contrast as in `design-system.md`.
- Animate theme changes: `.animation(Motion.defaultEffects, value: theme)`.
- Blurred artwork backgrounds: `Image(...).resizable().blur(radius: 60).overlay(Color.black.opacity(0.3))`;
  heavy radii are cheaper on a downsampled image. Materials (`.ultraThinMaterial`) are fine
  for chrome, not as a replacement for artwork-tinted backgrounds.
- Liquid background: three rotated copies of the cover inside a `Canvas` driven by a 20 fps
  `TimelineView`, blurred, saturated (`.saturation(2.5)`), black 50 % overlay.

## 15. UIKit equivalents

```swift
let params = UISpringTimingParameters(mass: 1, stiffness: 380, damping: 31.19,
                                      initialVelocity: CGVector(dx: 0, dy: relativeVelocity))
let animator = UIViewPropertyAnimator(duration: 0, timingParameters: params)   // duration derived from the spring
animator.addAnimations { sheet.frame = targetFrame; sheet.layer.cornerRadius = 0 }
animator.startAnimation()
// Retarget: stop current animator at its current state (stopAnimation(true)), read presentation values, start a new one.
// iOS 17+: UIView.animate(springDuration: 0.322, bounce: 0.2, initialSpringVelocity: v) { ... }
```

- Interactive transitions: `UIPercentDrivenInteractiveTransition` / `UIViewPropertyAnimator`
  with `fractionComplete` scrubbed by the gesture, `continueAnimation(withTimingParameters:)`
  on release (velocity-aware) - the UIKit form of a seekable transition.
- Reduced motion: `UIAccessibility.isReduceMotionEnabled` +
  `UIAccessibility.reduceMotionStatusDidChangeNotification`.
