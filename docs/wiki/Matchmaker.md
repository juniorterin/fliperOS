<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/website/public/screenshots/anim/matchmaker-tour.webp" width="640" alt="The FliperOS Matchmaker: the game list with ONLINE NOW, a lobby, a duel card swiped to the right, DUEL!, the game copied over, the result and a party room">

> [!WARNING]
> **Beta.** The Matchmaker came in update 124 and is being tested between real cabinets now. A duel that loses sync counts nothing, and a game or emulator may still misbehave online. Tell us in the [Telegram group](https://t.me/fliperos15khz) or on [Discord](https://discord.gg/cTmuAKZnht) what worked and what didn't, with the game and the time.

The **FliperOS Matchmaker** plays online with cabinets anywhere: duels by swiping cards, open parties, and the game copied from the other cabinet when you don't have it. It is a frontend of its own, with the look of the [FliperOS frontend](FliperOS-frontend.md)'s list, so the same controls work in it ([Frontend controls](Frontend-controls.md)). The cabinet is online only while the Matchmaker is open, or while you play from the frontend with the [sonar](#the-sonar) on.

On the network cable at home, the [party and net play](Net-play.md) of the frontend and the [linked cabinets](Linked-cabinets.md) still work with no internet at all.

## Opening it

- **Start Matchmaker** in the FliperOS menu (the menu the Setup opens on), right after Start frontend. It goes back to that menu when it closes.
- Or make it the frontend in **Setup > Frontend**, like Fightcade and the others: then it is what opens at boot.

It is the same program as the FliperOS frontend, opened in its Matchmaker mode: the choice in the Setup only sets which of the two you land on. From the frontend, the **ONLINE** tile and a held radar notice switch to the Matchmaker inside the same program, without starting another one: the game lists are already read, and after the first time the Matchmaker stays ready in the background (only the connection to the server is made again).

It needs update 124 or the 0.31 ISO, and the internet. When it opens it checks the internet and the server; without one of them it says so, with TRY AGAIN and BACK.

## The list

One **page per emulator**, switched with left and right on the same ribbon as the frontend: GroovyMAME, HBGroovyMAME, Naomi, Naomi 2, Atomiswave, Dreamcast and each RetroArch core that plays online (the cores whose `.info` says `savestate_features = "deterministic"`, the ones RetroArch's own net play asks for). Each page lists only the games of that emulator that can be played online.

On top, **ONLINE NOW**: the games being played right now. Red and blue fists count the players waiting for a duel in that game, and a person counts everyone online in it. A game someone plays that this cabinet doesn't have shows dimmed, with a download arrow and its size: opening it copies it from the other cabinet (see below). Then come RECENT and every game of the page.

## Duels

A game with a scoreboard (the detectors Fightcade uses, see [Scoreboard games](Scoreboard-games.md)) can be a duel:

1. **Favourite it** (button 4) and choose the **first to**. The favourites are the ones of the [FliperOS frontend](FliperOS-frontend.md): a star here is a star there, and the other way round. The FT: FT3 to FT15, or 0 for free play. The game menu then has DUEL with the FT, ONLINE PARTY and LOBBY.
2. **DUEL** opens the pile of cards of that game: one card per player looking for a duel, with the art of the game, the NICK#tag, cable or Wi-Fi, the ping, and the record (matches, wins, losses) in this game and in all. **Left passes, right sends a fist.** Down opens the profile: the games that player plays online, your score against each other and their number of matches.
3. **Two fists that meet start the duel**: the fists hit, DUEL! shows the game's logo and the FT, and the game opens on both cabinets. The one who sent the first fist is player 1; a REMATCH swaps the sides.

A fist sent to you shows on any screen of the Matchmaker, with DUEL and LATER, and that player comes first in the pile with WANTS A DUEL on the card. **AUTO-ACCEPT** in the options takes duels without asking.

When the FT is reached, the result screen shows who won and the score, **counted in your record**, with REMATCH, BACK and REPORT. A duel left halfway or out of sync shows NO RESULT and counts nothing.

## Parties

A game without a scoreboard, or with more players, has **CREATE ONLINE PARTY**: an online party, up to the game's players (ten in MAME, four in Flycast). Online each cabinet is one player, and you always play with the P1 controls of your cabinet, whichever player the party gave you. **QUICK JOIN** goes into the open party with the lowest ping, then the fullest. Someone who wants to join **knocks**: the host sees who it is (last game, record in it, connection) and lets them in or not, unless AUTO-ACCEPT is on. The host starts it, and the room counts down to the game.

During an online game, the main page of the OSD menu shows who you are playing with: each player's number, the path (direct or relay) and ping, the input delay, and the rollbacks and waits of the match so far (GroovyMAME, Flycast and RetroArch), with short warnings (Wi-Fi, relay).

**The host plays while it waits.** Opening a party or a duel goes straight into its game (no network yet), and a bar over it shows WAITING FOR AN OPPONENT with a radar turning, the game, the places (1/2) and the time. The bar goes away after 10 seconds; the [on-screen menu](On-screen-menu.md) shows it again over the menu. When someone knocks or comes in, the game closes and the room counts down: both cabinets open the game together, from the start (the rollback needs the same start on both; the game played while waiting is not kept). If they leave again, the waiting game opens again. Closing the waiting game (the exit shortcut) with nobody in closes the party: there is no waiting room. A party joined from a notice or from the frontend's ONLINE skips the room too: the big DUEL! screen (PARTY! without a scoreboard) shows both names, the game and the FT, and the countdown comes over it. If the host approves each one (AUTO-ACCEPT off), only WAITING FOR (the host) TO ACCEPT shows, with a bar of the 60 seconds. A duel won shows a synthwave grid moving behind the result.

While you wait in the game, a party in one of your favourites shows on the same bar (**PARTY IN A FAVOURITE**): hold START for 3 seconds to leave yours and go into that one.

The **lobby** of a game lists who is LOOKING, who is PLAYING (with the score as it goes) and who is IN PARTY, each with a cable or Wi-Fi icon and ping bars; a player copying the game shows the percentage.

## The sonar

The sonar is the frontend's bridge to the Matchmaker, for casual players who want a simple match online without leaving the [FliperOS frontend](FliperOS-frontend.md). The frontend asks, every time it opens with the internet (after the controls guide): **TURN ON THE SONAR?** With YES, while you play from the frontend the cabinet is on the Matchmaker's server: whoever is online sees the game you are playing and can come in. Duels by swiping cards, the lobby and the rest are in the Matchmaker itself.

- A party (or a duel) opening in one of your favourites shows a bar at the bottom: **DUEL IN A FAVOURITE** (a game with a scoreboard) or **PARTY IN A FAVOURITE**, with who opened it and the game. With few people online the sonar tells you of more than your favourites: up to 10 online, a party in any game you have (**PARTY ONLINE**); up to 29, a game of the same genre as one of your favourites (**FIGHTER PARTY**, for example); from 30 on, only your favourites. In the frontend and over the game (the on-screen menu draws it). **Hold START for 3 seconds**: a line fills up, the game you were playing closes and the Matchmaker opens straight in that party. Back from it, you are in the frontend again.
- While the sonar is on, a game that plays online has **gloves** on the right in the list (only on the parent's row): grey, or red and blue when someone online is in that game.
- The game menu has **ONLINE** after PLAY (on the parent and on its clones), with how many are on the sonar in that game. In a game with a scoreboard it asks **PARTY** or **DUEL**; on DUEL, up and down choose the first to (FREE, FT3 to FT15). The Matchmaker opens, joins an open party of that game in the same mode (party, or a duel in the same FT) or opens yours, and you are already playing while you wait. When the match ends, or you close the waiting game, you are back in the frontend.
- Turn it off or on in **Tab > SONAR**, or in the game with the [on-screen menu](On-screen-menu.md) (**Sonar**).

In a party or a duel (online, or the [party on the cable](Net-play.md)) no notice comes, and the ones from before it are dropped.

It is the same online identity as the Matchmaker: while the Matchmaker is open the sonar steps out, and comes back after.

## On the marquee

With a ZeDMD, a Pixelcade or the web panel's marquee, every Matchmaker screen has its own scene: the SONAR radar while it connects, the card flipping, DUEL! with the gloves, each place of the room with its ping, 3 2 1 FIGHT!, the network bars on the score, YOU WIN! or GG, and, with the list left alone, who is playing, the SONAR map and the last duels of everyone. The whole list is in [LED displays](LED-displays.md#the-matchmaker-on-the-marquee).

## The game comes from the other cabinet

A cabinet without the game gets it from one that has it: the ROM, its parent, the BIOS and the devices it needs, and the tracks of a Dreamcast .gdi or .cue. Only the files it lacks are copied, straight from cabinet to cabinet, with the speed on screen. **The server never keeps a ROM.** The copy happens only over a direct connection: over the relay the game shows as NEEDS THE ROM.

## Emulators online

- **GroovyMAME and HBGroovyMAME: rollback**, with a FliperOS patch (`packaging/patches/groovymame/0002-rollback.patch`). No cabinet waits for the other one's frame: the game goes on with a guess of the other player's input and, when the real input arrives, goes back up to 8 frames and redoes them without showing them or playing their sound. Each cabinet runs the game at its own screen rate (one CRT at 59.6 Hz, another at 60.0), so the faster one drifts ahead: a **time sync** (as in GGPO) has the cabinet ahead give back a frame now and then (a frame shown twice), so the other one does not have to keep going back, and in the lockstep the faster one does not keep stopping. On the cable at home GroovyMAME still uses the lockstep. **Online there is no lockstep:** the pages list only the games whose MAME driver has save states (the rollback saves and loads the state every frame), from a list the GroovyMAME package makes from its own `-listxml` when it is built. A cabinet with an older GroovyMAME or HBGroovyMAME package (before 0.289.222f-1fliperos4 and 0.289.6-1fliperos3) has no GROOVYMAME or HBGROOVYMAME page until it updates.
- **No Dolphin online**: its net play has a fixed input buffer (no rollback); it plays only on the cable at home.
- **Flycast: GGPO** (also rollback) for Naomi, Naomi 2, Atomiswave and **Dreamcast**. In a Dreamcast match both cabinets start from a factory console memory and blank VMUs, so the two consoles are the same (GGPO compares them), and your own memory cards come back when the game closes. GGPO keeps the two cabinets within a frame of each other (FliperOS patch `0004`).
- **RetroArch: its own net play** (rollback too), with the cores that have deterministic save states. The input delay starts from the ping and RetroArch may raise it by up to 2 frames when the connection gets worse during the game.
- **Input delay in the rollback** (GroovyMAME and RetroArch), the rule of Flycast Dojo: up to about 96 ms of ping there is no delay, the rollback covers it all; above that, one frame for every 32 ms (at most 4). A little delay makes the rollbacks shorter on a long ping.
- Each emulator writes how the network went in `~/.cache/fliperos` (`party-logs/`, `flycast-net.log`, `retroarch-net.log`): every frame, the waits, the rollbacks and the ping. The Matchmaker reads it for the OSD and sends the summary and the log to the server.

See also [GroovyMAME](GroovyMAME.md), [Flycast](Flycast.md) and [RetroArch](RetroArch.md).

## The connection

Each match gets its own **WireGuard tunnel** between the cabinets, with a key of its own. The Matchmaker first opens a direct path through the routers (the server only introduces the cabinets): the same house by the LAN, then IPv6 when both have it, then the party port opened in the router, then the public address. The party uses the fixed **UDP port 51888**: the cabinet asks the router to open it (UPnP or NAT-PMP). When the router does not answer, the match still plays (by the public address or the relay); forwarding UDP port 51888 to the cabinet in the router, or turning on UPnP, makes the direct path work more often. Only when no direct path works (CGNAT, symmetric NAT) the match goes through a **relay** (Cloudflare's, near each player), which carries only the inputs, never files: a game that is missing has to come by a direct path. **RELAY ONLY** in the options always uses the relay and keeps your IP hidden from the other player. When the relay is not available either, the party ends with NO WAY TO THE OTHER CABINET; opening the port usually solves it. After each online game the cabinet sends the server a short summary of how the network went (frames that waited, the ping in the game, the path), so a match that stuttered can be explained.

A network cable plays better than Wi-Fi: every player shows a cable or a Wi-Fi icon, and the ping bars go green, yellow, orange and red.

## FairPlay

- A duel counts only with the **same emulator build** on both cabinets and the game in sync to the end.
- In a duel, cheats, save states, pause and fast forward are off, and MAME runs with only the versus plugin.
- The player who leaves halfway loses; at most 20 duels a day count between the same two players.
- Results go into a record **signed by the server** (Ed25519) and a chained ledger; the cabinet keeps only a signed copy to show.
- REPORT on the result screen, and bans by the server's admins.

## Your identity

Your name online is **NICK#tag**: the cabinet's name (Setup > System > Cabinet name, or PLAYER in the options) plus a four-character tag of your own, tied to the cabinet's key. The identity goes in the [cloud backup](Cloud-backup.md), sealed with a **6-digit PIN** (Tab > BACKUP PIN): a reinstalled cabinet asks for the PIN once and gets the same NICK#tag and record back.

## Options

Tab opens the frontend's options with a MATCHMAKER OPTIONS section:

| Option | What it does |
|---|---|
| PLAYER | Your nickname; the tag stays |
| BACKUP PIN | The PIN that seals the identity in the cloud backup |
| CONNECTION | Cable or Wi-Fi and the ping to the server |
| SHOW MY GAME | Shows the others which game you are playing |
| AUTO-ACCEPT | Takes duels and lets people into your party without asking |
| RELAY ONLY | Always through the relay, your IP hidden |
