# Agent instructions

This repository *is* the app-motion-design skill set: a Metrolist-grade motion and UI/UX
design standard packaged for Claude Code (plugin + skills) and for any other coding agent
(this file). The block below is the portable standard; `install.sh` copies it into other
projects with the right paths.

<!-- app-motion-design:begin -->
## UI, motion and UX standard (always on)

This project follows the **app-motion-design** system, a Metrolist-grade motion and UI/UX
standard (Material 3 Expressive). Apply it to every change that touches user-facing UI:
screens, components, styles, animations, transitions, gestures, loading states, theming,
layout and accessibility, in any stack.

**Before writing UI code**, read `skills/app-motion-design/SKILL.md`, then the reference
that matches the task in `skills/app-motion-design/references/` (transitions, gestures,
components, media, design system, accessibility, performance) and the platform file for this
stack (`platform-compose.md`, `platform-swiftui.md`, `platform-web.md`,
`platform-flutter.md`, `platform-react-native.md`). Convert springs with
`python3 skills/app-motion-design/scripts/spring_tokens.py --token <name>`.

**Non-negotiables**
1. Spatial motion (position, size, scale, shape) uses springs: fast (zeta 0.6, k 800), default
   (0.8, 380), slow (0.8, 200). Opacity/color use critically damped springs: 3800 / 1600 / 800.
   Chrome (nav bars) uses (0.9, 700). No linear tweens on movement, no bounce on opacity.
2. Retarget from the current value and velocity; never restart from the start; guard async
   animations with cancellation/generation counters; release guards in `finally`.
3. Gestures track the finger 1:1, commit by velocity first (sheet 250 px/s, pager 500 px/s)
   then distance, and hand the release velocity to the settling spring.
4. Continuity: shared elements and container morphs for things that persist; pages scale-fade
   from 0.96 (0.8 from the tap origin for hero opens); popups scale from 0.95 at their trigger
   and stay mounted until their exit ends; block input on entering/leaving content.
5. Never flash: keep previous image/text/palette until the next is ready; fade in only
   network loads (220 ms), not cache hits; crossfade full-screen imagery linearly (500 ms).
6. Reduced motion / animation scale 0: snap transitions, stop decorative loops, keep
   functional feedback. Media-synced motion stays on the media clock.
7. Performance: animate transform/opacity, read animated values in the draw/layer phase,
   gate loops on visibility and lifecycle, step decorative loops at 20 fps on a shared clock.
8. Feedback: press = shape morph or 0.98 scale + 8 % state layer; semantic haptics
   (PRESS, TOGGLE, CONFIRM, DRAG_START, DRAG_SNAP, SEGMENT_TICK) behind one user setting.
9. Design: color roles only (container/onContainer, surface levels), contrast validated
   (text >= 4.5:1, controls >= 3:1); M3 type scale with Bold display/headline and SemiBold
   titles; shapes 16/20/24/28/32 dp with pills for current/selected; 4/8 spacing grid;
   48 dp targets; layouts by window size class (bottom bar < 600 dp, rail otherwise, two
   panes from 840 dp, content max width 1400 dp).
10. Accessibility: stateDescription/live regions for animated states, focus restored after
    transitions, keyboard focus ring drawn inside bounds, gesture alternatives, RTL mirrored.

**Done checklist**: interrupt and reverse every new animation; test reduced motion, slow
animations, keyboard, screen reader, 200 % font, RTL, light/dark; confirm no per-frame layout.

**Auditing**: to audit or score existing UI, follow
`skills/motion-audit/SKILL.md` (scanner: `python3 skills/motion-audit/scripts/motion_scan.py <path>`).
<!-- app-motion-design:end -->

## Working on this repository

- Skills live in `skills/<name>/SKILL.md` with references in `skills/<name>/references/`.
  Keep each `SKILL.md` under 500 lines and its `description` under 1024 characters.
- Every number in the references must come from the Metrolist source or the Material 3
  tokens it uses; mark derived guidance (platform translations) as such. Regenerate spring
  conversions with `python3 skills/app-motion-design/scripts/spring_tokens.py --table --css`.
- After changing the scanner, run it on a real project and on a fixture with known smells:
  `python3 -I skills/motion-audit/scripts/motion_scan.py <path>`.
- Keep `templates/agents-block.md`, `AGENTS.md` and `hooks/always-on.md` consistent when the
  doctrine changes, then rebuild `dist/` with `scripts/package.sh`.
