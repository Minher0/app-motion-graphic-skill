#!/usr/bin/env python3
"""Static motion & UI scanner for the motionist-audit skill.

Walks a codebase, detects UI stacks (Jetpack Compose, Android Views, SwiftUI, UIKit,
Flutter, React Native, web CSS/JS, Tailwind), and reports *signals* (good practices found)
and *smells* (patterns that usually indicate motion/design problems), with file:line
examples, a duration-literal histogram and per-category hints for the audit rubric.

It is a triage tool: every smell must be confirmed by reading the code before it goes in
a report. Only the Python standard library is used.

Usage:
  python3 motion_scan.py [PATH] [--format md|json] [--examples 5] [--exclude GLOB ...]
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", "build", "dist", "out", ".next", ".nuxt",
    ".svelte-kit", ".output", ".gradle", ".idea", ".vscode", "Pods", "DerivedData", ".dart_tool", ".pub-cache",
    "coverage", "vendor", "venv", ".venv", "__pycache__", "target", ".expo", ".turbo", ".cache", "generated",
    "intermediates", "tmp", ".parcel-cache", "storybook-static", ".fvm", "Carthage", ".build",
}
MAX_BYTES = 1_500_000

EXT_LANG = {
    ".kt": "kotlin", ".kts": "kotlin", ".java": "java", ".xml": "xml",
    ".swift": "swift", ".dart": "dart",
    ".js": "js", ".jsx": "js", ".ts": "js", ".tsx": "js", ".mjs": "js", ".cjs": "js",
    ".vue": "vue", ".svelte": "svelte", ".astro": "astro", ".html": "html",
    ".css": "css", ".scss": "css", ".sass": "css", ".less": "css", ".styl": "css",
}

STACK_MARKERS = {
    "Jetpack Compose": [r"import androidx\.compose\.", r"import org\.jetbrains\.compose\."],
    "Android Views": [r"import android\.animation\.", r"ObjectAnimator", r"<set xmlns:android", r"android:interpolator"],
    "SwiftUI": [r"^import SwiftUI"],
    "UIKit": [r"^import UIKit"],
    "Flutter": [r"package:flutter/"],
    "React Native": [r"from ['\"]react-native['\"]", r"require\(['\"]react-native['\"]\)"],
    "React": [r"from ['\"]react['\"]"],
    "Vue": [r"<template[\s>]", r"from ['\"]vue['\"]"],
    "Svelte": [r"<script[^>]*>", r"from ['\"]svelte"],
    "Angular": [r"from ['\"]@angular/core['\"]"],
    "Motion / Framer Motion": [r"from ['\"](framer-motion|motion|motion/react)['\"]"],
    "GSAP": [r"from ['\"]gsap['\"]"],
    "Reanimated": [r"react-native-reanimated"],
    "Tailwind": [r"\b(transition-all|duration-\d+|animate-(spin|pulse|bounce|ping))\b"],
}


@dataclass
class Rule:
    id: str
    kind: str           # "smell" | "signal"
    category: str       # rubric category id (M1..M7, D1..D5)
    severity: str       # P0 | P1 | P2 | - (signals)
    langs: tuple
    pattern: str
    message: str
    flags: int = 0
    requires: str | None = None   # regex the whole file must also match (reduces noise)
    compiled: re.Pattern = field(init=False, repr=False)
    requires_compiled: re.Pattern | None = field(init=False, repr=False, default=None)

    def __post_init__(self) -> None:
        self.compiled = re.compile(self.pattern, self.flags)
        self.requires_compiled = re.compile(self.requires) if self.requires else None


RULES = [
    # ---------------- Compose / Kotlin ----------------
    Rule("compose.motion-scheme", "signal", "M1", "-", ("kotlin",), r"MotionScheme\.|motionScheme\.(fast|default|slow)(Spatial|Effects)Spec", "Material motion scheme tokens used"),
    Rule("compose.spring", "signal", "M2", "-", ("kotlin",), r"\bspring\s*(<[^>]*>)?\s*\(", "spring() specs"),
    Rule("compose.graphics-layer", "signal", "M6", "-", ("kotlin",), r"graphicsLayer\s*\{", "draw-phase graphicsLayer lambdas"),
    Rule("compose.duration-scale", "signal", "M7", "-", ("kotlin", "java"), r"MotionDurationScale|ANIMATOR_DURATION_SCALE|areAnimatorsEnabled|ReduceMotion|reducedMotion", "reduced-motion / duration-scale checks"),
    Rule("compose.shared-element", "signal", "M4", "-", ("kotlin",), r"sharedElement\s*\(|sharedBounds\s*\(|SharedTransitionLayout", "shared element transitions"),
    Rule("compose.predictive-back", "signal", "M4", "-", ("kotlin", "java"), r"PredictiveBackHandler|NavigationBackHandler|SeekableTransitionState|handleOnBackProgressed", "predictive back / seekable transitions"),
    Rule("compose.animate-item", "signal", "M5", "-", ("kotlin",), r"animateItem\s*\(|animateItemPlacement", "lazy list item animations"),
    Rule("compose.velocity", "signal", "M3", "-", ("kotlin",), r"VelocityTracker|initialVelocity|calculateVelocity", "velocity tracking / hand-off"),
    Rule("compose.expressive-shapes", "signal", "M5", "-", ("kotlin",), r"ButtonDefaults\.shapes\s*\(|IconButtonDefaults\.shapes\s*\(|MaterialShapes\.|\bLoadingIndicator\s*\(", "M3 Expressive press morphs / shapes / loaders"),
    Rule("compose.hardcoded-tween", "smell", "M1", "P2", ("kotlin",), r"\btween\s*(<[^>]*>)?\s*\(\s*(durationMillis\s*=\s*)?\d{2,5}", "hard-coded tween duration (magic number) - check against motion tokens"),
    Rule("compose.linear-easing", "smell", "M2", "P2", ("kotlin",), r"\bLinearEasing\b", "LinearEasing - fine for crossfades/progress/loops, wrong for spatial moves; verify"),
    Rule("compose.infinite-transition", "smell", "M6", "P1", ("kotlin",), r"rememberInfiniteTransition\s*\(", "infinite animation - verify lifecycle/visibility gating and reduced-motion stop"),
    Rule("compose.while-true", "smell", "M6", "P2", ("kotlin",), r"while\s*\(\s*true\s*\)|while\s*\(\s*isActive\s*\)", "manual animation loop - verify it is gated (lifecycle, visibility) and frame-paced", requires=r"@Composable[\s\S]*(withFrameNanos|withFrameMillis|Animatable|animateTo|snapTo)|(withFrameNanos|withFrameMillis|Animatable|animateTo|snapTo)[\s\S]*@Composable"),
    Rule("compose.layout-offset", "smell", "M6", "P2", ("kotlin",), r"\.offset\s*\(\s*(x|y)\s*=\s*(?!-?\s*\d)[a-zA-Z_(]", "non-lambda offset - if the value is animated this re-lays out every frame; use offset { } or graphicsLayer"),
    Rule("compose.alpha-modifier", "smell", "M6", "P2", ("kotlin",), r"Modifier\s*\.\s*alpha\s*\(\s*(?![A-Z0-9_]+\s*\))[a-z_][\w.]*\s*\)", "Modifier.alpha(state) - if animated, read it in graphicsLayer { } instead"),
    Rule("compose.circular-progress", "smell", "D5", "P2", ("kotlin",), r"\bCircularProgressIndicator\s*\(", "spinner - prefer layout-faithful skeletons or M3 Expressive LoadingIndicator"),
    Rule("compose.no-indication", "smell", "M5", "P2", ("kotlin",), r"indication\s*=\s*null", "click without indication - verify another press feedback exists (scale, shape morph)"),
    Rule("compose.hardcoded-color", "smell", "D1", "P2", ("kotlin",), r"\bColor\s*\(\s*0x[0-9A-Fa-f]{6,8}\s*\)", "hard-coded color - use color-scheme roles outside the theme file"),
    Rule("compose.hardcoded-radius", "smell", "D2", "P2", ("kotlin",), r"RoundedCornerShape\s*\(\s*\d+(\.\d+)?\.dp\s*\)", "literal corner radius - check consistency with the shape scale"),
    Rule("compose.hardcoded-fontsize", "smell", "D2", "P2", ("kotlin",), r"fontSize\s*=\s*\d+(\.\d+)?\.sp", "literal font size - prefer typography tokens"),
    Rule("compose.hardcoded-text", "smell", "D5", "P2", ("kotlin",), r"\bText\s*\(\s*(text\s*=\s*)?\"[A-Za-z][^\"]{2,}\"", "hard-coded UI string - use string resources"),
    Rule("compose.haptics", "signal", "M5", "-", ("kotlin", "java"), r"performHapticFeedback|HapticFeedbackType|HapticFeedbackConstants", "haptic feedback"),
    # ---------------- Android Views / XML ----------------
    Rule("views.spring", "signal", "M2", "-", ("kotlin", "java"), r"SpringAnimation|SpringForce|DynamicAnimation", "physics-based (spring) view animations"),
    Rule("views.material-transitions", "signal", "M4", "-", ("kotlin", "java"), r"MaterialContainerTransform|MaterialSharedAxis|MaterialFadeThrough|MaterialElevationScale", "Material motion transitions"),
    Rule("views.object-animator-duration", "smell", "M2", "P2", ("kotlin", "java"), r"\.setDuration\s*\(\s*\d+|\.duration\s*=\s*\d{2,5}L?\b", "fixed-duration view animation - prefer springs for interruptible motion"),
    Rule("views.linear-interpolator", "smell", "M2", "P2", ("kotlin", "java", "xml"), r"LinearInterpolator|@android:anim/linear_interpolator", "linear interpolation - verify it is not used for movement"),
    Rule("views.xml-duration", "smell", "M1", "P2", ("xml",), r"android:duration\s*=\s*\"\d+\"", "XML animation with literal duration - check tokens"),
    Rule("views.animate-layout-changes", "smell", "M6", "P2", ("xml",), r"animateLayoutChanges\s*=\s*\"true\"", "animateLayoutChanges - layout animation per change; verify cost and consistency"),
    # ---------------- SwiftUI / UIKit ----------------
    Rule("swift.spring", "signal", "M2", "-", ("swift",), r"\.spring\s*\(|\.interpolatingSpring\s*\(|\.(bouncy|snappy|smooth)\b|UISpringTimingParameters|usingSpringWithDamping|springDuration", "spring animations"),
    Rule("swift.reduce-motion", "signal", "M7", "-", ("swift",), r"accessibilityReduceMotion|isReduceMotionEnabled|reduceMotionStatusDidChange", "reduce-motion handling"),
    Rule("swift.matched-geometry", "signal", "M4", "-", ("swift",), r"matchedGeometryEffect|navigationTransition\s*\(|matchedTransitionSource", "shared element / zoom transitions"),
    Rule("swift.haptics", "signal", "M5", "-", ("swift",), r"sensoryFeedback|UIImpactFeedbackGenerator|UISelectionFeedbackGenerator|UINotificationFeedbackGenerator", "haptic feedback"),
    Rule("swift.implicit-animation", "smell", "M2", "P1", ("swift",), r"\.animation\s*\(\s*(\.[A-Za-z]+(\([^()]*\))?|nil)\s*\)", "deprecated value-less .animation(_:) - animates every change implicitly; add value:"),
    Rule("swift.ease-tween", "smell", "M2", "P2", ("swift",), r"\.(easeInOut|easeIn|easeOut|linear)\s*\(\s*duration", "timed curve - prefer springs for interruptible UI motion; keep for timed/linear crossfades"),
    Rule("swift.uiview-animate", "smell", "M2", "P2", ("swift",), r"UIView\.animate\s*\(\s*withDuration", "UIView.animate(withDuration:) without spring - verify interruptibility"),
    Rule("swift.timer-animation", "smell", "M6", "P2", ("swift",), r"Timer\.scheduledTimer|Timer\.publish", "timer - if it drives animation, use TimelineView/CADisplayLink with gating"),
    Rule("swift.async-after", "smell", "M2", "P2", ("swift",), r"DispatchQueue\.main\.asyncAfter", "asyncAfter - verify it does not sequence animations (fragile timing)"),
    # ---------------- Flutter ----------------
    Rule("flutter.spring", "signal", "M2", "-", ("dart",), r"SpringSimulation|SpringDescription|animateWith\s*\(", "spring physics / velocity hand-off"),
    Rule("flutter.reduce-motion", "signal", "M7", "-", ("dart",), r"disableAnimations|accessibleNavigation|disableAnimationsOf", "reduced-motion handling"),
    Rule("flutter.transitions", "signal", "M4", "-", ("dart",), r"\bHero\s*\(|OpenContainer|PredictiveBackPageTransitionsBuilder|PageTransitionsTheme|SharedAxisTransition|FadeThroughTransition", "page / shared transitions"),
    Rule("flutter.haptics", "signal", "M5", "-", ("dart",), r"HapticFeedback\.", "haptic feedback"),
    Rule("flutter.curves-linear", "smell", "M2", "P2", ("dart",), r"Curves\.linear\b", "linear curve - verify it is not used for movement"),
    Rule("flutter.duration-literal", "smell", "M1", "P2", ("dart",), r"Duration\s*\(\s*milliseconds\s*:\s*\d+", "literal duration - check motion tokens"),
    Rule("flutter.timer-periodic", "smell", "M6", "P2", ("dart",), r"Timer\.periodic", "periodic timer - if it animates, use a Ticker with TickerMode gating"),
    Rule("flutter.circular-progress", "smell", "D5", "P2", ("dart",), r"CircularProgressIndicator\s*\(", "spinner - prefer layout-faithful skeletons"),
    # ---------------- CSS / Tailwind ----------------
    Rule("css.reduced-motion", "signal", "M7", "-", ("css", "html", "vue", "svelte", "astro", "js"), r"prefers-reduced-motion|motion-safe:|motion-reduce:", "prefers-reduced-motion handling"),
    Rule("css.motion-tokens", "signal", "M1", "-", ("css", "vue", "svelte", "astro", "js"), r"--(motion|duration|ease|easing|spring)[\w-]*\s*:", "motion design tokens (CSS custom properties)"),
    Rule("css.linear-fn", "signal", "M2", "-", ("css", "vue", "svelte", "astro", "js"), r"linear\(\s*0\s*,", "CSS linear() spring curves"),
    Rule("css.view-transitions", "signal", "M4", "-", ("css", "js", "vue", "svelte", "astro"), r"view-transition|startViewTransition|@starting-style", "View Transitions / entry-exit animations"),
    Rule("css.focus-visible", "signal", "M7", "-", ("css", "vue", "svelte", "astro", "js", "html"), r":focus-visible|focus-visible:", "keyboard focus styles"),
    Rule("css.transition-all", "smell", "M6", "P1", ("css", "vue", "svelte", "astro", "html", "js"), r"transition(-property)?\s*:\s*all\b|\btransition-all\b", "transition: all - animates layout/paint properties unintentionally"),
    Rule("css.layout-transition", "smell", "M6", "P1", ("css", "vue", "svelte", "astro", "html"), r"transition(-property)?\s*:[^;{}]*\b(width|height|top|left|right|bottom|margin[\w-]*|padding[\w-]*)\b", "transition on layout properties - use transform/opacity (or a size transition with care)"),
    Rule("css.infinite", "smell", "M6", "P2", ("css", "vue", "svelte", "astro", "html", "js"), r"animation[^;{}]*\binfinite\b|\banimate-(spin|pulse|bounce|ping)\b", "infinite animation - gate on visibility and reduced motion"),
    Rule("css.long-duration", "smell", "M1", "P2", ("css", "vue", "svelte", "astro"), r"transition[^;{}]*\b([6-9]\d\d|\d{4,})ms\b|transition[^;{}]*\b([1-9](\.\d+)?)s\b", "transition >= 600 ms - verify it is not a frequent UI interaction"),
    Rule("css.outline-none", "smell", "M7", "P1", ("css", "vue", "svelte", "astro", "html"), r"outline\s*:\s*(none|0)\b|\boutline-none\b", "focus outline removed - make sure :focus-visible provides a ring"),
    Rule("css.hex-color", "smell", "D1", "P2", ("css", "vue", "svelte", "astro"), r"(?<![\w-])#[0-9a-fA-F]{3,8}\b", "hard-coded hex color - prefer role variables"),
    # ---------------- JS / React / RN ----------------
    Rule("js.motion-lib", "signal", "M2", "-", ("js", "vue", "svelte", "astro"), r"from ['\"](framer-motion|motion|motion/react|@react-spring/[\w-]+|react-spring|gsap|popmotion)['\"]", "animation library with spring support"),
    Rule("js.spring-config", "signal", "M2", "-", ("js", "vue", "svelte", "astro"), r"type\s*:\s*['\"]spring['\"]|withSpring\s*\(|\bstiffness\s*:", "spring configurations"),
    Rule("js.reduced-motion", "signal", "M7", "-", ("js", "vue", "svelte", "astro"), r"useReducedMotion|isReduceMotionEnabled|ReduceMotion\.|matchMedia\(\s*['\"]\(prefers-reduced-motion", "reduced-motion handling in JS"),
    Rule("js.visibility", "signal", "M6", "-", ("js", "vue", "svelte", "astro"), r"visibilitychange|IntersectionObserver|AppState|useIsFocused", "visibility / lifecycle gating"),
    Rule("js.haptics", "signal", "M5", "-", ("js",), r"expo-haptics|react-native-haptic-feedback|Haptics\.\w+Async|navigator\.vibrate", "haptic feedback"),
    Rule("js.gesture", "signal", "M3", "-", ("js",), r"react-native-gesture-handler|Gesture\.(Pan|Fling|Pinch)|velocityX|velocityY|info\.velocity|onDragEnd", "gesture handling with velocity"),
    Rule("rn.js-driver", "smell", "M6", "P1", ("js",), r"useNativeDriver\s*:\s*false", "JS-driven animation (useNativeDriver: false) - runs on the JS thread"),
    Rule("rn.animated-timing", "smell", "M2", "P2", ("js",), r"Animated\.timing\s*\(", "Animated.timing - prefer springs (Animated.spring / Reanimated withSpring) for interruptible motion"),
    Rule("rn.layout-animation", "smell", "M2", "P2", ("js",), r"LayoutAnimation\.configureNext", "LayoutAnimation - global, non-interruptible; verify"),
    Rule("js.style-layout-write", "smell", "M6", "P2", ("js", "vue", "svelte", "astro"), r"\.style\.(left|top|width|height|marginLeft|marginTop)\s*=", "inline layout writes - if per frame, use transform"),
    Rule("js.set-interval", "smell", "M6", "P2", ("js", "vue", "svelte", "astro"), r"\bsetInterval\s*\(", "setInterval - if it drives animation, use rAF with visibility gating"),
    Rule("js.duration-literal", "smell", "M1", "P2", ("js", "vue", "svelte", "astro"), r"\bduration\s*:\s*\d{2,5}\b", "literal duration in JS animation config - check tokens"),
    Rule("js.spinner", "smell", "D5", "P2", ("js", "vue", "svelte", "astro"), r"ActivityIndicator|<Spinner\b|CircularProgress\b|animate-spin", "spinner - prefer skeletons when the layout is known"),
]

RULES_BY_LANG: dict[str, list] = defaultdict(list)
for _rule in RULES:
    for _lang in _rule.langs:
        RULES_BY_LANG[_lang].append(_rule)

DURATION_PATTERNS = [
    ("kotlin", re.compile(r"\btween\s*(?:<[^>]*>)?\s*\(\s*(?:durationMillis\s*=\s*)?(\d{2,5})")),
    ("kotlin", re.compile(r"durationMillis\s*=\s*(\d{2,5})")),
    ("java", re.compile(r"\.setDuration\s*\(\s*(\d{2,5})")),
    ("xml", re.compile(r"android:duration\s*=\s*\"(\d+)\"")),
    ("swift", re.compile(r"duration\s*:\s*(\d*\.\d+|\d+)")),
    ("dart", re.compile(r"Duration\s*\(\s*milliseconds\s*:\s*(\d+)")),
    ("css", re.compile(r"(?:transition|animation)[^;{}]*?\b(\d+(?:\.\d+)?)(ms|s)\b")),
    ("js", re.compile(r"\bduration\s*:\s*(\d+(?:\.\d+)?)")),
    ("js", re.compile(r"\bduration-(\d{2,4})\b")),
]

RADIUS_PATTERNS = [
    ("kotlin", re.compile(r"RoundedCornerShape\s*\(\s*(\d+(?:\.\d+)?)\.dp\s*\)")),
    ("swift", re.compile(r"cornerRadius\s*:\s*(\d+(?:\.\d+)?)")),
    ("dart", re.compile(r"BorderRadius\.circular\s*\(\s*(\d+(?:\.\d+)?)")),
    ("css", re.compile(r"border-radius\s*:\s*(\d+(?:\.\d+)?)px")),
    ("js", re.compile(r"borderRadius\s*:\s*(\d+(?:\.\d+)?)")),
]

TOKEN_FILE_RE = re.compile(r"(?i)(motion|animation|anim|transition|easing|spring)s?[-_]?(tokens?|specs?|scheme|theme|constants?|system)?\.(kt|swift|dart|ts|tsx|js|css|scss)$")
TOKEN_CONTENT_RE = re.compile(
    r"motionScheme\s*=|MotionScheme\.(expressive|standard)\(\)|enum\s+Motion\w*\b|object\s+Motion\w*\b|"
    r"class\s+Motion\w*(Tokens?|Scheme|Spec|Theme)\b|--motion-[\w-]+\s*:|export\s+const\s+(motion|Motion|springs?|durations?)\w*\s*=|MotionTokens\b"
)

CATEGORY_NAMES = {
    "M1": "Motion system & tokens",
    "M2": "Physics, interruptibility & continuity",
    "M3": "Gestures & direct manipulation",
    "M4": "Navigation & spatial transitions",
    "M5": "Micro-interactions & feedback",
    "M6": "Performance & frame discipline",
    "M7": "Motion accessibility",
    "D1": "Color system & contrast",
    "D2": "Typography, shape, spacing tokens",
    "D3": "Components & interaction patterns",
    "D4": "Adaptive layout, input & focus",
    "D5": "Content states, copy & semantics",
}


def iter_files(root: str, excludes: list[str]):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d in {".storybook"}]
        for name in filenames:
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            if any(fnmatch.fnmatch(rel, g) for g in excludes):
                continue
            ext = os.path.splitext(name)[1].lower()
            lang = EXT_LANG.get(ext)
            if lang is None or name.endswith((".min.js", ".min.css", ".map")):
                continue
            try:
                if os.path.getsize(path) > MAX_BYTES:
                    continue
            except OSError:
                continue
            yield path, rel, lang


def read_text(path: str) -> str | None:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return fh.read()
    except OSError:
        return None


def is_theme_file(rel: str) -> bool:
    low = rel.lower()
    name = os.path.basename(low)
    return any(k in name for k in ("theme", "colors", "colours", "palette", "token", "variables", "design-system", "designsystem"))


def keyframe_layout_smells(text: str) -> list[int]:
    """Return line numbers of @keyframes blocks that animate layout properties."""
    hits = []
    for m in re.finditer(r"@keyframes\s+[\w-]+\s*\{", text):
        depth, i = 1, m.end()
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        block = text[m.end():i]
        if re.search(r"(?<![\w-])(width|height|top|left|right|bottom|margin(-\w+)?)\s*:", block):
            hits.append(text.count("\n", 0, m.start()) + 1)
    return hits


def scan(root: str, examples: int, excludes: list[str]) -> dict:
    stacks = Counter()
    files_by_lang = Counter()
    hits: dict[str, list] = defaultdict(list)
    counts = Counter()
    durations = Counter()
    radii = Counter()
    token_files = []
    controllers_without_dispose = []
    raf_without_cancel = []
    total_files = 0

    for path, rel, lang in iter_files(root, excludes):
        text = read_text(path)
        if text is None:
            continue
        total_files += 1
        files_by_lang[lang] += 1
        for stack, markers in STACK_MARKERS.items():
            if any(re.search(mk, text, re.M) for mk in markers):
                if stack in {"Vue"} and lang != "vue":
                    continue
                if stack in {"Svelte"} and lang != "svelte":
                    continue
                stacks[stack] += 1
        if TOKEN_FILE_RE.search(os.path.basename(rel)) or TOKEN_CONTENT_RE.search(text):
            token_files.append(rel)

        lines = None
        theme_file = is_theme_file(rel)
        for rule in RULES_BY_LANG.get(lang, ()):
            if rule.id in {"compose.hardcoded-color", "css.hex-color"} and theme_file:
                continue
            if not rule.compiled.search(text):      # cheap whole-file pre-check
                continue
            if rule.requires_compiled is not None and not rule.requires_compiled.search(text):
                continue
            if lines is None:
                lines = text.splitlines()
            for idx, line in enumerate(lines, 1):
                if len(line) > 2000:
                    continue
                stripped = line.lstrip()
                if lang in {"kotlin", "java", "swift", "dart"} and stripped.startswith(("import ", "package ")):
                    continue
                if rule.kind == "smell" and stripped.startswith(("//", "*", "/*", "#")) and lang != "css":
                    continue
                if rule.compiled.search(line):
                    counts[rule.id] += 1
                    if len(hits[rule.id]) < examples:
                        hits[rule.id].append(f"{rel}:{idx}: {line.strip()[:160]}")

        if lang == "css" or lang in {"vue", "svelte", "astro", "html"}:
            for ln in keyframe_layout_smells(text):
                counts["css.keyframes-layout"] += 1
                if len(hits["css.keyframes-layout"]) < examples:
                    hits["css.keyframes-layout"].append(f"{rel}:{ln}: @keyframes animating layout properties")

        for dlang, rx in DURATION_PATTERNS:
            if dlang == lang or (dlang == "js" and lang in {"vue", "svelte", "astro"}) or (dlang == "css" and lang in {"vue", "svelte", "astro", "html"}) or (dlang == "java" and lang == "kotlin"):
                for m in rx.finditer(text):
                    value = float(m.group(1))
                    unit = m.group(2) if m.lastindex and m.lastindex >= 2 else None
                    if lang == "swift" or unit == "s":
                        value *= 1000.0
                    if 10 <= value <= 20000:
                        durations[int(round(value))] += 1

        for rlang, rx in RADIUS_PATTERNS:
            if rlang == lang or (rlang == "css" and lang in {"vue", "svelte", "astro", "html"}) or (rlang == "js" and lang in {"vue", "svelte", "astro"}):
                for m in rx.finditer(text):
                    value = float(m.group(1))
                    if value < 999:
                        radii[value if value != int(value) else int(value)] += 1

        if lang == "dart" and "AnimationController(" in text and ".dispose()" not in text:
            controllers_without_dispose.append(rel)
        if lang in {"js", "vue", "svelte", "astro"} and "requestAnimationFrame" in text and "cancelAnimationFrame" not in text:
            raf_without_cancel.append(rel)

    rules_by_id = {r.id: r for r in RULES}
    extra_rules = {
        "css.keyframes-layout": ("smell", "M6", "P1", "@keyframes animating width/height/top/left/margin - use transforms"),
    }

    def rule_meta(rid: str):
        if rid in rules_by_id:
            r = rules_by_id[rid]
            return r.kind, r.category, r.severity, r.message
        return extra_rules[rid]

    findings = []
    for rid, n in counts.items():
        kind, cat, sev, msg = rule_meta(rid)
        findings.append({"id": rid, "kind": kind, "category": cat, "severity": sev, "count": n, "message": msg, "examples": hits.get(rid, [])})
    if controllers_without_dispose:
        findings.append({"id": "flutter.controller-no-dispose", "kind": "smell", "category": "M6", "severity": "P1", "count": len(controllers_without_dispose), "message": "AnimationController in a file without dispose() - leak/ticker kept alive", "examples": controllers_without_dispose[:examples]})
    if raf_without_cancel:
        findings.append({"id": "js.raf-no-cancel", "kind": "smell", "category": "M6", "severity": "P2", "count": len(raf_without_cancel), "message": "requestAnimationFrame without cancelAnimationFrame in the same file - verify loops stop when hidden/unmounted", "examples": raf_without_cancel[:examples]})

    # Project-level heuristics
    animation_smells = sum(counts[k] for k in counts if rule_meta(k)[0] == "smell" and rule_meta(k)[1] in {"M1", "M2", "M6"})
    reduced_motion_signals = sum(counts[k] for k in ("compose.duration-scale", "swift.reduce-motion", "flutter.reduce-motion", "css.reduced-motion", "js.reduced-motion"))
    spring_signals = sum(counts[k] for k in ("compose.spring", "compose.motion-scheme", "views.spring", "swift.spring", "flutter.spring", "js.spring-config", "css.linear-fn"))
    tween_smells = sum(counts[k] for k in ("compose.hardcoded-tween", "views.object-animator-duration", "swift.ease-tween", "swift.uiview-animate", "flutter.duration-literal", "rn.animated-timing", "js.duration-literal"))
    project_flags = []
    if animation_smells + spring_signals + tween_smells > 0 and reduced_motion_signals == 0:
        project_flags.append({"id": "project.no-reduced-motion", "category": "M7", "severity": "P1", "message": "animations found but no reduced-motion / duration-scale handling detected anywhere"})
    if not token_files and (spring_signals + tween_smells) > 10:
        project_flags.append({"id": "project.no-motion-tokens", "category": "M1", "severity": "P1", "message": "no central motion token module detected while many animation call sites exist"})
    distinct = len(durations)
    if distinct > 12:
        project_flags.append({"id": "project.duration-sprawl", "category": "M1", "severity": "P2", "message": f"{distinct} distinct duration literals - consolidate into a few tokens"})
    if len(radii) > 10:
        project_flags.append({"id": "project.radius-sprawl", "category": "D2", "severity": "P2", "message": f"{len(radii)} distinct corner radii - map them onto a 5-step shape scale"})
    if counts.get("css.outline-none", 0) and not counts.get("css.focus-visible", 0):
        project_flags.append({"id": "project.focus-removed", "category": "M7", "severity": "P0", "message": "focus outlines removed and no :focus-visible replacement found"})

    spring_ratio = None
    if spring_signals + tween_smells:
        spring_ratio = round(spring_signals / (spring_signals + tween_smells), 2)

    return {
        "root": os.path.abspath(root),
        "files_scanned": total_files,
        "files_by_language": dict(files_by_lang.most_common()),
        "stacks": dict(stacks.most_common()),
        "motion_token_files": token_files[:30],
        "metrics": {
            "spring_signal_count": spring_signals,
            "fixed_timing_count": tween_smells,
            "spring_ratio": spring_ratio,
            "reduced_motion_signal_count": reduced_motion_signals,
            "distinct_duration_literals": distinct,
            "top_durations_ms": durations.most_common(15),
            "distinct_corner_radii": len(radii),
            "top_corner_radii": radii.most_common(15),
        },
        "project_flags": project_flags,
        "findings": sorted(findings, key=lambda f: (f["kind"] != "smell", {"P0": 0, "P1": 1, "P2": 2}.get(f["severity"], 3), f["category"], -f["count"])),
    }


def to_markdown(r: dict) -> str:
    out = [f"# Motion & UI scan - `{r['root']}`", ""]
    out.append(f"Files scanned: **{r['files_scanned']}**  ")
    out.append("Languages: " + ", ".join(f"{k} ({v})" for k, v in r["files_by_language"].items()) + "  ")
    out.append("Stacks detected: " + (", ".join(f"{k} ({v} files)" for k, v in r["stacks"].items()) or "none") + "  ")
    out.append("Motion token files: " + (", ".join(f"`{f}`" for f in r["motion_token_files"][:10]) or "none detected"))
    m = r["metrics"]
    out += ["", "## Metrics", "", "| Metric | Value |", "|---|---|",
            f"| Spring / token signals | {m['spring_signal_count']} |",
            f"| Fixed-timing call sites | {m['fixed_timing_count']} |",
            f"| Spring ratio | {m['spring_ratio'] if m['spring_ratio'] is not None else 'n/a'} |",
            f"| Reduced-motion signals | {m['reduced_motion_signal_count']} |",
            f"| Distinct duration literals | {m['distinct_duration_literals']} |",
            f"| Most used durations (ms: count) | {', '.join(f'{d}: {c}' for d, c in m['top_durations_ms']) or 'none'} |",
            f"| Distinct corner radii | {m['distinct_corner_radii']} |",
            f"| Most used radii (value: count) | {', '.join(f'{d}: {c}' for d, c in m['top_corner_radii']) or 'none'} |"]
    if r["project_flags"]:
        out += ["", "## Project-level flags", ""]
        for f in r["project_flags"]:
            out.append(f"- **{f['severity']}** [{f['category']} {CATEGORY_NAMES.get(f['category'], '')}] {f['message']} (`{f['id']}`)")
    smells = [f for f in r["findings"] if f["kind"] == "smell"]
    signals = [f for f in r["findings"] if f["kind"] == "signal"]
    out += ["", "## Smells (verify each before reporting)", ""]
    if not smells:
        out.append("None detected.")
    for f in smells:
        out.append(f"### {f['severity']} - {f['id']} x{f['count']} [{f['category']} {CATEGORY_NAMES.get(f['category'], '')}]")
        out.append(f"{f['message']}")
        for ex in f["examples"]:
            out.append(f"- `{ex}`")
        out.append("")
    out += ["## Good signals", ""]
    if not signals:
        out.append("None detected.")
    for f in signals:
        ex = f"  e.g. `{f['examples'][0]}`" if f["examples"] else ""
        out.append(f"- [{f['category']}] {f['message']}: **{f['count']}**{ex}")
    out += ["", "_Heuristic triage only. Confirm findings by reading the code; score with the rubric._"]
    return "\n".join(out)


def main() -> None:
    p = argparse.ArgumentParser(description="Static motion & UI scanner (motionist-audit skill)")
    p.add_argument("path", nargs="?", default=".")
    p.add_argument("--format", choices=("md", "json"), default="md")
    p.add_argument("--examples", type=int, default=5, help="examples kept per rule")
    p.add_argument("--exclude", action="append", default=[], help="glob relative to PATH (repeatable)")
    a = p.parse_args()
    if not os.path.isdir(a.path):
        sys.exit(f"Not a directory: {a.path}")
    result = scan(a.path, a.examples, a.exclude)
    print(json.dumps(result, indent=2) if a.format == "json" else to_markdown(result))


if __name__ == "__main__":
    main()
