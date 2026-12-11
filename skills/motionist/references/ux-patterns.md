# UX patterns

Interaction rules that make Metrolist predictable: how surfaces are chosen, how actions are
offered, how state survives, how feedback is given. They are stack-independent.

## Contents

1. Input-aware presentation
2. Menus and actions
3. Selection mode
4. Primary actions: header groups vs FAB
5. Feedback, confirmation and errors
6. Loading, empty, offline
7. State preservation and navigation
8. Persistent player architecture
9. Preferences: curated styles, sensible defaults
10. Copy and localization
11. Restricted states (guests, permissions, unavailable items)
12. Checklist

---

## 1. Input-aware presentation

The same feature is presented according to the input that invoked it, not the device:

| Input | Presentation |
|---|---|
| Touch | bottom sheets, swipe gestures, large targets |
| Mouse / trackpad | cursor-positioned menus (right-click), hover states, hand cursor, previous/next buttons on carousels, Shift+wheel horizontal scroll |
| Keyboard | focus rings, Enter/Space activation, arrow navigation, shortcuts |
| D-pad / TV remote | focus groups, focus restoration, "move" modes for reordering via remote, menus on Right/Menu keys |

A mouse press on a list item opens a cursor menu even on an Android tablet; a touch press
opens a sheet even on a large screen.

## 2. Menus and actions

- **One model, several renderers**: menu content is defined once (items, groups, enabled
  state) and rendered as a sheet, a cursor menu or a TV menu by the host.
- **Missing capability = hidden action**: if the host cannot perform an action (no callback),
  the action is not shown at all. Do not litter menus with permanently disabled items.
- **But keep items manageable**: unavailable content (e.g. an episode that cannot play)
  stays visible; playback/queue/download actions are disabled while removal and sharing
  remain.
- **Grouping and order**: primary row of quick actions at the top (play next, radio, add to
  playlist, share...), then navigation (view artist/album, details), then library and
  download actions, then settings-like actions (equalizer, sleep timer, tempo/pitch).
- Rows share haptics (PRESS), focus rings and popup anchoring; descriptions wrap to the menu
  width rather than truncating.
- Group shapes: first/last/only items match the group's outer corners; inner corners small.
- Anchored menus open 8 dp from their trigger, flip above/below or left/right at window
  edges, and scroll inside the larger available space when tall.
- Keep the selected item composed while the menu dismisses so the exit animation can finish.
- Hand-offs (menu -> dialog -> editor): keep the parent alive until the next surface is
  shown; close the player menu before opening a full editor on phones; closing the editor
  returns to the player.

## 3. Selection mode

- Enter with long press (or a checkbox affordance in lists that support it).
- The top row is **replaced** by a selection bar: Close, selected count, Select all, More.
  More opens a sheet with the full action set. No floating bottom toolbar.
- Containers keep their shape and dimensions (the queue keeps its rounded header container;
  only its content swaps to selection controls).
- While selecting: disable swipe-to-remove and drag reorder; tapping toggles selection;
  states are announced ("Select track X by Y" / "Deselect...").

## 4. Primary actions: header groups vs FAB

- Collection pages put **Shuffle | Play all** in a connected button group under the header
  (equal widths, icon + label). No playback FAB duplicates them.
- An extended FAB is used only for a creation action that has no header slot (Add song to an
  editable playlist). It collapses its label on scroll and hides near the list end or during
  search, and respects player/navigation padding.

## 5. Feedback, confirmation and errors

- Immediate visual feedback on press (shape morph/scale/state layer) + semantic haptic.
- **Confirm only real success**: show "Copied" after the clipboard write completed; show a
  cover-change success after the selected operation finished.
- **Confirm destructive actions** that cannot be undone (delete playlist, delete upload);
  prefer reversible actions (swipe-to-remove from queue) without confirmation.
- Errors: say what failed and keep the user's state (a clipboard permission denial shows an
  error and keeps the Share icon; a failed palette keeps the old colors; a failed cover keeps
  the old cover or falls back to a neutral placeholder).
- Toggle actions (like, subscribe) update optimistically with the toggle haptic and reconcile
  with the backend; celebrate rare successes lightly (subscribe confetti).

## 6. Loading, empty, offline

- First load: skeleton that matches the final layout; no spinner in the middle of a blank
  screen when the layout is known.
- Reload with content present: keep the content; small top-centered progress; never shift
  the header or the list.
- Show transient indicators only after ~300 ms.
- Empty states: one short sentence and, where possible, the action that fixes it.
- Offline: use retained downloads/caches (covers retained with stable keys, verified cache
  entries) and degrade quietly instead of failing loudly.

## 7. State preservation and navigation

- Each destination keeps its UI state (scroll, expanded sections, filters) when navigating
  away and back, and across configuration changes.
- Back restores; Forward (desktop) re-opens with the saved state; new navigation discards the
  forward history.
- Abandoned screens release their loaders and collectors; long operations that must finish
  (playlist edits, downloads) run in an app-level scope.
- After overlays close, focus returns to the control that opened them.
- Start-destination Back requires a second Back within 2 s to exit.

## 8. Persistent player architecture

- The player is a **persistent sheet** above all navigation: collapsed mini-player on every
  screen, expanded full player on demand, dismissed when nothing is loaded.
- The queue is a sheet *inside* the player; lyrics are a mode of the player (with a full-screen
  lyrics variant); menus and dialogs open above the player.
- Opening the player from a notification or a "now playing" button expands the same sheet
  (no separate route), so Back collapses it.
- Expanding the player clears focus and the keyboard; collapsing restores the underlying
  page's state untouched.

## 9. Preferences: curated styles, sensible defaults

Metrolist exposes **styles**, not raw numbers: player background (solid, gradient, animated
gradient, blurred, liquid), mini-player type (standard, modern, expressive), lyrics animation
(Apple, Braccato, Expressive, Simple, None), palette style, swipe sensitivity, haptics on/off,
"UI enhancements" (larger radii, polygon avatars) on/off. Defaults are the most broadly
legible choice (Dynamic palette, swipe enabled, haptics on). When you add customization,
offer a handful of designed variants and keep each one fully polished.

## 10. Copy and localization

- No hard-coded UI strings; all text comes from resource catalogs with plurals.
- Locale comes from user settings or the system - never a silent English or country fallback.
- Respect text direction, number and date formats; reserve space for longer translations
  (labels ellipsize, buttons share width by weight).
- Labels are short verbs or nouns ("Shuffle", "Play all", "Add song"); descriptions explain
  consequences only where needed.

## 11. Restricted states

- Guests in shared sessions (Listen Together) cannot control playback: transport controls are
  replaced (mute instead of pause), swipes are disabled, and restricted actions are hidden.
- Permission-gated actions explain the requirement at the moment of use, not up front.
- Unavailable items remain visible but cannot start playback; their row is dimmed (38 %).

## 12. Checklist

- [ ] Presentation follows the input (touch -> sheet, mouse -> cursor menu, keys -> focus).
- [ ] Menus come from one model; unavailable capabilities hidden; groups ordered.
- [ ] Selection mode replaces the top bar; gestures disabled while selecting.
- [ ] No duplicate primary actions (header group vs FAB).
- [ ] Success only after completion; destructive actions confirmed; errors keep state.
- [ ] Skeletons for first load; non-shifting refresh; delayed transient indicators.
- [ ] UI state survives navigation and rotation; focus returns after overlays.
- [ ] Strings localized; no hard-coded locale fallbacks.
