"""Duels (phase 3): the cards of the Matchmaker, the fist bumps and the duel
when two of them meet.

A player's favourite games with a versus scoreboard carry the FT it wants in
each (sent with its favourites: {"t": "favourites", "games": [...], "duels":
{"mame:sf2ce": 7}}). While it is free (in the Matchmaker, not in a party, not
playing, its game not hidden: hub.Player.offering), each of them is a card
of it on that game's page ("cards"): anyone can call it to a duel there.

A fist bump goes from one player to another for the game of a card; it is
the card's FT (its owner's). The one that gets it hears "fist" (the
Matchmaker's notice: DUEL or LATER); a fist bump back for the same game makes
the duel: a party of two in that FT (parties.open_party with no notice to the
fans, and the other one admitted right away), whose host, P1, is the one who
sent the first fist bump.

A fist bump lasts FIST_TTL seconds; one that goes into a party or leaves
takes its fist bumps back, and whoever had one from it hears "fist-gone".
"""
from .hub import GAME
from .parties import clean_ft

FIST_TTL = 600.0            # seconds a fist bump waits for the other one
DUELS_MAX = 50              # duel cards of one player (its favourites: hub.FAVOURITES_MAX)


def clean_duels(value):
    """The duel cards a player offers: {game: ft} (parties.clean_ft: 0 free
    play, or 3..15), at most DUELS_MAX; anything else is dropped."""
    out = {}
    for game, ft in (value.items() if isinstance(value, dict) else ()):
        ft = clean_ft(ft)
        if isinstance(game, str) and GAME.match(game) and ft is not None:
            out[game] = ft
            if len(out) == DUELS_MAX:
                break
    return out


class Duels:
    def __init__(self, hub, parties, clock, card):
        self.hub, self.parties, self.clock = hub, parties, clock
        # The card of a player for another one: (player, game, viewer) -> dict
        # (app.py: the records, the games played online, the score between them).
        self.card = card
        self.fists = {}                     # (from id, to id) -> (game, when, ft)

    def _alive(self, now):
        """Drops the fist bumps that waited too long."""
        for key, (_, at, _) in list(self.fists.items()):
            if now - at > FIST_TTL:
                del self.fists[key]

    def offers(self, player, game):
        """The FT of the player's duel card in that game, or None (no card: not
        a favourite with a FT, or busy)."""
        if self.parties.party_of(player) is not None:
            return None
        return player.offering().get(game)

    def cards(self, viewer, page):
        """The cards of a page ("mame"): each free player's favourite games of
        that page with a FT, not the viewer's own. The games the viewer has
        among its favourites first, then the lowest ping."""
        if not isinstance(page, str) or not GAME.match(page + ":x"):
            return []
        prefix = page + ":"
        mine = set(getattr(viewer, "favourites", ())) | set(getattr(viewer, "duels", {}))
        out = []
        for p in list(self.hub.players.values()):
            if p is viewer:
                continue
            for game in sorted(p.offering()):
                ft = self.offers(p, game)
                if game.startswith(prefix) and ft is not None:
                    rtt = p.info.get("rtt")
                    out.append(((game not in mine, rtt if isinstance(rtt, int) else 1 << 30, p.nick, game),
                                dict(self.card(p, game, viewer), ft=ft)))
        out.sort(key=lambda x: x[0])
        return [card for _, card in out]

    def fist(self, player, to_id, game):
        """A fist bump to another player for the game of its card. [(player, message)]."""
        now = self.clock()
        self._alive(now)
        target = self.hub.players.get(to_id) if isinstance(to_id, int) and not isinstance(to_id, bool) else None
        if not (isinstance(game, str) and GAME.match(game)) or target is None or target is player:
            return [(player, {"t": "duel", "op": "error", "code": "gone"})]
        back = self.fists.get((target.id, player.id))
        back = back if back is not None and back[0] == game else None
        ft = self.offers(target, game)
        if ft is None and back is None:
            return [(player, {"t": "duel", "op": "error", "code": "gone"})]
        if self.parties.party_of(player) is not None or self.parties.party_of(target) is not None:
            return [(player, {"t": "duel", "op": "error", "code": "busy"})]
        if back is not None:
            return self.duel(target, player, game, back[2])     # the FT of the first fist's card
        self.fists[(player.id, target.id)] = (game, now, ft)
        return [(target, {"t": "duel", "op": "fist", "game": game, "ft": ft,
                          "from": self.card(player, game, target)}),
                (player, {"t": "duel", "op": "sent", "to": target.id, "game": game, "ft": ft})]

    def duel(self, first, second, game, ft):
        """The two fist bumps met: the duel. `first` (who sent the first one) is
        P1 and opens the party; `second` is in it right away."""
        # (the "fist-gone" of their own two fists would only blink before "start")
        notes = [(p, m) for p, m in self.withdraw(first) + self.withdraw(second) if p not in (first, second)]
        start = {"t": "duel", "op": "start", "game": game, "ft": ft, "p1": first.public(), "p2": second.public()}
        notes += [(first, start), (second, start)]
        party, more = self.parties.open_party(first, game, game.split(":", 1)[0], 2, ft=ft, fans=False)
        notes += more
        if isinstance(party, str):
            error = {"t": "party", "op": "error", "code": party}
            return notes + [(first, error), (second, error)]
        return notes + self.parties.admit(party, second)

    def withdraw(self, player):
        """The player's fist bumps go away (it went into a party, it left): who had one hears "fist-gone"."""
        notes = []
        for (a, b) in list(self.fists):
            if a == player.id or b == player.id:
                del self.fists[(a, b)]
                if a == player.id and b in self.hub.players:
                    notes.append((self.hub.players[b], {"t": "duel", "op": "fist-gone", "from": a}))
        return notes
