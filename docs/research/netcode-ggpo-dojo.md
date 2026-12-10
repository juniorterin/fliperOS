# Online netcode: GGPO, Flycast Dojo and Fightcade, compared with ours

Research notes of 9 December 2026. Question: what do GGPO, Flycast Dojo and Fightcade do to hide the lag between machines, and what of it is missing in the FliperOS GroovyMAME netcode (`packaging/patches/groovymame/0001-lockstep-patch.patch`, `0002-rollback.patch`) and in `fliperos-setup/gui/felink.py`.

Sources read (source code, not articles):
- GGPO, `pond3r/ggpo` master, `src/lib/ggpo/`: `timesync.*`, `sync.*`, `input_queue.*`, `network/udp_proto.*`, `network/udp_msg.h`, `backends/p2p.*`.
- Flycast upstream `core/network/ggpo.cpp`.
- Flycast Dojo: `README.md` and `core/dojo/DojoSession.cpp`. The second half of that file was only seen as a summary, and Dojo's own `ggpo.cpp`, lobby and relay code were not read.
- Fightcade / FBNeo, second try (git, the Chrome extension was not connected): upstream FBNeo (`finalburnneo/FBNeo`) has **no GGPO** in its tree, only Kaillera (`src/burner/win32/fba_kaillera.cpp`) and replays: the GGPO glue lives in Fightcade's own fork, which could not be reached (every probe of `fightcade/fcadefbneo` and similar names timed out). What was readable is `poliva/ggpo` (Pau Oliva, Fightcade's developer, 2014): the command-line client of the GGPO.net era, Fightcade 1's ancestor. It shows that the client pinged each player straight over UDP (port 6009, `GGPO PING`), and when that port was closed it fell back to a traceroute. It also passed the emulator a **smoothing** value in the match URL (`quark:served,...,SMOOTHING`, 0 jerky, 1 default, 10 laggy): the input delay chosen by the player, not computed. Nothing about Fightcade 2's own code is verified.

## What GGPO does

| Piece | How | Constants |
|---|---|---|
| Prediction | A frame without the other's input repeats their last confirmed input. When the real one arrives and differs, the first wrong frame is marked; the next poll loads that frame's state and runs again up to now (a state is saved every frame). | `MAX_PREDICTION_FRAMES 8`; past it the game does not advance (`PREDICTION_THRESHOLD`) |
| **Time sync** | Each side estimates the other's frame (`last input received + rtt*60/1000`) and keeps its *frame advantage*; each side sends its own in a `QualityReport` every second. Average over 40 frames on both sides; only the one further ahead waits: `(remote - local)/2` frames, rounded, if ≥ 3, at most 9. Emitted at most every 240 frames (`GGPO_EVENTCODE_TIMESYNC`); the game sleeps those frames. | `FRAME_WINDOW_SIZE 40`, `MIN_FRAME_ADVANTAGE 3`, `MAX_FRAME_ADVANTAGE 9`, `RECOMMENDATION_INTERVAL 240`, `QUALITY_REPORT_INTERVAL 1000 ms` |
| Input packets | Every packet carries **all unacknowledged inputs** (up to 64 frames), delta-coded bit by bit against the last acknowledged input; the ack frame comes in every input packet. Resend if nothing came in 200 ms; keep-alive at 200 ms. | `RUNNING_RETRY_INTERVAL 200`, `KEEP_ALIVE_INTERVAL 200`, `MAX_COMPRESSED_BITS 4096` |
| Input delay | Per player queue: the local input is placed `delay` frames later; raising it repeats the last input, lowering it drops frames. | `set_frame_delay` |
| Start | 5 sync round trips (500 ms between tries until the first answer, then 2 s). | `NUM_SYNC_PACKETS 5` |
| Connection lost | 750 ms without a packet: *network interrupted* (the game can show it); 5 s: disconnected; a packet back: *resumed*. | `DEFAULT_DISCONNECT_NOTIFY_START 750`, `DEFAULT_DISCONNECT_TIMEOUT 5000` |

Flycast upstream on top of GGPO:
- disconnect notice at 1 s, drop at 3 s;
- on a time sync it sleeps one frame (1000/60 ms, or 1000/30 when slow);
- at the prediction limit it sleeps 5 ms and tries again;
- audio is muted and the renderer turned off while re-running frames;
- before the match both sides compare MD5 of BIOS+game and of the start state, or of nvmem/eeprom/VMU (`VerificationData`): different flash or eeprom refuses the match.

## What Flycast Dojo adds

- **Delay from the ping:** delay mode `ceil(ping_ms / 32)`, at least 1. GGPO mode `ceil(ping_ms / 32) - 3`, at least 0: under ~96 ms of ping, no delay at all, rollback hides the rest.
- **Common start:** blank inputs until a fixed frame (746 on NAOMI, 180 on Dreamcast), then the same save state on both sides, so both start from exactly the same state.
- Delay-only mode: each packet carries the frame, the delay and the input, with optional *backfill* (the previous inputs again); the game pauses until every side has the frame. Long stalls write silence (512 zero samples) instead of buzzing.
- Connection: match codes go through Dojo's relay; UPnP maps the ports.
- No mid-match desync check was found in what was read (Flycast only has a compile-time synctest).

## Ours, side by side

| Piece | GGPO / Dojo | FliperOS today | Gap |
|---|---|---|---|
| Rollback window | 8 frames | `window=8` (0002) | same |
| Re-run without sound/throttle | yes | yes (0002, `sound.cpp`) | same |
| **Time sync** | frame advantage, the one ahead waits | **none**: `lead` is measured and only written in the log | **the main gap** |
| Redundancy | all unacked, delta, ack | the last `HISTORY=8` frames (+ window + delay in rollback), resend at 15 ms while waiting | fine; a loss longer than the history needs the resend |
| Delay, lockstep | Dojo `ceil(ping/32)` | `ceil((ping/2 + 10)/16.7)` | about the same, ours has 10 ms margin |
| Delay, rollback | Dojo `ceil(ping/32) - 3`, min 0 | `ceil(ping/2/16.7)`, 1 to 3 | **ours is 1–2 frames more** than Dojo |
| Connection lost | notice 0.75–1 s, drop 3–5 s | 10 s with nothing on screen | late and silent |
| Start state | Flycast: MD5 of game + nvmem; Dojo: common save state | same clock, own `party-mame` folder; sums every 60 frames (FairPlay) | no hash of the start state; our mid-match sums are more than Dojo has |
| Silence on a long wait | Dojo: zero samples | not checked | to check |

## Why time sync matters most here

Every cabinet runs the game at its own CRT refresh: the modeline Switchres makes, 59.6, 59.9 or 60.0 Hz depending on the monitor and the card. A PC peer can run at something else again. Two machines a fraction of a hertz apart drift a frame every few seconds:
- in lockstep the faster one keeps waiting for the slower: the short freezes;
- in rollback the faster one runs ahead and the slower one keeps rolling back deeper, until the window of 8 fills and it stalls too.

GGPO exists to absorb exactly this: the one ahead gives back half the difference now and then. Our logs already have the numbers it needs, the `lead` and the `rtt` of each frame.

## What to do, in order

1. **Time sync in 0002, and in 0001's lockstep.**
   - Each packet carries the sender's frame advantage (`peer newest + rtt·fps/2000 − own frame`, the GGPO formula with the game's real fps instead of 60).
   - Average over 40 frames.
   - Every 240 frames, the side further ahead by ≥ 3 frames waits `(remote − local)/2` frames, at most 9, spread as one frame at a time like Flycast does, not a single freeze.
   - Log line and `net_summary` field `syncs`, for the OSD panel and the server's netstats.
2. **Rollback delay like Dojo.** `felink.online_delay` for rollback profiles: `max(0, ceil(rtt/32) − 3)`, maybe with a floor of 1 until time sync is in. Measure with the synctest and a real match .241 vs PC, comparing rollbacks and longest wait in `net_summary`.
3. **Connection lost on screen.** At 750 ms without a packet, "CONNECTION INTERRUPTED" in the online bar of the OSD (the game keeps waiting); drop the party at 5 s instead of 10.
4. **Start-state check**, which may also explain the open divergence of the rollback (.241 vs PC: equal at frame 60, different from 120).
   - Before the start, each side sends a hash of what the driver reads at boot: nvram, eeprom, the `cfg` it loads, the RTC if any.
   - A difference is shown and refused, like Flycast's `VerificationData`.
   - Worth trying first while hunting the frame-120 divergence: start both sides with the same nvram, or none.
5. Silence instead of a held buffer on a long wait (Dojo), if the logs show buzzing.
6. Ack-based redundancy (all unacked frames instead of a fixed 8) only if the logs show resends after losses longer than the history.

Fightcade 2 remains to be checked from its own fork (the GGPO glue, the delay it picks) when GitHub answers: upstream FBNeo does not have it.
