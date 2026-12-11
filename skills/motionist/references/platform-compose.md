# Platform: Jetpack Compose / Compose Multiplatform (+ Android Views)

Metrolist's own stack. These recipes are compact re-implementations of its patterns; adapt
names to the host project and keep the token values.

## Contents

1. Theme: expressive motion scheme, animated colors, haptics, focus
2. Reduced motion and duration scale
3. Page transitions (default + origin-aware) and input guards
4. Predictive back with a seekable transition
5. Shared element with radius morph
6. Popup/dialog motion session
7. Player sheet: state, gestures, progress-derived visuals
8. Cover pager with velocity commit and hold
9. Press feedback, connected controls, icon swaps, content swaps
10. Lists: animateItem, entrance stagger, current item
11. Decorative loops on a shared clock with visibility gating
12. Semantic haptics
13. Focus ring indication
14. Android Views appendix

---

## 1. Theme

```kotlin
@OptIn(ExperimentalMaterial3ExpressiveApi::class)
@Composable
fun AppTheme(scheme: ColorScheme, content: @Composable () -> Unit) {
    val motionScheme = remember { MotionScheme.expressive() }
    MaterialExpressiveTheme(
        colorScheme = animateColorScheme(scheme, motionScheme),   // section 1b
        motionScheme = motionScheme,
        shapes = Shapes(
            extraSmall = RoundedCornerShape(16.dp), small = RoundedCornerShape(20.dp),
            medium = RoundedCornerShape(24.dp), large = RoundedCornerShape(28.dp),
            extraLarge = RoundedCornerShape(32.dp),
        ),
        typography = appTypography(),   // M3 sizes; display/headline Bold, title SemiBold, label Medium
    ) { AppHapticsProvider { FocusOutlineProvider(enabled = true, content = content) } }
}
```

### 1b. Animated color scheme (interruptible)

```kotlin
@Composable
fun animateColorScheme(target: ColorScheme, motion: MotionScheme): ColorScheme {
    val enabled = rememberMotionEnabled()
    val progress = remember { Animatable(1f) }
    var start by remember { mutableStateOf(target) }
    var end by remember { mutableStateOf(target) }
    val shown = if (!enabled) target else lerpScheme(start, end, progress.value)
    val current by rememberUpdatedState(shown)
    LaunchedEffect(target, enabled) {
        start = current; end = target                         // start from what is on screen
        if (!enabled || start === end) { progress.snapTo(1f); return@LaunchedEffect }
        progress.snapTo(0f)
        progress.animateTo(1f, motion.defaultEffectsSpec())
    }
    return shown
}
// lerpScheme: start.copy(primary = lerp(start.primary, end.primary, f), ...) for every role.
```

## 2. Reduced motion and duration scale

```kotlin
@Composable
fun rememberMotionEnabled(): Boolean {
    val scale = rememberCoroutineScope().coroutineContext[MotionDurationScale]?.scaleFactor ?: 1f
    return scale > 0f && !rememberPlatformReduceMotion()   // iOS: UIAccessibilityIsReduceMotionEnabled (observed)
}
// Media-synced animations: withContext(FixedScale) { ... } where
object FixedScale : MotionDurationScale { override val scaleFactor = 1f }
```

## 3. Page transitions and input guards

```kotlin
@Immutable
class NavigationMotion(scheme: MotionScheme, val enabled: Boolean) {
    private val effects = scheme.fastEffectsSpec<Float>()
    private val spatial = scheme.fastSpatialSpec<Float>()
    private val hero = MotionScheme.expressive().defaultSpatialSpec<Float>()

    fun transition(expressive: Boolean, isPop: Boolean, origin: TransformOrigin): ContentTransform {
        if (!enabled) return EnterTransition.None togetherWith ExitTransition.None
        val spec = if (expressive) hero else spatial
        val pivot = if (expressive) origin else TransformOrigin.Center
        val enterScale = if (expressive && !isPop) 0.8f else 0.96f
        val exitScale = if (expressive && isPop) 0.8f else 0.96f
        return (scaleIn(spec, enterScale, pivot) + fadeIn(effects))
            .togetherWith(scaleOut(spec, exitScale, pivot) + fadeOut(effects))
    }
}

// Capture the origin at press time (before click handlers), relative to the nav viewport.
fun Modifier.pageOrigin(viewport: () -> LayoutCoordinates?, onOrigin: (TransformOrigin) -> Unit): Modifier {
    var self: LayoutCoordinates? = null
    return onPlaced { self = it }.pointerInput(Unit) {
        awaitPointerEventScope {
            while (true) {
                if (awaitPointerEvent(PointerEventPass.Initial).type == PointerEventType.Press) {
                    val root = viewport() ?: continue
                    val me = self?.takeIf { it.isAttached } ?: continue
                    val c = root.localBoundingBoxOf(me).center
                    onOrigin(TransformOrigin((c.x / root.size.width).coerceIn(0f, 1f), (c.y / root.size.height).coerceIn(0f, 1f)))
                }
            }
        }
    }
}

// Block input while a destination enters/leaves.
fun Modifier.blockInput(blocked: Boolean) =
    then(if (blocked) Modifier.clearAndSetSemantics {} else Modifier)
        .onPreviewKeyEvent { blocked }
        .pointerInput(blocked) {
            if (blocked) awaitPointerEventScope {
                while (true) awaitPointerEvent(PointerEventPass.Initial).changes.forEach { it.consume() }
            }
        }

// In AnimatedContent { ... }: val settled = transition.currentState == transition.targetState && !transition.isRunning
```

## 4. Predictive back with a seekable transition

```kotlin
val state = remember { SeekableTransitionState(current) }
val transition = rememberTransition(state)
val scope = rememberCoroutineScope()
PredictiveBackHandler(enabled = canGoBack) { events ->   // androidx.activity.compose
    try {
        events.collect { e -> state.seekTo(e.progress, previous) }   // scrub the real pop
        if (motionEnabled) state.animateTo(previous) else state.snapTo(previous)
        navigator.pop()
    } catch (c: CancellationException) {
        scope.launch { state.animateTo(current) }                     // cancel: animate back outside the cancelled job
        throw c
    }
}
transition.AnimatedContent(transitionSpec = { motion.transition(expressive, isPop = true, origin) using null }) { route ->
    Page(route, Modifier.blockInput(!settled))
}
// KMP: androidx.navigationevent NavigationBackHandler exposes the same progress.
```

Sheet variant: map `progress` through `CubicBezierEasing(0.1f, 0.1f, 0f, 1f)` and apply
`scaleX = 1 - (48.dp.toPx() / size.width) * p`, `scaleY = 1 - (24.dp.toPx() / size.height) * p`,
`transformOrigin = TransformOrigin(0.5f, 1f)`; on cancel `animateTo(0f, defaultSpatial)`.

## 5. Shared element with radius morph

```kotlin
@Composable
fun Modifier.sharedCover(key: String, cardRadius: Dp, headerRadius: Dp, isCard: Boolean): Modifier {
    val scope = LocalSharedTransitionScope.current ?: return clip(RoundedCornerShape(cardRadius))
    val visibility = LocalNavAnimatedVisibilityScope.current ?: return clip(RoundedCornerShape(cardRadius))
    val spatial = MotionScheme.expressive().defaultSpatialSpec<Dp>()
    val rect = MotionScheme.expressive().defaultSpatialSpec<Rect>()
    val own = if (isCard) cardRadius else headerRadius
    val other = if (isCard) headerRadius else cardRadius
    val radius by visibility.transition.animateDp({ spatial }, label = "coverRadius") {
        if (it == EnterExitState.Visible) own else other
    }
    return with(scope) {
        sharedElement(
            rememberSharedContentState(key),          // key = "cover-$id:$perCardToken"
            animatedVisibilityScope = visibility,
            boundsTransform = BoundsTransform { _, _ -> rect },
            clipInOverlayDuringTransition = OverlayClip(RoundedCornerShape(own)),
        )
    }.graphicsLayer { shape = RoundedCornerShape(radius); clip = true }
}
```

Skip it (plain clip) when motion is disabled or the source card is not visible.

## 6. Popup/dialog motion session

```kotlin
class PopupSession {
    val alpha = Animatable(0f); val scale = Animatable(0.95f)
    var generation = 0; var retained by mutableStateOf(false); var running by mutableStateOf(false)
    var target by mutableStateOf(false)
    val acceptsInput get() = target && !running
}

@Composable
fun PopupVisibility(visible: Boolean, content: @Composable () -> Unit) {
    val s = remember { PopupSession() }
    val effects = MaterialTheme.motionScheme.fastEffectsSpec<Float>()
    val spatial = MaterialTheme.motionScheme.fastSpatialSpec<Float>()
    if (s.target != visible) { s.generation++; s.target = visible; s.running = true; if (visible) s.retained = true }
    LaunchedEffect(visible) {
        val gen = s.generation
        try {
            coroutineScope {
                launch { s.alpha.animateTo(if (visible) 1f else 0f, effects) }
                launch { s.scale.animateTo(if (visible) 1f else 0.95f, spatial) }
            }
        } finally {
            if (gen == s.generation) { s.retained = s.target; s.running = false }   // never release a newer request
        }
    }
    if (visible || s.retained) Box(
        Modifier.graphicsLayer { alpha = s.alpha.value; scaleX = s.scale.value; scaleY = s.scale.value }
            .blockInput(!s.acceptsInput),
    ) { content() }
}
// Keep the last non-null data while exiting: var last by remember { mutableStateOf(value) }; if (value != null) last = value
```

## 7. Player sheet

```kotlin
class SheetState(private val scope: CoroutineScope, val anim: Animatable<Dp, AnimationVector1D>, private val spec: AnimationSpec<Dp>) {
    var collapsed by mutableStateOf(64.dp); var expanded by mutableStateOf(800.dp); var dismissed by mutableStateOf(0.dp)
    var dragging by mutableStateOf(false)
    val progress by derivedStateOf { ((anim.value - collapsed) / (expanded - collapsed)).coerceIn(0f, 1f) }

    fun dragBy(deltaPx: Float, density: Density) = scope.launch { anim.snapTo(anim.value - with(density) { deltaPx.toDp() }) }
    fun settle(vUpPxPerS: Float, canDismiss: Boolean) {
        val target = when {
            vUpPxPerS > 250f -> expanded
            vUpPxPerS < -250f -> if (anim.value < collapsed && canDismiss) dismissed else collapsed
            anim.value < dismissed + (collapsed - dismissed) / 2 -> if (canDismiss) dismissed else collapsed
            anim.value < collapsed + (expanded - collapsed) / 2 -> collapsed
            else -> expanded
        }
        scope.launch { anim.animateTo(target, spec) }        // spec = motionScheme.defaultSpatialSpec()
    }
}
```

Gesture: `awaitEachGesture { down; awaitTouchSlopOrCancellation -> lock axis; verticalDrag { tracker.add; dragBy } ; settle(-tracker.calculateVelocity().y) }`.
Visuals (read in `graphicsLayer`/`drawWithContent`): see `gestures-physics.md` section 4.
Morphing fades sampled from the effects spring:

```kotlin
class SheetFades(scheme: MotionScheme) {
    private val a = TargetBasedAnimation(scheme.fastEffectsSpec(), Float.VectorConverter, 0f, 1f)
    private fun at(phase: Float) = a.getValueFromNanos((phase.coerceIn(0f, 1f) * a.durationNanos).toLong())
    fun expandedAlpha(p: Float) = at((p - 0.5f) * 2f)
    fun collapsedAlpha(p: Float) = at(1f - p * 2f)
}
```

## 8. Cover pager

```kotlin
val offset = remember { Animatable(0f) }
var dragX by remember { mutableFloatStateOf(0f) }; var dragging by remember { mutableStateOf(false) }
val settle = remember { spring<Float>(Spring.DampingRatioNoBouncy, Spring.StiffnessMedium) }
Modifier.pointerInput(enabled) {
    val tracker = VelocityTracker()
    awaitEachGesture {
        val down = awaitFirstDown(requireUnconsumed = false); tracker.resetTracking(); tracker.addPointerInputChange(down)
        var x = 0f
        val drag = awaitHorizontalTouchSlopOrCancellation(down.id) { c, over -> x = over; tracker.addPointerInputChange(c); c.consume() } ?: return@awaitEachGesture
        dragging = true; dragX = clamp(x)
        val done = horizontalDrag(drag.id) { c -> tracker.addPointerInputChange(c); x = clamp(x + c.positionChange().x); dragX = x; c.consume() }
        val vx = tracker.calculateVelocity().x
        val lane = paneWidth + 32.dp.toPx()
        val threshold = lane * (0.42f - sensitivity * 0.0024f)
        val dir = when {
            !done -> 0
            abs(vx) >= 500f -> sign(vx).toInt()
            x >= threshold -> 1; x <= -threshold -> -1; else -> 0
        }
        scope.launch {
            offset.snapTo(x); dragging = false
            if (dir == 0) { offset.animateTo(0f, settle); return@launch }
            offset.animateTo(dir * lane, settle, initialVelocity = vx.coerceIn(-1.5f * paneWidth, 1.5f * paneWidth))
            navigate(dir); holdNeighbourUntilArtworkReady(timeoutMs = 5_000); offset.snapTo(0f)
        }
    }
}
// Draw: graphicsLayer { translationX = if (dragging) dragX else offset.value } on the current pane,
// neighbours at +-(paneWidth + gap) (alpha 0 at rest, already loaded).
```

Guard each settle with a generation counter; clean up in `finally`.

## 9. Press feedback, connected controls, swaps

```kotlin
// Every Material button: shapes = ButtonDefaults.shapes() / IconButtonDefaults.shapes()
Button(onClick, shapes = ButtonDefaults.shapes()) { Text("Play all") }

// Card press scale
val pressed by interaction.collectIsPressedAsState()
val s by animateFloatAsState(if (pressed) 0.98f else 1f, MaterialTheme.motionScheme.defaultSpatialSpec())
Modifier.graphicsLayer { scaleX = s; scaleY = s }.clickable(interaction, indication = null, onClick = onClick)

// Connected transport weights
val squish = spring<Float>(dampingRatio = 0.6f, stiffness = 500f)
val playW by animateFloatAsState(when { playPressed -> 2.2f; sidePressed -> 1.3f; else -> 1.9f }, squish)
val prevW by animateFloatAsState(when { prevPressed -> 0.9f; playPressed -> 0.4f; nextPressed -> 0.5f; else -> 0.6f }, squish)
val playShape = if (isPlaying) RoundedCornerShape(20.dp) else RoundedCornerShape(48.dp)

// Icon swap (keyed)
AnimatedContent(selected, transitionSpec = {
    (fadeIn(tween(180)) + scaleIn(spring(0.5f, 400f), initialScale = 0.8f)) togetherWith
        (fadeOut(tween(120)) + scaleOut(tween(120), targetScale = 0.85f))
}, contentKey = { it }) { Icon(if (it) filled else outlined, null) }

// Text swap keyed by identity
val fx = MaterialTheme.motionScheme.defaultEffectsSpec<Float>()
AnimatedContent(track, contentKey = { it?.id }, transitionSpec = { (fadeIn(fx) togetherWith fadeOut(fx)).using(SizeTransform(clip = false)) }) { TitleAndArtist(it) }
```

## 10. Lists

```kotlin
items(list, key = { it.id }) { item ->
    Row(Modifier.animateItem(
        fadeInSpec = MaterialTheme.motionScheme.defaultEffectsSpec(),
        placementSpec = MaterialTheme.motionScheme.defaultSpatialSpec(),
        fadeOutSpec = MaterialTheme.motionScheme.fastEffectsSpec(),
    )) { /* ... */ }
}

@Composable
fun Modifier.entrance(index: Int): Modifier {
    val p = remember { Animatable(0f) }
    val spec = MaterialTheme.motionScheme.slowSpatialSpec<Float>()
    LaunchedEffect(Unit) { delay(index * 70L); p.animateTo(1f, spec) }
    return graphicsLayer {
        alpha = p.value.coerceIn(0f, 1f); translationY = (1f - p.value) * 24.dp.toPx()
        val s = 0.96f + 0.04f * p.value; scaleX = s; scaleY = s
    }
}

// Current item: one fastEffects progress drives container/content colors; shape morph on defaultSpatial
val t by animateFloatAsState(if (isCurrent) 1f else 0f, MaterialTheme.motionScheme.fastEffectsSpec())
val container = lerp(MaterialTheme.colorScheme.surfaceContainer, MaterialTheme.colorScheme.primaryContainer, t)
```

## 11. Decorative loops on a shared clock

```kotlin
val origin = TimeSource.Monotonic.markNow()   // one per process
suspend fun awaitTick(intervalMs: Long): Long {
    val now = origin.elapsedNow().inWholeMilliseconds
    delay(intervalMs - now % intervalMs)          // all loops share the same grid
    return origin.elapsedNow().inWholeMilliseconds
}

@Composable
fun rememberSpin(playing: Boolean, cycleMs: Long = 20_000): State<Float> {
    val angle = remember { Animatable(0f) }
    val resumed = LocalLifecycleOwner.current.lifecycle.currentStateAsState().value.isAtLeast(Lifecycle.State.STARTED)
    val enabled = rememberMotionEnabled()
    val rest = MaterialTheme.motionScheme.defaultSpatialSpec<Float>()
    LaunchedEffect(playing, resumed, enabled) {
        if (!enabled) { angle.snapTo(0f); return@LaunchedEffect }
        if (!playing || !resumed) {                     // rest on the next symmetric angle (40 deg for 9 lobes)
            val target = ceil(angle.value / 40f) * 40f
            if (target != angle.value) angle.animateTo(target, rest)
            return@LaunchedEffect
        }
        val start = origin.elapsedNow().inWholeMilliseconds - (angle.value % 360f / 360f * cycleMs).toLong()
        while (true) angle.snapTo((awaitTick(50) - start) % cycleMs * 360f / cycleMs)
    }
    return angle.asState()
}
```

## 12. Semantic haptics

```kotlin
enum class Haptic { PRESS, TOGGLE_ON, TOGGLE_OFF, CONFIRM, REJECT, DRAG_START, DRAG_SNAP, SEGMENT_TICK, LONG_PRESS }

@Composable
fun rememberHaptics(enabled: () -> Boolean): (Haptic) -> Unit {
    val view = LocalView.current
    return remember(view) { { h ->
        if (enabled()) ViewCompat.performHapticFeedback(view, when (h) {
            Haptic.PRESS -> HapticFeedbackConstantsCompat.VIRTUAL_KEY
            Haptic.TOGGLE_ON -> HapticFeedbackConstantsCompat.TOGGLE_ON
            Haptic.TOGGLE_OFF -> HapticFeedbackConstantsCompat.TOGGLE_OFF
            Haptic.CONFIRM -> HapticFeedbackConstantsCompat.CONFIRM
            Haptic.REJECT -> HapticFeedbackConstantsCompat.REJECT
            Haptic.DRAG_START -> HapticFeedbackConstantsCompat.DRAG_START
            Haptic.DRAG_SNAP -> HapticFeedbackConstantsCompat.GESTURE_THRESHOLD_ACTIVATE
            Haptic.SEGMENT_TICK -> HapticFeedbackConstantsCompat.SEGMENT_TICK
            Haptic.LONG_PRESS -> HapticFeedbackConstantsCompat.LONG_PRESS
        })
    } }
}
// Also provide LocalHapticFeedback mapped onto this function so Material components obey the user switch.
```

## 13. Focus ring indication

Draw only in keyboard input mode, two strokes inset inside the bounds:

```kotlin
fun DrawScope.focusRing(shape: Shape, color: Color, contrast: Color, width: Dp = 3.dp) {
    val inner = width.coerceAtLeast(3.dp).toPx(); val outer = inner + 2.dp.toPx()
    inset(outer / 2) {
        val o = shape.createOutline(size, layoutDirection, this)
        drawOutline(o, contrast, style = Stroke(outer)); drawOutline(o, color, style = Stroke(inner))
    }
}
// Provide it as LocalIndication (IndicationNodeFactory) so every clickable gets it;
// check LocalInputModeManager.current.inputMode == InputMode.Keyboard before drawing.
```

## 14. Android Views appendix

- Springs: `SpringAnimation(view, DynamicAnimation.TRANSLATION_Y).apply { spring = SpringForce(target).setStiffness(380f).setDampingRatio(0.8f); setStartVelocity(vy) }.start()`
  (retarget with `animateToFinalPosition`, which keeps velocity).
- Fades: `SpringForce().setStiffness(1600f).setDampingRatio(1f)` on `DynamicAnimation.ALPHA`.
- Tweens with M3 easing: `PathInterpolator(0.2f, 0f, 0f, 1f)` (standard), `(0.05f, 0.7f, 0.1f, 1f)` (emphasized decelerate).
- Navigation: MDC `MaterialFadeThrough`, `MaterialSharedAxis(Z)` for the scale-fade feel, `MaterialContainerTransform` for card -> page.
- Predictive back: `OnBackPressedCallback.handleOnBackProgressed(BackEventCompat)` -> seek your animator.
- Reduced motion: `ValueAnimator.areAnimatorsEnabled()`.
- Haptics: `ViewCompat.performHapticFeedback(view, HapticFeedbackConstantsCompat.*)`.
