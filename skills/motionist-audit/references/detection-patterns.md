# Detection patterns and dynamic checks

Use these when `scripts/motion_scan.py` cannot run, or to dig deeper into a category.
Commands use ripgrep (`rg`); swap for `grep -rnE` if needed. Every hit is a lead, not a
finding: open the file and confirm.

## Contents

1. Find the motion system and theme
2. Jetpack Compose / Compose Multiplatform
3. Android Views
4. SwiftUI / UIKit
5. Flutter
6. Web (CSS, Tailwind, JS frameworks)
7. React Native
8. Design-system checks (all stacks)
9. Dynamic checks

---

## 1. Find the motion system and theme

```bash
rg -l -i "motion(scheme|tokens?|spec)|enum Motion|object Motion|--motion-|durations?\s*=|springs?\s*=" --glob '!node_modules'
rg -l -i "theme|colorScheme|ColorScheme|palette|typography|shapes" --glob '*.{kt,swift,dart,ts,tsx,js,css,scss}' | head -50
```

Then read: theme entry point, color/typography/shape definitions, navigation host, the
scaffold that hosts bars/sheets, and the hero screens.

## 2. Jetpack Compose

| Look for | Command | Meaning |
|---|---|---|
| Motion scheme | `rg "MotionScheme\.|motionScheme\.(fast|default|slow)"` | tokens (good) |
| Literal tweens | `rg "tween\(\s*(durationMillis\s*=\s*)?\d+"` | magic numbers |
| Springs | `rg "spring\("` | physics |
| Infinite loops | `rg "rememberInfiniteTransition|while \(true\)|withFrameNanos"` | verify gating |
| Composition reads | `rg "\.offset\((x|y) =|Modifier\.alpha\(|\.size\(.*by animate"` | per-frame layout/recomposition |
| Draw-phase reads | `rg "graphicsLayer \{"` | good |
| Velocity | `rg "VelocityTracker|initialVelocity|anchoredDraggable|AnchoredDraggable"` | gesture quality |
| Shared elements / back | `rg "sharedElement|SharedTransitionLayout|PredictiveBackHandler|SeekableTransitionState"` | transitions |
| Reduced motion | `rg "MotionDurationScale|ANIMATOR_DURATION_SCALE|areAnimatorsEnabled"` | M7 |
| Press feedback | `rg "indication = null|ButtonDefaults\.shapes|IconButtonDefaults\.shapes"` | M5 |
| List animations | `rg "animateItem|animateItemPlacement"` | M5 |
| Haptics | `rg "performHapticFeedback|LocalHapticFeedback"` | M5 |
| Spinners | `rg "CircularProgressIndicator\("` | D5 |
| Literal colors / radii / sizes | `rg "Color\(0x|RoundedCornerShape\(\d+\.dp\)|fontSize = \d+\.sp"` | D1/D2 |

## 3. Android Views

| Look for | Command |
|---|---|
| Fixed-duration animators | `rg "ObjectAnimator|ValueAnimator|\.setDuration\(|animate\(\)\."` |
| Springs | `rg "SpringAnimation|SpringForce|FlingAnimation"` |
| XML animations | `rg -g '*.xml' "android:duration|interpolator"` |
| Material transitions | `rg "MaterialContainerTransform|MaterialSharedAxis|MaterialFadeThrough"` |
| Layout animations | `rg -g '*.xml' "animateLayoutChanges"` |
| Predictive back | `rg "OnBackPressedCallback|handleOnBackProgressed|enableOnBackInvokedCallback"` |

## 4. SwiftUI / UIKit

| Look for | Command |
|---|---|
| Implicit value-less animations | `rg "\.animation\(\.[a-zA-Z]+(\([^)]*\))?\)"` |
| Timed curves | `rg "\.(easeInOut|easeIn|easeOut|linear)\(duration"` |
| Springs | `rg "\.spring\(|interpolatingSpring|UISpringTimingParameters|usingSpringWithDamping"` |
| Shared/zoom | `rg "matchedGeometryEffect|navigationTransition|matchedTransitionSource"` |
| Reduce motion | `rg "accessibilityReduceMotion|isReduceMotionEnabled"` |
| Timers/sequencing | `rg "Timer\.(scheduledTimer|publish)|asyncAfter"` |
| Haptics | `rg "sensoryFeedback|FeedbackGenerator"` |

## 5. Flutter

| Look for | Command |
|---|---|
| Literal durations / curves | `rg "Duration\(milliseconds: \d+|Curves\.\w+"` |
| Physics | `rg "SpringSimulation|SpringDescription|animateWith"` |
| Controllers without dispose | `rg -l "AnimationController\(" lib | xargs rg -L "\.dispose\(\)"` |
| Reduced motion | `rg "disableAnimations|accessibleNavigation"` |
| Transitions | `rg "Hero\(|OpenContainer|PageTransitionsTheme|PredictiveBack"` |
| Tickers/visibility | `rg "TickerMode|Timer\.periodic|VisibilityDetector"` |

## 6. Web

| Look for | Command |
|---|---|
| transition: all | `rg "transition(-property)?:\s*all|transition-all"` |
| Layout transitions | `rg "transition[^;]*\b(width|height|top|left|margin|padding)\b"` |
| Keyframes on layout | `rg -U "@keyframes[^}]*\b(width|height|top|left)\s*:"` |
| Reduced motion | `rg "prefers-reduced-motion|motion-safe:|motion-reduce:|useReducedMotion"` |
| Focus removal | `rg "outline:\s*(none|0)|outline-none"` and `rg ":focus-visible|focus-visible:"` |
| Infinite animations | `rg "infinite|animate-(spin|pulse|ping|bounce)"` |
| Tokens | `rg "--(motion|duration|ease)[\w-]*:"` |
| JS animation libs | `rg "from ['\"](framer-motion|motion|gsap|@react-spring)"` |
| Springs | `rg "type:\s*['\"]spring|stiffness|withSpring"` |
| Timers / rAF | `rg "setInterval\(|requestAnimationFrame|cancelAnimationFrame"` |
| Inline layout writes | `rg "\.style\.(left|top|width|height)\s*="` |
| View transitions | `rg "startViewTransition|view-transition|@starting-style"` |

## 7. React Native

| Look for | Command |
|---|---|
| JS-driven animations | `rg "useNativeDriver:\s*false"` |
| Timing vs spring | `rg "Animated\.timing|Animated\.spring|withTiming|withSpring"` |
| LayoutAnimation | `rg "LayoutAnimation\.configureNext"` |
| Gestures | `rg "react-native-gesture-handler|Gesture\.(Pan|Fling)|PanResponder"` |
| Reduced motion | `rg "isReduceMotionEnabled|useReducedMotion|ReduceMotion\."` |
| Haptics | `rg "expo-haptics|haptic-feedback"` |

## 8. Design-system checks (all stacks)

- Count distinct values: durations, radii, font sizes, spacing values, colors. More than ~12
  distinct durations or ~10 radii means the scale is not being used.
- Hard-coded strings in UI: `rg "Text\(\"[A-Za-z]"` (Compose), `rg ">[A-Z][a-z]+ [a-z]+<"`
  (JSX, rough), `rg "Text\('[A-Z]"` (Flutter).
- Touch targets: look for icon buttons smaller than 48 dp/pt/px without padding.
- Orientation-based layouts: `rg "orientation|isLandscape|UIDevice.current.orientation|MediaQuery.of\(context\).orientation"`.
- Size classes: `rg "WindowSizeClass|widthBreakpoint|horizontalSizeClass|LayoutBuilder|@media \(min-width"`.

## 9. Dynamic checks

Only report what you actually ran.

| Platform | Check | How |
|---|---|---|
| Android | animations off / slow | `adb shell settings put global animator_duration_scale 0` (then `1`), `... 10` for slow motion; same for `transition_animation_scale`, `window_animation_scale` |
| Android | frame stats | `adb shell dumpsys gfxinfo <package> reset`, use the flow, then `adb shell dumpsys gfxinfo <package> framestats`; or Macrobenchmark `FrameTimingMetric` |
| Android | recomposition | Layout Inspector recomposition counts during an animation |
| iOS | reduce motion | Settings > Accessibility > Motion > Reduce Motion (simulator: same path); Debug > Slow Animations in the simulator |
| iOS | performance | Instruments (Animation Hitches, Core Animation FPS) |
| Flutter | slow motion / perf | `timeDilation = 5.0`; `flutter run --profile` + DevTools performance overlay |
| Web | reduced motion | Playwright `page.emulateMedia({ reducedMotion: 'reduce' })`; DevTools Rendering > Emulate CSS prefers-reduced-motion |
| Web | jank | DevTools Performance with 4x CPU throttling; `PerformanceObserver` for `long-animation-frame`; Rendering > Paint flashing / Layout shift regions |
| Web | keyboard/focus | Tab through hero flows; check `:focus-visible` rings and focus after dialogs close |
| All | interruptions | trigger each hero transition, interrupt at ~50 %, reverse; tap twice quickly; rotate/resize mid-animation |

Playwright snippet for a reduced-motion screenshot pass:

```js
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto(process.env.URL);
  await page.screenshot({ path: 'reduced-motion.png', fullPage: true });
  await browser.close();
})();
```
