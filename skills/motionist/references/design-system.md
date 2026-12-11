# Design system: color, type, shape, space, surfaces, icons

The visual language behind Metrolist: Material 3 Expressive, tonal, rounded, content-driven.
Use these tokens as the default for new UI; when a product has a brand, keep the roles and
the ratios and swap the seed color, fonts and (proportionally) the shape scale.

## Contents

1. Character
2. Color roles and how they are used
3. Where the seed comes from
4. Palette styles and generation
5. Legibility validation
6. Dark, light and pure black
7. Typography
8. Shape scale and expressive shapes
9. Spacing and sizing
10. Density scaling
11. Surfaces, elevation and scrims
12. Iconography
13. Imagery
14. Adapting to a brand

---

## 1. Character

- **Tonal, not flat or skeuomorphic**: hierarchy comes from tonal surface levels and
  container colors, not from borders or heavy shadows.
- **Rounded and friendly**: medium-to-large radii everywhere, pills for "current"/selected,
  organic polygon shapes (cookie, sunny, clover) as accents.
- **Content-driven**: the album art can recolor the entire app.
- **Bold hierarchy**: heavier weights than stock Material for display, headline and title.
- **Quiet chrome**: navigation and toolbars recede (surface containers), content and the
  primary action carry color.

## 2. Color roles

Never hard-code colors in components; use roles so dynamic color, dark mode and contrast work.

| Role pair | Metrolist usage |
|---|---|
| `primary` / `onPrimary` | main play button, active progress, focus ring, links, section titles (Home shelf chip headers in headlineLarge Bold primary), settings group titles |
| `primaryContainer` / `onPrimaryContainer` | the **current** item (row, grouped item), selected items, transport side buttons, Expressive mini-player container, current-song indicator badge |
| `secondaryContainer` / `onSecondaryContainer` | navigation indicator (selected tab pill), filled tonal buttons, selected search circle |
| `tertiary` | accents in celebrations (confetti with primary/secondary/tertiary) |
| `surface`, `background` | screen background |
| `surfaceContainerLow..Highest` | cards, list rows (`surfaceContainer`), settings rows (`High`, pressed `Highest`), menu cards (`High`), info cards (`High`), skeleton blocks (`Highest`), search field (`Highest` 85 %) |
| `onSurface`, `onSurfaceVariant` | primary text; secondary text/icons, settings descriptions |
| `outline`, `outlineVariant` | dividers, rare borders |
| `error` / `errorContainer` | destructive affordances (swipe-to-delete background 50 % -> 100 %) |
| `scrim` | modal scrims |

Text color in a row derives from its container (`content = onX` of the container), and
secondary text is either `onSurfaceVariant`/`secondary` or the content color at 70 %.

## 3. Where the seed comes from

In priority order, depending on settings:
1. **Custom color** picked by the user (when Material You is off).
2. **Artwork seed** of the current song ("song artwork colors"), extracted as described in
   `media-ambient.md` section 6. Keep the current scheme until the new seed is ready.
3. **System dynamic color** (wallpaper on Android 12+, Samsung wallpaper palettes, Windows
   accent on desktop only when a system palette is requested and no artwork seed is active).
4. **Default seed** `#6750A4` (M3 baseline purple). Grayscale artwork falls back to Google
   Blue `#4285F4`.

## 4. Palette styles and generation

- Generate schemes with Material's dynamic color engine (MaterialKolor / material-color-
  utilities) from the seed, the dark flag, a palette style and a contrast level.
- Styles: TonalSpot (default), Vibrant, Expressive, Rainbow, FruitSalad, Monochrome, Neutral,
  Content, and **Dynamic**: for artwork seeds choose by chroma (< 24 Neutral, < 48 TonalSpot,
  otherwise Vibrant; Google-Blue fallback -> Monochrome), for other seeds TonalSpot.
- Use the latest spec version (Metrolist: `SPEC_2025` for TonalSpot, Vibrant, Expressive,
  Neutral) which corrects Expressive primaries for warm and pale seeds.
- Feed the accessibility **contrast level** (0..1) from the system setting into generation.
- Main window, player, dialogs and snackbars share **one** animated scheme.

## 5. Legibility validation

Generated palettes can fail for extreme seeds. Validate before use:

```
text pairs   >= 4.0 : onSurface/surface, onBackground/background, onSurface/surfaceContainerHighest,
                      onPrimary/primary, onPrimaryContainer/primaryContainer,
                      onSecondaryContainer/secondaryContainer
control pairs >= 2.5: onSurfaceVariant/surface, primary/surface
polarity      dark theme => surface darker than onSurface (and vice versa)
all roles opaque and finite
```

If any check fails, regenerate from the default seed with the same style. (4.0/2.5 are floors
that tolerate rounding; aim for WCAG 4.5/3.)

## 6. Dark, light and pure black

- Dark/light follows the system by default ("Auto"); publish the resolved mode to shared
  settings before resolving palettes.
- **Pure black** option for OLED: `surface`, `background`, `surfaceDim/Bright`,
  `surfaceVariant` and every `surfaceContainer*` become `#000000`. Components that rely on
  container contrast (settings rows) then use tonal elevation
  (`surfaceColorAtElevation(6 dp)`, 12 dp when pressed) so they stay visible.
- Light theme over artwork: white washes and dark controls (Liquid), light controls for video.

## 7. Typography

System font family resolved **per locale** (CJK and other scripts get the right glyph
variants); the `TextStyle` carries the app locale list.

| Style | Size / line height | Weight | Letter spacing |
|---|---|---|---|
| displayLarge | 57 / 64 | Bold | -0.25 |
| displayMedium | 45 / 52 | Bold | 0 |
| displaySmall | 36 / 44 | Bold | 0 |
| headlineLarge | 32 / 40 | Bold | 0 |
| headlineMedium | 28 / 36 | Bold | 0 |
| headlineSmall | 24 / 32 | Bold | 0 |
| titleLarge | 22 / 28 | SemiBold | 0 |
| titleMedium | 16 / 24 | SemiBold | 0.15 |
| titleSmall | 14 / 20 | SemiBold | 0.1 |
| bodyLarge | 16 / 24 | Normal | 0.5 |
| bodyMedium | 14 / 20 | Normal | 0.25 |
| bodySmall | 12 / 16 | Normal | 0.4 |
| labelLarge | 14 / 20 | Medium | 0.1 |
| labelMedium | 12 / 16 | Medium | 0.5 |
| labelSmall | 11 / 16 | Medium | 0.5 |

Usage map:
- Large collapsing screen title: displaySmall -> titleLarge (emphasized weight).
- Home section headers: headlineLarge Bold in `primary`, preceded by a divider.
- List rows: title bodyLarge **Medium** (Bold when current), subtitle bodySmall with " • "
  separators.
- Settings rows: title bodyLarge Normal, description bodyMedium `onSurfaceVariant`; group
  header titleSmall Medium `primary`.
- Menu rows: titleMedium + bodyMedium `onSurfaceVariant`.
- Navigation labels: labelLarge Medium.
- Expressive mini-player: title 15 sp SemiBold, letter spacing -0.2; artist 13 sp at 70 %.
- Lyrics: user-sized main line; secondary lines (translation, romanization) 0.64 x;
  background vocals 0.62 x (their romanization 0.48 x); line height = size x user line
  spacing, trimmed and centered; font ligatures disabled.

## 8. Shape scale and expressive shapes

| Token | Radius |
|---|---|
| extraSmall | 16 dp |
| small | 20 dp |
| medium | 24 dp |
| large | 28 dp |
| extraLarge | 32 dp |

Component shapes:

| Component | Shape |
|---|---|
| Card | 20 dp |
| Bottom sheet | top corners 32 dp |
| Menu exterior / menu group / menu item | 28 / 20 / 8 dp |
| Segmented groups (settings, menus) | outer 20 dp, inner 5 dp (lists: 16 / 4) |
| List row (queue) | 12 dp; current -> pill |
| Small thumbnail / thumbnail / album art | 8 / 12 / 32 dp ("enhanced"; legacy 4 / 6 / 16) |
| Grid cell, carousel item | 12 dp |
| Collection cover / info card | 28 dp (20 dp wide layout; 16 dp medium) / 20 dp |
| Player artwork | 12 dp |
| Search field | pill (exterior 24 dp, items 6 dp in results) |
| Mini-player | 16 dp (standard), pill (modern), 32 dp squircle with 60 % corner smoothing (expressive) |
| Navigation indicators, chips, transport side buttons, FAB-like circles | pill / circle |
| Current song artwork | 9-sided cookie |
| Artist avatars | one of Sunny, Cookie 4/6/7/9/12, Clover 8, Puffy, Bun, chosen and rotated (multiples of 45 deg) deterministically from the artist id, fitted to the bounds |
| Podcast avatars | circle |

Rules:
- Containers that hold other rounded things: inner radius ~= outer radius - padding
  (concentric corners) so nested shapes look parallel. (General guidance.)
- Shapes communicate state (play = pill when paused, rounded square when playing; current
  item = pill/cookie). Animate the change on spatial springs.
- Use polygon shapes as accents for identity (avatars, current item), not for every image.

## 9. Spacing and sizing

Spacing tokens: **4, 8, 16, 24, 32, 48 dp** (xxs..xl).

| Element | Value |
|---|---|
| Screen margin | 16 dp compact, 24 dp at wide outer edges |
| Collection header padding | 16 dp horizontal, 8-16 dp vertical; artwork-to-card gap 16 dp (24 dp beside) |
| List item | 64 dp nominal (min 56), thumbnail 48 dp (36 numbered), 12 dp gap after art, 8 dp row padding |
| Segmented list gaps | 2-4 dp between rows (queue 4, grouped 3, menus 2, settings 4) |
| Grid | tile spacing 6 dp, row spacing 12 dp, thumbnails 104 / 128 dp, speed-dial target 160 dp, cell inset 4 dp |
| Carousel | item 115 dp, spacing 5 dp (12 dp wide), corner 12 dp |
| Mini-player | 64 dp (modern 66+, expressive 64), horizontal padding 12 dp, 6 dp above the nav bar |
| Floating nav | bar 64 dp, items 48 dp, 8 dp padding, 4 dp between items, 12 dp to the search circle |
| Wide rail | 96 dp collapsed, 220 dp expanded |
| Touch target | 48 dp; icons 24 dp (20 compact, 18 small, 16 inside badges) |
| Transport | 96 dp tall, play min width 160 dp, 8 dp gaps (6 compact) |
| Dialog/menus | 8 dp gap from the trigger |

## 10. Density scaling

Metrolist adapts density (not just layout) on unusual windows:
- Optional landscape scaling: x1.05 from 600 dp smallest width, x1.10 from 720, x1.15 from
  840.
- Small screens scale down toward a 360 dp baseline (minimum x0.85) while **compensating the
  font scale** so the user's text size is unchanged.
- An optional user density scale multiplies both.

## 11. Surfaces, elevation and scrims

- Surface hierarchy: background/surface < `surfaceContainerLow` < `surfaceContainer` (rows,
  nav bar) < `surfaceContainerHigh` (cards, settings rows, menus) < `surfaceContainerHighest`
  (pressed rows, skeletons, search fields).
- Shadows only for elements that float above content: Expressive mini-player 3 dp, floating
  navigation 6 dp; the player sheet's shadow fades out as it expands.
- Scrims: modal default; artwork scrims 30 % (blurred background), 50 % while the blur is
  pending, 60 % for landscape controls and active thumbnail overlays, 20 % over gradients,
  45 % behind a loading indicator on artwork.
- Hover/press state layer: content color at 8 % over the container.
- Disabled: 38 %.

## 12. Iconography

- Material Symbols, weight 400, grade 0, optical size 24; generated into vector assets from
  a pinned revision.
- Outlined for unselected/default, Filled (outlined with fill) for selected tabs and active
  states, Rounded for transport controls (play, pause, skip). Keep "favorite border" hollow.
- Auto-mirrored variants for directional icons (back arrow, etc.).
- Sizes: 24 dp standard, 20 dp compact controls, 18 dp search/small chips, 16 dp in badges.
- Status badges (explicit, downloaded, liked) keep consistent sizes and colors.

## 13. Imagery

- Covers: square center crop; video thumbnails without encoded letterboxing.
- Corner radii by context (see shape table); clip images to the container shape.
- Placeholder: neutral icon on `onSurfaceVariant`, never an empty white box.
- Animated covers: optional, visible-only, keep the static cover until the first frame.

## 14. Adapting to a brand

1. Keep the role names and where each role is used.
2. Replace the seed (brand color) and, if needed, the palette style (Vibrant for loud brands,
   Neutral for sober ones); keep legibility validation.
3. Replace font families but keep the weight logic (heavier titles than body) and scale.
4. Scale the shape tokens proportionally (e.g. a sharper brand: 8/12/16/20/24) but keep the
   relative jumps and the "pill for current/selected" signal.
5. Keep the spacing grid and component dimensions unless the brand system defines its own.
