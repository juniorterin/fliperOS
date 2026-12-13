---
name: fliperos-theme
description: Make or change a FliperOS frontend theme (HTML, CSS and JavaScript drawn on an arcade CRT at 320x240). Use when the person wants a new theme, a change to their theme's look, views, menus, sounds or icons, a fix for a theme that does not open or was refused, or to pack a theme to share.
---

# Making a FliperOS theme

Skill version: 2026-12-13.2

A FliperOS theme is a folder (`theme.json` plus a `frontend/` page) that draws the game frontend of an arcade cabinet on a CRT. The page talks to the cabinet only through the SDK, `/sdk/fliperos.js`. You help the person build theirs: they describe the look, you write the files, they look at the tube or at the web panel's theme simulator.

The person is often an arcade fan, not a programmer. Speak their language, say what you changed in terms of what they will see, and ask before throwing away their work.

## Step 0: bring the skill up to date

Every time this skill is used, before anything else, fetch the latest copy:

- `https://raw.githubusercontent.com/juniorterin/fliperOS/main/fliperos-setup/gui/theme-skill/fliperos-theme/SKILL.md`
- `https://raw.githubusercontent.com/juniorterin/fliperOS/main/fliperos-setup/gui/theme-skill/fliperos-theme/references/themes-api.md`

If the fetched `SKILL.md` has a different `Skill version:` line than this file, the fetched files are the skill now: where you can write files (Claude Code), replace this skill's `SKILL.md` and `references/themes-api.md` with them, then read the new `SKILL.md` and follow it instead of this one; where you cannot (claude.ai), follow the fetched text for this conversation. Same version, or no internet: go on with this copy. Done when you know which version you follow; say it in one line.

## The reference

- [`references/themes-api.md`](references/themes-api.md): the whole theme API: `theme.json`, `boot`, controls, games, media, the window, the Tab menu, sounds, events, FliperOS's own screens, security. Read it before writing any SDK call; every name you use must be in it.
- The theme's own `README.md`, when it is a copy of **Esqueleto** (the example theme): a tour of where each feature lives, and recipes (palettes, backgrounds, transitions, views, Theme options, sounds, icons, fonts, vertical monitor, tags, system and company logos). Read it before changing an Esqueleto copy; follow its recipes rather than inventing a second way.
- The default theme's files (`/usr/local/lib/fliperos-setup/gui/themes/fliperos/` on the cabinet) show the classic look drawn pixel for pixel with `/sdk/pixel/`.

## Steps

1. **Find the theme.** The working folder, or the folder the person names, has `theme.json` with an `id`. No theme yet: have them copy one on the cabinet (the Copy button of Setup > Frontend > FliperOS frontend > HTML themes, Esqueleto is the best start), then open `themes/<their-name>/` from the `themes` network share. Done when you have read its `theme.json` and listed its files.
2. **Agree on the change.** Restate what they want as concrete screen changes (which view, which element, which colours, which buttons). For a look, a small ASCII sketch at 320x240 helps. Done when they said yes to it.
3. **Write it** following the tube rules below, inside the theme's folder only. Keep the theme's own structure (an Esqueleto copy keeps its modules and comments; add a comment where you add a feature, in English, as the theme does).
4. **Check it** with every item of the checklist below. Done when each one passes, not when it looks right in your head.
5. **Have them look.** In the web panel's **theme simulator** (Setup > Games > Themes > Theme simulator) every state is a switch away: a game without a picture, the link's waiting room, a FliperOS screen, commercial mode. On the cabinet, saving the files over the share reloads the theme in a few seconds. Ask what they see; a blank or classic frontend means the theme broke or was refused: read `/opt/fliperos/logs/fliperos-ui.log` (the web panel shows it) and fix from the error, not from a guess.
6. **Share** when they want: `/opt/fliperos/bin/fliperos-theme pack ~/themes/<id>` on the cabinet (or the simulator's Download .zip) makes `<id>.fliperos-theme.zip` and checks it as the installer will. Raise `version` in `theme.json` first.

## The tube rules

- **320x240 CSS pixels** (240x320 on a vertical monitor, only with `"vertical": true`). FliperOS scales it sharp; whole pixels only. Keep text about 16 px from the sides and 10 px from top and bottom: a CRT hides its edges.
- **Crisp motion**: animate with `steps(n)` or whole-pixel jumps, a palette flash, a fade to black. Smooth sub-pixel motion and blur smear on a CRT.
- **Text that does not fit runs** sideways (or scrolls up), never cut for good.
- **Chromium 87**: modules, async and classes work; `:has()`, `aspect-ratio`, container queries and nested CSS do not.
- **No internet**: every font, picture, sound and library lives inside the theme, each font and sound with a licence that allows sharing.
- **Memory**: build only the rows on screen and call `fliperos.library.window(games, first, last, {kinds})` whenever they change; take pictures and videos from `library.image()` and `library.video()`.
- **`fliperos.ready()` within 8 seconds**, after the first screen is drawn, or the cabinet opens another theme.
- **The Tab menu and the game menu are FliperOS's** (`fliperos.menu.open`, `fliperos.menu.game`): a theme adds its own lines to Theme options and draws its own launch animation, and keeps every button meaning the same as the table in the reference.
- **The guide shows the person's buttons**: the controls guide and every button on screen come from `fliperos.controls()`, in the layout the person chose (panel or joypad, `panel`/`count`, `where`, `binds`, `pad`), never a fixed picture or a fixed "B1".
- **The SONAR is FliperOS's** (the reference, "The SONAR"): its question TURN ON THE SONAR? and its party notice bar come over the theme by themselves, with FliperOS's text. Never draw, restyle or hide them. The theme may add a SONAR button (`fliperos.sonar.open()`, the same question) or an ON/OFF toggle (`fliperos.sonar.set(on)`), both on a button press and hidden where `boot.radar.available` is false. Only a theme with one of them on a screen the person reaches without looking for it may leave out the question at the start (`fliperos.sonar.startup = false` before `ready()`).
- **The glove is the theme's to draw**: the games that play online come from `fliperos.sonar.marks(key)` (only while the SONAR is on, so ask again on the `radar` event when `on` changes), and how many play each one now from `boot.radar.players` and the `radar` event. Never a fixed list of online games.
- **What the system says about itself comes from the SDK**: each system in `categories` brings `emulator` (`{key, name, core}`, or null), `recomp` and `icon` (null when the emulator has no picture: draw nothing, or the system's name); each game brings `dmd` (a live score on the DMD). The card picture is `/sys/card?title=&key=`. Never a fixed list of emulators, RECOMP systems or DMD games in the theme.
- **One thing at a time at the start**, in this order: Frontend controls (the first time, FliperOS's own), the theme's controls guide, the SONAR question, then the NOW PLAYING of the music. The question waits for FliperOS's screens by itself, but not for the theme's: a theme that opens its guide, a welcome screen or anything else at the start hands FliperOS a promise that resolves when it closes, right after `ready()`: `fliperos.sonar.after(guideClosed)`. Without it the question lands on top of the guide. Esqueleto: `fliperos.sonar.after(openControls())`, where `openControls()` resolves when its CONTROLS page closes (also when another box replaces it).
- **Security** (the reference, "Security"): the installer refuses `eval`, `new Function`, timers with a text, `import()` of a variable, WebAssembly, workers loading scripts, WebSocket and other connections, `document.cookie`, any address outside the cabinet and scripts inside SVG pictures. Calls that change the cabinet (open a game, rename, hide, change options, switch theme, leave) work only right after a real button press; deleting a game opens FliperOS's own question. Write the theme so each of those follows a button press.

## Checklist

- `theme.json` parses, its `id` is lowercase letters, digits and `-`, `api` is `1`, and every file it names exists.
- Every JavaScript file parses (`node --check FILE` where node exists; ES modules: `node --input-type=module --check < FILE`).
- Every `fliperos.` name used is in the reference; every new feature reads its data from the SDK, never from a hard-coded game list.
- None of the refused code above, and no address outside the theme: search the files for `http:`, `https:`, `//` in `url(` and `src=`, `eval`, `Function(`, `WebSocket`.
- None of the four unsupported CSS features.
- The controls guide follows `fliperos.controls()`: change Buttons layout or the panel layout on the cabinet and the guide changes with it.
- The start is in order: whatever the theme opens at the start is handed to `fliperos.sonar.after()`, and every promise handed in resolves when that screen closes, by any way out (button 2, another box over it). A promise that never resolves leaves the person without the SONAR question.
- Nothing in the theme draws or hides the SONAR question or its bar; a SONAR button or toggle, if any, only appears where `boot.radar.available` is true; `fliperos.sonar.startup = false` only together with one of them.
- Online gloves, the emulator, RECOMP and DMD come from `sonar.marks`, `boot.radar.players`, `categories` and the game's `dmd`, with no list of names in the theme; the gloves go away when the SONAR is turned off.
- New files have allowed extensions (the reference lists them) and new fonts or sounds have their licence file.
- Each animation uses steps or whole pixels; each long text runs.
- Every picture box has a placeholder (a video or a picture) for a game without a picture and for an `<img>` that fires `error`.
- The FliperOS screens show: the theme draws `boot.flow` and the `flow` event (link waiting room, physical media, progress bars, the new disk question, the delete question) over everything. A theme with its own game menu adds `fliperos.link.options()` after PLAY, and one with a system strip opens the drives (`fliperos.media`).
- Each button still does what the controls table says, and button 2 still backs out of every box the theme opens.
