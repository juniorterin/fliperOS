# FliperOS Matchmaker server

The online lobby of the FliperOS Matchmaker ([plan](../../docs/research/matchmaker-plan.md)). Phase 1: who a cabinet is (`NICK#tag`), who is online and what they play, the counts per game and the room of a game. Python 3.12, one WebSocket, SQLite on a volume.

The server opens no UDP port. The cabinets find their public address with Cloudflare's STUN (`stun.cloudflare.com`) and, when a direct connection is impossible, relay through Cloudflare Realtime TURN (phase 2: the server asks Cloudflare for short-lived TURN credentials per match). That is why it can run behind CGNAT, reached only through a Cloudflare Tunnel.

## Protocol

`GET /health` answers `ok`; `GET /ws` is the WebSocket, one JSON object per message. The messages are documented at the top of [`matchmaker/app.py`](matchmaker/app.py).

- **Identity:** the cabinet sends a 64-hex secret it made once; the server keeps only its sha256. The tag (4 characters, digits and lower case) comes from that hash; two cabinets with the same nickname get different tags. At most 5 new identities per address per hour.
- **Presence:** state (idle, looking, playing, party, download), game (`system:set`), emulator, connection (cable or wifi), the ping to the server, and who plays together (a group id with its kind, match or party, and its score or places). Anything else is dropped.
- **Counts and rooms** go out at most every half second.
- **The last duels** (`results`): the last 8 matches that counted, of everyone (nicknames, score, game), for the ticker on the cabinets' marquee. It comes after the hello and goes to everyone online when one more counts.
- **The signed profile (the "ficha"):** right after `welcome` (and on `{"t": "profile"}`) the server sends the player's profile: id, `NICK#tag`, the key's hash, wins and losses per game and in all, a version that only grows, and the ledger's head, as canonical JSON signed with **Ed25519** (`matchmaker/profile.py`). The private key is only in the server's environment (`MATCHMAKER_SIGNING_KEY`, made on the server itself and never printed); `GET /pubkey` gives the public key (`kid`, `public`), which FliperOS carries to check the profiles. The cabinet keeps the profile in its cloud backup encrypted (AES-256-GCM, a key from its secret), next to its secret sealed with its PIN (Argon2id). No GitHub secret is involved.

## FairPlay

- **v1:** a duel's result counts only when both cabinets report the same fights, the same build (the emulator, the score plugin) and no lockstep frame with two sums. At most 20 matches a day count between the same two players. Each match that counts goes into the chained, signed ledger (`GET /ledger`).
- **v2:**
  - **Leaving halfway:** whoever leaves a FT halfway, while not ahead, loses that series (`matches.forfeit`). The quitter comes from the reports' `quit` or their order. A cabinet that goes silent loses after 60 s (`results.py`).
  - **Reports:** players report others they played with lately, and the server keeps the reports.
  - **Bans:** a ban can have an end. A cabinet banned while online is dropped within 15 s.
  - **Nicknames:** the filter undoes leet and repeated letters and checks whole words, plus the admin's own words (`identity.py`). The admin can also force a nickname on a cabinet.
- **v3:** an honest result is never lost, and a missing proof does not count as one.
  - **Duels in the database** (`duels`): a deploy no longer loses the duels being played, and a long game (a FT 10, an evening of free play) is not forgotten. Party ids count from the clock, so a new party never takes the id of a kept duel.
  - **Every report gets an answer:** `reported` while the other report is still to come, the result again for a report sent once more, `unknown` for no such duel. The cabinet sends its report again on every reconnection until the answer comes. With one report in, the result comes within 5 minutes even if the other cabinet says it is still playing.
  - **The proof is required:** one side without its build is `builds`. A GroovyMAME duel without the lockstep sums of both cabinets, or with sums of frames that hardly meet, is `proof`.
  - **A cable out is a walkover:** in a duel's game the cabinet speaks every 2 s. When both reports blame the other (both lockstep logs end in "no answer"), the one whose connection went silent at the end of the game left.
  - **The whole match or nothing:** the match, both records, the ledger entry and the duel are written in one transaction. Once a day the server checks the ledger and the records against the matches; a problem shows on the admin's overview.
  - **The machine:** the cabinet sends the sha256 of each network card's own address. The server keeps only an HMAC of it under its own key. A ban holds the machine too, and one machine makes at most 3 identities in 30 days. The admin sees the keys of one machine.
  - **Why a duel did not count** stays 30 days for the admin: a different build, lost sync, no sums, different fights, each one blaming the other, one never reporting.
  - **The ledger's head is published every day** on the repository's [`ledger`](https://github.com/juniorterin/fliperOS/tree/ledger) branch (`heads.txt`, `.github/workflows/ledger-anchor.yml`). `admin ledger --anchors heads.txt` checks that the chain still passes through each published head.

### Admin CLI

Run it inside the container: the Terminal of the `matchmaker` service in Coolify, or `docker exec -it <container> ...`. It works on the live database (SQLite WAL) without stopping the server.

```
python -m matchmaker.admin reports                 # open reports, by player (--all: the closed too)
python -m matchmaker.admin player KIWI#0f3d        # record, standing, FairPlay, same machine, reports, matches
python -m matchmaker.admin ban KIWI#0f3d --days 7 --reason cheat   (no --days: for good)
python -m matchmaker.admin unban 42
python -m matchmaker.admin close --player 42       # reports read
python -m matchmaker.admin nick 42 PLAYER          # the nickname it plays with (--free: its own again)
python -m matchmaker.admin words add BADWORD       # more of the nickname filter
python -m matchmaker.admin ledger                  # checks the chain and the signatures
python -m matchmaker.admin ledger --anchors heads.txt   # ... and that it passes through each published head
python -m matchmaker.admin check                   # the ledger, matches without an entry, records vs matches
```

The standing is WARNED once 3 different players reported a cabinet in 30 days, NEW under 10 matches, and GOOD otherwise.

## Admin area

**`https://fliperos-admin.juniorter.in`**: the same server on port 8081 (`ADMIN_PORT`), behind **Cloudflare Access**.

- **Pages:** overview and charts, the Matchmaker live (who is online, parties, duels), players, reports and moderation.
- **Actions:** kick (a short ban), ban, unban, close a party, force a nickname, close reports, blocked words. Every action goes to the admin's log, with the admin's e-mail.
- **Packages** (`packages.py`): the custom game packages and themes the Telegram group's bot checked (ClamAV, VirusTotal), read from the group's Worker with `VERIFY_KEY`. One the bot held (a virus, or a program VirusTotal never saw) can be **released**, and any can be **withdrawn** (the cabinets stop installing it). Both run the bot's workflow `Telegram custom game` with `GITHUB_TOKEN` (fine-grained, `GITHUB_REPO`, Actions: read and write), because only the bot holds the signing key. Without `GITHUB_TOKEN` the page only reads.
- **How the page talks to the server:** it is plain HTML/JS in `matchmaker/web`. Everything goes over its WebSocket (`adminweb.py`), because the websockets library serves only GET.
- **Login:** Cloudflare Access asks for it. The server checks the token again (`access.py`: RS256 against the team's keys, the application's AUD, an e-mail in `ADMIN_EMAILS`) and the page's Origin.
- **Without `CF_ACCESS_TEAM`, `CF_ACCESS_AUD` and `ADMIN_EMAILS`** the port answers 403 to everything.

What the charts record (`store.py`):
- every connection (`sessions`);
- the online count once a minute (`samples`, kept 400 days);
- every party (`party_log`);
- the admin's actions (`admin_log`).

The sign-ups' addresses are deleted after 7 days.

### The cabinets' usage report

**`GET /v1/usage?d=<base64url(zlib(JSON))>`** is on the public port. Every FliperOS cabinet sends it once a day; it is on by default and can be turned off in Setup > System > USAGE REPORT. The format is at the top of `matchmaker/usage.py`.

What is kept:
- each install's newest snapshot (`installs`) and its active days (`install_days`);
- the games and their FPS summed per day without the install's id (`game_days`, `perf_days`);
- the country from `CF-IPCountry`. The IP is never written.

Limits:
- a repeated `seq` is not counted twice;
- 30 reports per address per hour;
- installs silent for 400 days are removed.

**Telegram:** with `TELEGRAM_BOT_TOKEN` (and `TELEGRAM_CHAT`, default `@fliperos15khz`), the server stores the group's member count once a day (`telegram_days`), for the Community page.

Setup:
1. **Cloudflare Zero Trust:** under Access > Applications, add a Self-hosted application for `fliperos-admin.juniorter.in`, with a policy Allow: the admins' e-mails. Note the team name and the Application Audience (AUD) tag.
2. **Coolify, service `matchmaker`:**
   - add the domain `http://fliperos-admin.juniorter.in:8081`;
   - set the variables `CF_ACCESS_TEAM`, `CF_ACCESS_AUD` and `ADMIN_EMAILS` (comma-separated).

## Tests

```
docker run --rm -v "$PWD:/w" -w /w/server/matchmaker python:3.12-slim \
    sh -c "pip install -q -r requirements.txt && python -m unittest discover -s tests -v"
```

`tests/test_server.py` tests the server; `tests/test_cabinet.py` tests the cabinet's side (`fliperos-setup/gui/fews.py`, a WebSocket client on the standard library, and `feonline.py`, what the Matchmaker uses: the online check, the cabinet's secret, cable or Wi-Fi, the session that reconnects by itself, the profile's signature) against the real server on a free port, hence the whole repository mounted.

## Deploying on Coolify

Live since 2026-11-27 at **`wss://fliperos-matchmaker.juniorter.in/ws`** (`https://fliperos-matchmaker.juniorter.in/health`).

- **Resource:** the application `fliperos-matchmaker` in the Coolify project **FliperOS** (environment `production`), a Docker Compose app built from this repository through the same GitHub App as the site, branch `main`, base directory `/server/matchmaker` (`docker-compose.yml`). No port is published.
- **Updates:** automatic. A push that touches `server/matchmaker/**` (the app's watch paths) deploys it again; other pushes don't.
- **Domain:** `http://fliperos-matchmaker.juniorter.in:8080` in Coolify's domain for the `matchmaker` service: plain HTTP on purpose, Cloudflare puts the HTTPS in front. The server's Cloudflare Tunnel already sends `*.juniorter.in` to Coolify's proxy and the DNS has a wildcard, so a new subdomain needs no change in the tunnel. The proxy only routes to the container once its health check passes (a few seconds after each deploy, `/health` answers 404).
- **Environment:** `MATCHMAKER_SIGNING_KEY` (the Ed25519 seed of the profiles, 32 bytes base64url; without it the server signs with a throwaway key and says so in its log); phase 2: `CF_TURN_KEY_ID` and `CF_TURN_API_TOKEN` (the Cloudflare Realtime TURN key, kept only here), `TURN_MONTHLY_GB_CAP` (default 800: past it the server stops handing out relay credentials for the month, below the 1,000 GB free tier).
- **Data:** the `matchmaker-data` volume (`/data/matchmaker.db`).
