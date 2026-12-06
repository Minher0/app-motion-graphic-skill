#!/usr/bin/env python3
"""Spring token converter for the app-motion-design skill.

Converts a damped spring (stiffness k, damping ratio zeta, mass m) into the
parameters every UI stack understands, so one motion system can be reproduced
on Compose, SwiftUI, UIKit, Flutter, React Native, Framer Motion/Motion and CSS.

Usage:
  python3 spring_tokens.py --table                 # Markdown table of all built-in tokens
  python3 spring_tokens.py --token defaultSpatial  # one built-in token, every platform
  python3 spring_tokens.py --stiffness 380 --damping-ratio 0.8
  python3 spring_tokens.py --token fastSpatial --css-only
  python3 spring_tokens.py --json                  # every token as JSON (for tooling)

Physics (mass-normalised, unit step from 0 to 1, zero initial velocity):
  omega0   = sqrt(k / m)                      natural angular frequency (rad/s)
  response = 2*pi / omega0                    SwiftUI `response` / `duration`, Motion `visualDuration`
  bounce   = 1 - zeta                         SwiftUI `bounce` (0 = critically damped)
  c        = 2 * zeta * sqrt(k * m)           damping coefficient (Framer Motion, Reanimated, Flutter)
  overshoot= exp(-zeta*pi / sqrt(1-zeta^2))   peak overshoot for zeta < 1
Settle times are measured until the response stays within the tolerance band.
Only the standard library is used.
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass

# Built-in tokens. Values verified against androidx.compose.material3 tokens
# (ExpressiveMotionTokens / StandardMotionTokens) and Compose `Spring` constants,
# plus the extra springs Metrolist uses for specific components.
TOKENS: dict[str, tuple[float, float, str]] = {
    # Material 3 Expressive motion scheme (Metrolist's theme-wide scheme)
    "fastSpatial": (800.0, 0.6, "M3 Expressive fast spatial: small components, press squish, popups scale, chips"),
    "defaultSpatial": (380.0, 0.8, "M3 Expressive default spatial: sheets settle, shared elements, shape morphs, icons"),
    "slowSpatial": (200.0, 0.8, "M3 Expressive slow spatial: full-screen/entrance moves, staggered list entrance"),
    "fastEffects": (3800.0, 1.0, "M3 fast effects: popup/dialog opacity, page fades, small color changes"),
    "defaultEffects": (1600.0, 1.0, "M3 default effects: color-scheme interpolation, content swap fades"),
    "slowEffects": (800.0, 1.0, "M3 slow effects: large/background opacity changes"),
    # Material 3 Standard motion scheme
    "standardFastSpatial": (1400.0, 0.9, "M3 Standard fast spatial"),
    "standardDefaultSpatial": (700.0, 0.9, "M3 Standard default spatial = Metrolist 'chrome' spring (nav bar, mini-player bounds, floating bar)"),
    "standardSlowSpatial": (300.0, 0.9, "M3 Standard slow spatial"),
    # Compose spring presets used by Metrolist
    "composeDefault": (1500.0, 1.0, "spring() default: animate*AsState, animateColorAsState, artwork pager settle"),
    "noBouncyMediumLow": (400.0, 1.0, "fadeIn()/scaleIn()/expand*() defaults, album-art bounds, lyrics line color"),
    "noBouncyLow": (200.0, 1.0, "mini-player swipe return, lyrics karaoke state"),
    "mediumBouncyLow": (200.0, 0.5, "Expressive mini-player swipe return (playful)"),
    "mediumBouncyMediumLow": (400.0, 0.5, "navigation rail selected-icon pop"),
    # Metrolist component-specific springs
    "controlSquish": (500.0, 0.6, "connected play/prev/next weight squish on press"),
    "railWidth": (380.0, 0.82, "wide navigation rail expand/collapse width"),
}


@dataclass
class Spring:
    stiffness: float
    damping_ratio: float
    mass: float = 1.0

    @property
    def omega0(self) -> float:
        return math.sqrt(self.stiffness / self.mass)

    @property
    def response(self) -> float:
        return 2.0 * math.pi / self.omega0

    @property
    def damping_coefficient(self) -> float:
        return 2.0 * self.damping_ratio * math.sqrt(self.stiffness * self.mass)

    @property
    def bounce(self) -> float:
        return max(0.0, 1.0 - self.damping_ratio)

    @property
    def overshoot(self) -> float:
        z = self.damping_ratio
        if z >= 1.0:
            return 0.0
        return math.exp(-z * math.pi / math.sqrt(1.0 - z * z))

    def value(self, t: float) -> float:
        """Unit step response x(t) from 0 to 1 with zero initial velocity."""
        if t <= 0.0:
            return 0.0
        w0 = self.omega0
        z = self.damping_ratio
        if abs(z - 1.0) < 1e-9:
            return 1.0 - math.exp(-w0 * t) * (1.0 + w0 * t)
        if z < 1.0:
            wd = w0 * math.sqrt(1.0 - z * z)
            return 1.0 - math.exp(-z * w0 * t) * (math.cos(wd * t) + (z * w0 / wd) * math.sin(wd * t))
        # Overdamped
        s = math.sqrt(z * z - 1.0)
        r1 = -w0 * (z - s)
        r2 = -w0 * (z + s)
        c2 = r1 / (r1 - r2)
        c1 = 1.0 - c2
        return 1.0 - (c1 * math.exp(r1 * t) + c2 * math.exp(r2 * t))

    def settle_time(self, tolerance: float) -> float:
        """Last time the response leaves the band [1 - tol, 1 + tol]."""
        dt = 0.0005
        horizon = 20.0 * self.response + 1.0
        t = 0.0
        last_outside = 0.0
        while t < horizon:
            if abs(self.value(t) - 1.0) > tolerance:
                last_outside = t
            t += dt
        return last_outside

    def peak_time(self) -> float | None:
        z = self.damping_ratio
        if z >= 1.0:
            return None
        return math.pi / (self.omega0 * math.sqrt(1.0 - z * z))


def _rdp(points: list[tuple[float, float]], epsilon: float) -> list[tuple[float, float]]:
    """Ramer-Douglas-Peucker simplification on (t, x) points."""
    if len(points) < 3:
        return points
    (x0, y0), (x1, y1) = points[0], points[-1]
    max_dist, index = 0.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        if x1 == x0:
            dist = abs(py - y0)
        else:
            y_line = y0 + (y1 - y0) * (px - x0) / (x1 - x0)
            dist = abs(py - y_line)
        if dist > max_dist:
            max_dist, index = dist, i
    if max_dist > epsilon:
        left = _rdp(points[: index + 1], epsilon)
        right = _rdp(points[index:], epsilon)
        return left[:-1] + right
    return [points[0], points[-1]]


def css_linear(spring: Spring, tolerance: float = 0.001, epsilon: float = 0.0025) -> tuple[str, int]:
    """CSS `linear()` easing that reproduces the spring, plus its duration in ms."""
    duration = max(spring.settle_time(tolerance), 0.05)
    samples = 240
    pts = [(i / samples, spring.value(duration * i / samples)) for i in range(samples + 1)]
    pts[-1] = (1.0, 1.0)
    simplified = _rdp(pts, epsilon)
    stops = []
    for i, (p, x) in enumerate(simplified):
        if i == 0:
            stops.append("0")
        elif i == len(simplified) - 1:
            stops.append("1")
        else:
            stops.append(f"{x:.4f}".rstrip("0").rstrip(".") + f" {p * 100:.1f}%")
    duration_ms = int(round(duration * 1000 / 10.0) * 10)
    return f"linear({', '.join(stops)})", duration_ms


def describe(name: str, spring: Spring, note: str = "") -> dict:
    css, css_ms = css_linear(spring)
    peak = spring.peak_time()
    return {
        "name": name,
        "note": note,
        "stiffness": spring.stiffness,
        "damping_ratio": spring.damping_ratio,
        "mass": spring.mass,
        "omega0": round(spring.omega0, 3),
        "response_s": round(spring.response, 4),
        "swiftui_bounce": round(spring.bounce, 3),
        "damping_coefficient": round(spring.damping_coefficient, 2),
        "overshoot_pct": round(spring.overshoot * 100.0, 2),
        "peak_ms": None if peak is None else int(round(peak * 1000)),
        "settle_1pct_ms": int(round(spring.settle_time(0.01) * 1000)),
        "settle_0_1pct_ms": int(round(spring.settle_time(0.001) * 1000)),
        "css_linear": css,
        "css_duration_ms": css_ms,
    }


def platform_snippets(d: dict) -> str:
    k, z, c, r, b = d["stiffness"], d["damping_ratio"], d["damping_coefficient"], d["response_s"], d["swiftui_bounce"]
    return "\n".join(
        [
            f"## {d['name']}  (k={k:g}, zeta={z:g})  {d['note']}",
            f"overshoot {d['overshoot_pct']}%  peak {d['peak_ms']} ms  settle(1%) {d['settle_1pct_ms']} ms  settle(0.1%) {d['settle_0_1pct_ms']} ms",
            f"Compose        spring(dampingRatio = {z:g}f, stiffness = {k:g}f)",
            f"Android Views  SpringForce().setStiffness({k:g}f).setDampingRatio({z:g}f)",
            f"SwiftUI        .spring(response: {r:.3f}, dampingFraction: {z:g})  // iOS17+: .spring(duration: {r:.3f}, bounce: {b:g})",
            f"UIKit          UISpringTimingParameters(mass: 1, stiffness: {k:g}, damping: {c:g}, initialVelocity: .zero)",
            f"Flutter        SpringDescription.withDampingRatio(mass: 1, stiffness: {k:g}, ratio: {z:g})",
            f"Reanimated     withSpring(v, {{ mass: 1, stiffness: {k:g}, damping: {c:g} }})",
            f"Motion/Framer  {{ type: 'spring', stiffness: {k:g}, damping: {c:g}, mass: 1 }}",
            f"CSS            transition: transform {d['css_duration_ms']}ms {d['css_linear']};",
        ]
    )


def markdown_table(rows: list[dict]) -> str:
    out = [
        "| Token | k | zeta | Overshoot | Settle 1% | Settle 0.1% | SwiftUI response / bounce | Damping coeff. c | Use |",
        "|---|---:|---:|---:|---:|---:|---|---:|---|",
    ]
    for d in rows:
        out.append(
            f"| `{d['name']}` | {d['stiffness']:g} | {d['damping_ratio']:g} | {d['overshoot_pct']}% | "
            f"{d['settle_1pct_ms']} ms | {d['settle_0_1pct_ms']} ms | {d['response_s']:.3f} s / {d['swiftui_bounce']:g} | "
            f"{d['damping_coefficient']:g} | {d['note']} |"
        )
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--token", help="built-in token name (see --list)")
    parser.add_argument("--stiffness", type=float)
    parser.add_argument("--damping-ratio", type=float)
    parser.add_argument("--mass", type=float, default=1.0)
    parser.add_argument("--table", action="store_true", help="print a Markdown table of all built-in tokens")
    parser.add_argument("--css", action="store_true", help="with --table: also print CSS linear() for each token")
    parser.add_argument("--css-only", action="store_true", help="print only the CSS transition value")
    parser.add_argument("--json", action="store_true", help="print all built-in tokens as JSON")
    parser.add_argument("--list", action="store_true", help="list built-in token names")
    args = parser.parse_args()

    if args.list:
        for name, (k, z, note) in TOKENS.items():
            print(f"{name:24s} k={k:<7g} zeta={z:<5g} {note}")
        return

    if args.json or args.table:
        rows = [describe(n, Spring(k, z), note) for n, (k, z, note) in TOKENS.items()]
        if args.json:
            print(json.dumps(rows, indent=2))
            return
        print(markdown_table(rows))
        if args.css:
            print()
            for d in rows:
                print(f"--spring-{d['name']}: {d['css_linear']}; /* {d['css_duration_ms']}ms */")
        return

    if args.token:
        if args.token not in TOKENS:
            raise SystemExit(f"Unknown token '{args.token}'. Use --list.")
        k, z, note = TOKENS[args.token]
        d = describe(args.token, Spring(k, z, args.mass), note)
    elif args.stiffness is not None and args.damping_ratio is not None:
        d = describe("custom", Spring(args.stiffness, args.damping_ratio, args.mass))
    else:
        parser.print_help()
        return

    if args.css_only:
        print(f"{d['css_duration_ms']}ms {d['css_linear']}")
    else:
        print(platform_snippets(d))


if __name__ == "__main__":
    main()
