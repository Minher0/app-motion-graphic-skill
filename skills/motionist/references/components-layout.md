# Components and adaptive layout

Anatomy and dimensions of Metrolist's main components, and the rules that choose layouts and
navigation for any window. Motion for these components is in `components-motion.md`.

## Contents

1. Window size classes
2. Navigation suite selection
3. Panes, content width and hinges
4. Insets, system bars and windows
5. App bars and headers
6. Navigation components
7. Mini-players
8. The full player
9. Lists and rows
10. Grids, carousels and shelves
11. Collection pages
12. Search
13. Sheets, menus, dialogs, snackbars
14. Loading and empty states
15. Checklist

---

## 1. Window size classes

Choose layouts from the **container's** size, never from orientation or device type.

| Width class | Range | Height class | Range |
|---|---|---|---|
| Compact | < 600 dp | Compact | < 480 dp |
| Medium | 600-839 dp | Medium/Expanded | >= 480 dp |
| Expanded | 840-1199 dp | | |
| Large | 1200-1599 dp | | |
| Extra-large | >= 1600 dp | | |

- Every screen reads the breakpoint of the space *it* has (inside a pane or next to a rail),
  e.g. `BoxWithConstraints { maxWidth.widthBreakpoint }`.
- Avoid raw dp thresholds for layout decisions; component fit checks (does a wide search
  field fit?) may keep their own sizes.

## 2. Navigation suite selection

- **Compact width -> bottom navigation bar.** Every other width (including a short landscape
  phone) -> navigation rail. Tabletop posture keeps a bar on the flat half.
- Options on top: force bottom navigation; **slim** navigation (all labels hidden, 56 dp
  content height, names and selected state kept for screen readers); a **floating** pill bar
  variant; a **wide rail** (96 dp collapsed / 220 dp expanded with labels).
- Desktop-like mode (desk mode, or large window with a mouse): desktop player bar once the
  smallest width reaches 600 dp; landscape phones keep the mobile mini-player even with a
  pointer.
- Launch destination is configurable; Back at the start destination requires a second Back
  within 2 s to exit (leaving the start destination, expanding the player or pausing clears
  the pending confirmation).

## 3. Panes, content width and hinges

- **Content max width 1400 dp** (desktop content pane 1200 dp), centered.
- Two co-planar panes when the container is **expanded or wider**, or **medium with compact
  height** (landscape phone/foldable). Otherwise stack.
- Pane recipes: fixed **360 dp** pane + flexible pane, or an even split; **24 dp** between
  panes; neither pane narrower than **280 dp**.
- Hinge-aware: when a separating vertical hinge crosses the row (book posture), the panes
  meet at the hinge, provided each side keeps 280 dp.
- Used for settings (list + detail), album/playlist headers (header pane + tracks),
  Listen Together, and their loading placeholders.
- Home prefers **horizontal shelves** from medium width or at compact height; compact
  portrait uses grids that fill the width. Library grids use a fixed column count only at
  compact width and add columns of the same cell size above it.

## 4. Insets, system bars and windows

- Draw edge to edge; pad content with safe-drawing insets; keep sheet drags out of the
  mandatory system-gesture inset at the bottom.
- Bottom padding for scrolling content = max(nav bar, safe drawing, gesture insets) + the
  mini-player/floating bar height, so the last item can scroll above them.
- The full player controls the status-bar icon color while visible (from its foreground);
  release the override on collapse, PiP or pause.
- Desktop windows on Android (mouse/trackpad, Android 15+): search and account menu live in
  the transparent caption bar; reserve the system app-menu and window-control bounds.

## 5. App bars and headers

- **Collapsing title bar** (settings, history, statistics, about): Material large flexible
  app bar for height/fling/background plus one custom-placed title (`components-motion.md`
  section 10). Collapsed height = max(M3 collapsed height, titleLarge line height + 16 dp);
  expanded = collapsed + displaySmall line height + 16 dp.
- **Detail pages** (album, playlist): 64 dp top row with a back button (start, 8 dp inset)
  and a More button (end), content padded 64 dp below; cover editing in the top bar menu.
- **Selection mode** replaces the top row (Close, count, Select all, More) - no floating
  bottom toolbar.

## 6. Navigation components

| Component | Anatomy |
|---|---|
| Bottom bar | Material short navigation bar; selected icon filled, unselected outlined, icon swap animated; labels unless slim |
| Floating bar | pill 64 dp, `surfaceContainer`, 6 dp shadow, items 48 dp tall pills (16 dp horizontal padding), selected item `secondaryContainer` with icon + label, others label only; separate 64 dp search circle 12 dp apart; 16 dp side margins, 8 dp vertical |
| Rail | Material navigation suite rail; wide rail 96/220 dp with labels; selected icon pops in |
| Tabs/filters | chips rows (32 dp chips, 8 dp gaps) and connected button groups |

## 7. Mini-players

| Variant | Spec |
|---|---|
| Standard | full-width card 64 dp, 16 dp corners, `surfaceContainer` (or solid black, artwork gradient, blurred artwork 60 dp), progress arc around play (alpha 1 playing / 0.5 paused), title marquee after 10 s |
| Modern | pill (radius = height / 2), height >= 66 dp and >= 16 sp + 14 sp + 18 dp, 12 dp horizontal margins, 6 dp above the navigation |
| Expressive | 64 dp, 32 dp squircle (60 % smoothing), `primaryContainer`, 3 dp shadow; 44 dp artwork (circle or spinning cookie; 38 dp inside a 54 dp wavy progress ring, track 25 %); title 15 sp SemiBold / artist 13 sp at 70 %; up to half the width for buttons (8 dp gaps; play = `primary` filled, others `onPrimary` with `primary` icon); configurable buttons (previous, play/pause, next, like, subscribe, add to playlist); optional artwork-as-play-button |
| Desktop | bottom bar player with seek bar and controls |

All variants: tap expands, horizontal swipe skips (with threshold and haptic), D-pad Enter
expands, video can render in the artwork slot (cropped).

## 8. The full player

- Layout families: portrait (classic, vintage, modern control styles), landscape (artwork
  392 dp max, 28 dp horizontal / 20 dp vertical padding), tablet (lyrics drawer takes half the
  width), full-screen artwork, TV.
- Artwork: 12 dp corners, swipeable between neighbours (32 dp gap), double-tap seek zones,
  seek feedback badge, optional animated cover/canvas video.
- Metadata: title (marquee continuously in the expanded player) + artist line; crossfaded
  together on track change; colors sampled over full-screen artwork.
- **Seek bar: stock Material 3 slider** in the default style (themed colors only); wavy or
  squiggly variants are separate options. Time labels beneath.
- Transport row: connected previous / play-pause / next (96 dp tall).
- Action groups: connected button groups (lyrics expand, more...), Screen-blended over dark
  artwork backgrounds.
- Queue: peek 64 dp at the bottom, opens as a sheet over the player; queue rows inset 12 dp,
  4 dp gaps, 12 dp corners; bottom content blurred (95 dp) under controls.
- Backgrounds: see `media-ambient.md`.

## 9. Lists and rows

| Row | Anatomy |
|---|---|
| Song row | min 56 dp, 8 dp padding, 48 dp artwork (36 dp when numbered) with 12 dp gap, title bodyLarge Medium (Bold when current), subtitle bodySmall with " • " separators, trailing menu; disabled 38 %; current = pill + cookie art + `primaryContainer` |
| Queue row | `surfaceContainer` (selected `primaryContainer`), 12 dp corners -> pill when current, drag handle, swipe to remove, duration |
| Grouped list item | 16 dp outer / 4 dp inner corners, 3 dp gaps, current -> pill |
| Settings row | 16 dp padding, 24 dp icon in a 32 dp box + 16 dp gap, title bodyLarge, description bodyMedium `onSurfaceVariant` + 2 dp, trailing content (switch/value) 8 dp; segmented 20/5 dp corners, 4 dp gaps; toggle rows are `Role.Switch` |
| Menu row | card `surfaceContainerHigh`, 20 dp horizontal / 16 dp vertical padding, icon + 16 dp, titleMedium + bodyMedium description, 2 dp gaps, groups 20/5 dp corners |

## 10. Grids, carousels and shelves

- Grid tiles: square artwork (12 dp corners, 4 dp inset), caption below with reserved
  height (`4 dp + 44 sp (56 sp large text) + 8 dp safe space`), artists use expressive polygon
  avatars, podcasts circles.
- Columns from available width and the chosen tile size (small 104 dp / big 128 dp); speed
  dial fits ~160 dp tiles, never fewer than two columns, paged.
- Carousels: Material multi-browse carousel for hero shelves; 115 dp items, 5 dp spacing
  (12 dp wide), 12 dp corners; no horizontal scrollbars; desktop rows get previous/next
  buttons, Shift+wheel, trackpad and drag scrolling.
- Shelf titles 50-60 dp tall rows; section headers (headlineLarge Bold `primary`) after a
  divider with 16 dp above and 8 dp below.

## 11. Collection pages (album, playlist)

- Compact: full-width square cover (28 dp corners) -> 16 dp -> info card
  (`surfaceContainerHigh`, 20 dp corners, 16 dp padding) -> 16 dp -> actions.
- Medium: cover (min(256 dp, 40 % of width minus paddings, 40 % of viewport height)) beside the
  info card, 24 dp apart.
- Wide: two panes, header pane scrolls independently.
- Actions: a connected **ButtonGroup** with Shuffle (left) and Play all (right), icon + label,
  equal weights, ellipsized labels; a Like toggle at the end for albums and non-editable remote
  playlists; buttons disappear when the list is empty. No playback FABs; editable playlists
  get an "Add song" extended FAB.
- Sort row with the search button at its end, aligned with the cover and info card.
- Margins 16 dp single-column, 24 dp at the outer edges of the wide layout.

## 12. Search

- Compact search field: 46 dp pill, `surfaceContainerHighest` at 85 %, 18 dp leading icon,
  10 dp gap, bodyMedium placeholder hidden from semantics, 16 dp padding; expands from its
  icon button (`transitions.md` section 8).
- When the keyboard opens, reveal enough results below the field (bring into view).

## 13. Sheets, menus, dialogs, snackbars

- Modal bottom sheets: top corners 32 dp, drag handle, one scrim, predictive back, pages inside
  animate both ways.
- Menus: touch opens a sheet, mouse opens a cursor menu (same model and renderer). Exterior
  28 dp, groups 20 dp, items 8 dp; descriptions wrap to stay fully visible.
- Popups/dialogs: scale 0.95 + fade, anchored to the trigger (8 dp gap), flip at edges,
  level-3 tonal elevation for the player menu on desktop.
- Snackbars share the animated color scheme; success messages appear only after completion.

## 14. Loading and empty states

- Skeleton per screen type (home, collection) that mirrors the final layout.
- Indeterminate: expressive `LoadingIndicator`; contained variant over images.
- Background refresh: small top-centered indicator that does not shift content.
- Empty/missing: short message (`bodyLarge`, secondary color) as a polite live region, plus
  an action when one exists.

## 15. Checklist

- [ ] Layout chosen by window size class of its container; content capped at 1400 dp.
- [ ] Bottom bar only at compact width; rail otherwise; slim/floating options consistent.
- [ ] Two panes from expanded (or medium + compact height), 360/24/280 dp rules, hinge-aware.
- [ ] Edge-to-edge with correct insets; scroll content clears the mini-player and nav.
- [ ] Rows/cards/menus use the anatomy above (sizes, paddings, corners, gaps, roles).
- [ ] Default seek bar is the stock Material slider.
