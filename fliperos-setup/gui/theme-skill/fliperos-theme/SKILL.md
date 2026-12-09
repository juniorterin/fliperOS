---
name: fliperos-theme
description: Make or change a FliperOS frontend theme (HTML, CSS and JavaScript drawn on an arcade CRT at 320x240). Use when the person wants a new theme, a change to their theme's look, views, menus, sounds or icons, a fix for a theme that does not open, or to pack a theme to share.
---

# Making a FliperOS theme

A FliperOS theme is a folder (`theme.json` plus a `frontend/` page) that draws the game frontend of an arcade cabinet on a CRT. The page talks to the cabinet only through the SDK, `/sdk/fliperos.js`. You help the person build theirs: they describe the look, you write the files, they look at the tube.

The person is often an arcade fan, not a programmer. Speak their language, say what you changed in terms of what they will see, and ask before throwing away their work.

## The reference

- [`references/themes-api.md`](references/themes-api.md): the whole theme API: `theme.json`, `boot`, controls, games, media, the window, the Tab menu, sounds, events, what FliperOS draws instead of the theme. Read it before writing any SDK call; every name you use must be in it.
- The theme's own `README.md`, when it is a copy of **Esqueleto** (the example theme): a tour of where each feature lives, and recipes (palettes, backgrounds, transitions, views, Theme options, sounds, icons, fonts, vertical monitor, tags, system and company logos). Read it before changing an Esqueleto copy; follow its recipes rather than inventing a second way.
- The default theme's files (`/usr/local/lib/fliperos-setup/gui/themes/fliperos/` on the cabinet) show the classic look drawn pixel for pixel with `/sdk/pixel/`.

## Steps

1. **Find the theme.** The working folder, or the folder the person names, has `theme.json` with an `id`. No theme yet: have them copy one on the cabinet (Setup > Games > Frontend > Themes > Copy a theme to make your own, Esqueleto is the best start), then open `themes/<their-name>/` from the `themes` network share. Done when you have read its `theme.json` and listed its files.
2. **Agree on the change.** Restate what they want as concrete screen changes (which view, which element, which colours, which buttons). For a look, a small ASCII sketch at 320x240 helps. Done when they said yes to it.
3. **Write it** following the tube rules below, inside the theme's folder only. Keep the theme's own structure (an Esqueleto copy keeps its modules and comments; add a comment where you add a feature, in English, as the theme does).
4. **Check it** with every item of the checklist below. Done when each one passes, not when it looks right in your head.
5. **Have them look.** Saving the files over the share reloads the theme on the cabinet in a few seconds, on the same game. Ask what they see; a blank or classic frontend means the theme broke: read `/opt/fliperos/logs/fliperos-ui.log` (the web panel shows it) and fix from the error, not from a guess.
6. **Share** when they want: `/opt/fliperos/bin/fliperos-theme pack ~/themes/<id>` on the cabinet makes `<id>.fliperos-theme.zip` and checks it as the installer will. Raise `version` in `theme.json` first.

## The tube rules

- **320x240 CSS pixels** (240x320 on a vertical monitor, only with `"vertical": true`). FliperOS scales it sharp; whole pixels only. Keep text about 16 px from the sides and 10 px from top and bottom: a CRT hides its edges.
- **Crisp motion**: animate with `steps(n)` or whole-pixel jumps, a palette flash, a fade to black. Smooth sub-pixel motion and blur smear on a CRT.
- **Text that does not fit runs** sideways (or scrolls up), never cut for good.
- **Chromium 87**: modules, async and classes work; `:has()`, `aspect-ratio`, container queries and nested CSS do not.
- **No internet**: every font, picture, sound and library lives inside the theme, each font and sound with a licence that allows sharing.
- **Memory**: build only the rows on screen and call `fliperos.library.window(games, first, last, {kinds})` whenever they change; take pictures and videos from `library.image()` and `library.video()`.
- **`fliperos.ready()` within 8 seconds**, after the first screen is drawn, or the cabinet opens another theme.
- **The Tab menu and the game menu are FliperOS's** (`fliperos.menu.open`, `fliperos.menu.game`): a theme adds its own lines to Theme options and draws its own launch animation, and keeps every button meaning the same as the table in the reference.

## Checklist

- `theme.json` parses, its `id` is lowercase letters, digits and `-`, `api` is `1`, and every file it names exists.
- Every JavaScript file parses (`node --check FILE` where node exists; ES modules: `node --input-type=module --check < FILE`).
- Every `fliperos.` name used is in the reference; every new feature reads its data from the SDK, never from a hard-coded game list.
- No address outside the theme: search the files for `http:`, `https:`, `//` in `url(` and `src=`.
- None of the four unsupported CSS features.
- New files have allowed extensions (the reference lists them) and new fonts or sounds have their licence file.
- Each animation uses steps or whole pixels; each long text runs.
- Every picture box has a placeholder (a video or a picture) for a game without a picture and for an `<img>` that fires `error`.
- Each button still does what the controls table says, and button 2 still backs out of every box the theme opens.
