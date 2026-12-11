# Motionist — motion & design UI/UX « niveau Metrolist »

Un système de **motion design et de design UI/UX** extrait de l'application
[Metrolist](https://github.com/MetrolistGroup/Metrolist) (client YouTube Music Material 3
Expressive pour Android, iOS et desktop, en Compose Multiplatform), condensé en deux
**skills** pour Claude et pour n'importe quel agent IA :

| Skill | Mode | Rôle |
|---|---|---|
| `motionist` | **toujours actif** | La doctrine complète : 16 lois, tokens exacts (ressorts, durées, easings, amplitudes, seuils), recettes de transitions, gestes, composants, médias, paroles synchronisées, performance, accessibilité, design system (couleurs, typo, formes, espacements, layout adaptatif), et traductions pour Compose, SwiftUI/UIKit, Web, Flutter et React Native. |
| `motionist-audit` | **commande** `/motionist-audit` | Audite une application existante : scanner statique multi-stack, grille de notation sur 100 (12 catégories), rapport avec preuves `fichier:ligne`, plan de correction priorisé, et mode `--fix` qui applique les corrections. |

Tout est préfixé **`motionist`** : tapez `/motionist` dans Claude Code pour voir les deux
commandes d'un coup (`/motionist` charge la doctrine à la demande, `/motionist-audit` lance
l'audit). Installées via le plugin, elles peuvent aussi s'afficher sous la forme
`/motionist:motionist` et `/motionist:motionist-audit`.

Toutes les valeurs viennent du code source de Metrolist ou des tokens Material 3 qu'il
utilise (vérifiés dans les sources `androidx.compose.material3`).

## Ce qui a été analysé

- **Système de motion** : `MotionScheme.expressive()` partout (ressorts spatiaux 0.6/800,
  0.8/380, 0.8/200 ; effets amortis critiques 3800/1600/800), ressort « chrome » 0.9/700,
  interpolation animée de tout le `ColorScheme`, échelle de durée système et reduce motion.
- **Navigation** : scale-fade 0.96, ouverture « expressive » 0.8 depuis le point touché,
  élément partagé de pochette avec morph du rayon et clipping en vol, back prédictif
  scrubbable, blocage des entrées pendant les transitions, popups 0.95 ancrées à leur bouton.
- **Lecteur** : mini-player → plein écran en un seul conteneur qui se morphe (bornes, rayon,
  couleur, ombre, fondus par moitié de progression), fling ±250 px/s, scroll imbriqué,
  hand-off de pochette, swipe entre pochettes (500 px/s, seuil 18–42 %, maintien jusqu'au
  chargement), double-tap seek, contrôles connectés qui « s'écrasent » (ressort 0.6/500).
- **Paroles** : horloge média monotone, anticipation 190 ms, auto-scroll FLIP en cascade avec
  ressort à pic + queue cosinus, profondeur de champ (0.97 → 0.85 selon la distance),
  balayage karaoké en dégradé, emphase des mots longs, flou progressif.
- **Fonds & médias** : flou d'artwork, dégradés extraits de la pochette (filtre des tons
  peau), fond « liquid » animé, crossfades linéaires pilotés par le crossfade audio,
  extraction de palette (Score), texte posé sur image avec échantillonnage de contraste.
- **Design UI/UX** : rôles de couleur tonals, couleur dynamique depuis la pochette avec
  validation de lisibilité, typographie M3 alourdie, échelle de formes 16–32 dp, groupes
  segmentés, formes expressives (cookie, squircle), espacements 4/8, densité adaptative,
  layouts par classes de taille de fenêtre, panneaux, focus clavier/TV, haptique sémantique.

## Structure

```
.claude-plugin/plugin.json        manifeste du plugin Claude Code
.claude-plugin/marketplace.json   marketplace (installation en une commande)
hooks/hooks.json                  hook SessionStart → rend le skill toujours actif
hooks/always-on.md                rappel injecté à chaque session
skills/motionist/                 SKILL.md + 17 références + spring_tokens.py
skills/motionist-audit/           SKILL.md + rubrique, gabarit de rapport, playbook + motion_scan.py
templates/agents-block.md         bloc portable pour AGENTS.md (Codex, Cursor, Copilot, Gemini…)
AGENTS.md / CLAUDE.md             instructions pour les agents qui travaillent sur ce dépôt
install.sh                        installation sans plugin (perso ou par projet)
scripts/check.sh, package.sh      vérifications, construction des .skill pour claude.ai
dist/*.skill                      skills prêts à importer dans claude.ai
```

## Installation

### 1. Claude Code — plugin (recommandé, toujours actif via le hook)

```
/plugin marketplace add Minher0/app-motion-graphic-skill
/plugin install motionist@motionist
```

Le plugin installe les deux skills et un hook `SessionStart` qui rappelle la doctrine au
début de chaque session : le skill est actif sur tout travail d'interface, sans avoir à le
demander.

> **Vous aviez installé la version 1 (`app-motion-design` / `/motion-audit`) ?**
> Plugin : `/plugin uninstall app-motion-design@app-motion-graphic-skill`, puis
> `/plugin marketplace update` (ou retirez et rajoutez la marketplace) et installez
> `motionist@motionist`. Sans plugin : relancez `./install.sh` (avec les mêmes options) ;
> il supprime les anciens dossiers et remplace l'ancien bloc.

### 2. Claude Code — sans plugin

```bash
git clone https://github.com/Minher0/app-motion-graphic-skill && cd app-motion-graphic-skill
./install.sh                     # tous vos projets : ~/.claude/skills + bloc « toujours actif » dans ~/.claude/CLAUDE.md
./install.sh --project ~/mon-app # un projet : .claude/skills + AGENTS.md + import dans CLAUDE.md
./install.sh --uninstall         # retire tout (les fichiers modifiés ont une sauvegarde .bak-motionist)
```

### 3. claude.ai

Importez `dist/motionist.skill` et `dist/motionist-audit.skill` dans
*Paramètres → Capacités → Skills*. Pour un effet « toujours actif », ajoutez aussi le contenu
de `hooks/always-on.md` aux instructions de votre projet.

### 4. Autres agents (Codex, Cursor, Copilot, Gemini CLI, Windsurf…)

```bash
./install.sh --project ~/mon-app --cursor --copilot --gemini --windsurf
```

Le bloc portable est écrit dans `AGENTS.md` (et `.cursor/rules/*.mdc` avec `alwaysApply`,
`.github/copilot-instructions.md`, `GEMINI.md`, `.windsurf/rules/*.md` en `always_on`) ; il
pointe vers les fichiers du skill copiés dans `.claude/skills/`, lisibles par tout agent.

## Utilisation

**Mode toujours actif** — travaillez normalement :
« ajoute une bottom sheet pour le lecteur », « rends cette liste plus fluide »,
« crée l'écran de détail d'un album », « mon app web fait des transitions saccadées »…
L'agent applique les tokens, les recettes et la checklist de fin.

**Mode commande** — auditer une application existante :

```
/motionist-audit                              audit complet du projet courant
/motionist-audit apps/mobile --scope motion   seulement le motion (M1–M7)
/motionist-audit --quick                      triage rapide, rapport d'une page
/motionist-audit --scope design --out docs/ui-audit.md
/motionist-audit --fix                        audit puis corrections P0/P1 (demande avant les gros changements)
```

Le rapport contient : verdict et note /100 (S à E), tableau des 12 catégories, priorités,
constats avec preuves `fichier:ligne`, référence Metrolist et correctif dans votre stack,
quick wins, feuille de route et plan de vérification.

**Outils autonomes**

```bash
python3 skills/motionist-audit/scripts/motion_scan.py <chemin>   # triage statique multi-stack
python3 skills/motionist/scripts/spring_tokens.py --table           # ressorts → SwiftUI / Flutter / CSS…
python3 skills/motionist/scripts/spring_tokens.py --token defaultSpatial
```

Exemple : le scanner sur Metrolist (1 972 fichiers, 3 s) détecte Compose, 207 signaux de
ressorts/tokens, ratio de ressorts 0,68, 20 contrôles reduce-motion, et signale 23 durées et
18 rayons distincts à consolider.

## Contenu des références (`skills/motionist/references/`)

| Fichier | Sujet |
|---|---|
| `principles.md` | le « pourquoi » des 16 lois, avec les preuves dans le code |
| `motion-tokens.md` | ressorts, durées, easings, amplitudes, seuils, conversions multiplateformes, ressorts CSS `linear()` |
| `transitions.md` | navigation, ouverture depuis l'origine, éléments partagés, back prédictif, popups, sheets |
| `gestures-physics.md` | bottom sheet du lecteur, pager, swipe-to-skip/delete, réordonnancement, haptique |
| `components-motion.md` | boutons, contrôles connectés, nav bar/rail, FAB, listes, skeletons, marquee, sliders |
| `media-ambient.md` | images sans flash, fonds flou/dégradé/liquid, palettes, texte sur image |
| `timed-sync-motion.md` | paroles/karaoké/sous-titres synchronisés |
| `performance.md` | phase de dessin, couches, cache, horloge partagée, gating de visibilité |
| `accessibility.md` | reduce motion, focus, lecteurs d'écran, contraste, RTL |
| `design-system.md` | couleurs, typographie, formes, espacements, densité, surfaces, icônes |
| `components-layout.md` | anatomie des composants, classes de taille, panneaux, insets |
| `ux-patterns.md` | menus selon l'entrée, sélection, feedback, états, préservation d'état |
| `platform-*.md` | code prêt à l'emploi : Compose (+ Views), SwiftUI/UIKit, Web, Flutter, React Native |

## Maintenance

```bash
scripts/check.sh     # frontmatter, liens internes, manifestes JSON, scripts
scripts/package.sh   # régénère dist/*.skill
```

## Crédits

- Analyse de [Metrolist](https://github.com/MetrolistGroup/Metrolist) (GPL-3.0,
  MetrolistGroup et contributeurs). Ce dépôt décrit ses principes, paramètres et
  comportements, avec de courts extraits illustratifs réécrits ; il ne redistribue pas ses
  fichiers sources.
- Tokens de motion et de couleur Material Design 3 (Google, Apache-2.0).
- Certains composants de Metrolist dérivent de ViMusic (bottom sheet), d'AOSP/mpvEx
  (barre de progression ondulée) et de YouLyPlus (défilement des paroles).

---

### English summary

Motionist: two skills distilled from the Metrolist app: `motionist` (always-on motion + UI/UX
design doctrine with exact Material 3 Expressive spring tokens, transition/gesture/component
recipes, performance and accessibility rules, and platform translations for Compose, SwiftUI,
web, Flutter and React Native) and `motionist-audit` (`/motionist-audit` command: multi-stack static
scanner, 12-category /100 rubric, evidence-based report, optional `--fix`). Install as a
Claude Code plugin (`/plugin marketplace add Minher0/app-motion-graphic-skill`), with
`install.sh`, as `.skill` uploads for claude.ai, or via `AGENTS.md` for any other agent.
