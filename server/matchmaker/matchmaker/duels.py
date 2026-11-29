"""Duels (phase 3): the fist bumps of the Matchmaker's cards, and the duel
when two of them meet.

A player that looks for a duel in a game (its presence: state "looking" and
the game) is a card to the others on that game's page ("cards"). A fist bump
goes from one player to another for the game of the card; the one who sends
it looks for that game from then on. Two fist bumps between the same two
players for the same game make a duel: a party of two in first to DUEL_FT
(parties.open_party with no notice to the fans, and the other one admitted
right away), whose host, P1, is the one who sent the first fist bump.

A fist bump lasts FIST_TTL seconds; one that stops looking (it went back to
the list, it is in a party, it left) takes its fist bumps back, and whoever
had one from it hears "fist-gone".
"""
from .hub import GAME

FIST_TTL = 600.0            # seconds a fist bump waits for the other one
DUEL_FT = 5                 # a duel is a first to 5


class Duels:
    def __init__(self, hub, parties, clock, card):
        self.hub, self.parties, self.clock = hub, parties, clock
        # The card of a player for another one: (player, game, viewer) -> dict
        # (app.py: the records, the games played online, the score between them).
        self.card = card
        self.fists = {}                     # (from id, to id) -> (game, when)

    def _alive(self, now):
        """Drops the fist bumps that waited too long."""
        for key, (_, at) in list(self.fists.items()):
            if now - at > FIST_TTL:
                del self.fists[key]

    def looking(self, player, game=None):
        """The player looks for a duel (in that game, if given), is shown and is not in a party."""
        info = player.info
        return (info.get("state") == "looking" and info.get("show", True) and info.get("game")
                and (game is None or info.get("game") == game) and self.parties.party_of(player) is None)

    def cards(self, viewer, page):
        """The cards of a page ("mame"): who looks for a duel in its games, not the viewer."""
        if not isinstance(page, str) or not GAME.match(page + ":x"):
            return []
        prefix = page + ":"
        return [self.card(p, p.info["game"], viewer) for p in list(self.hub.players.values())
                if p is not viewer and self.looking(p) and str(p.info.get("game")).startswith(prefix)]

    def fist(self, player, to_id, game):
        """A fist bump to another player for the game of its card. [(player, message)]."""
        now = self.clock()
        self._alive(now)
        target = self.hub.players.get(to_id) if isinstance(to_id, int) and not isinstance(to_id, bool) else None
        if not (isinstance(game, str) and GAME.match(game)) or target is None or target is player:
            return [(player, {"t": "duel", "op": "error", "code": "gone"})]
        if not self.looking(target, game) and (target.id, player.id) not in self.fists:
            return [(player, {"t": "duel", "op": "error", "code": "gone"})]
        if self.parties.party_of(player) is not None:
            return [(player, {"t": "duel", "op": "error", "code": "busy"})]
        # Who sends a fist bump looks for that game too (its card shows to the other one).
        self.hub.update(player, {"state": "looking", "game": game})
        back = self.fists.get((target.id, player.id))
        if back is not None and back[0] == game:
            return self.duel(target, player, game)
        self.fists[(player.id, target.id)] = (game, now)
        return [(target, {"t": "duel", "op": "fist", "game": game, "from": self.card(player, game, target)}),
                (player, {"t": "duel", "op": "sent", "to": target.id, "game": game})]

    def duel(self, first, second, game):
        """The two fist bumps met: the duel. `first` (who sent the first one) is
        P1 and opens the party; `second` is in it right away."""
        # (the "fist-gone" of their own two fists would only blink before "start")
        notes = [(p, m) for p, m in self.withdraw(first) + self.withdraw(second) if p not in (first, second)]
        start ={"t": "duel", "op": "start", "game": game, "ft": DUEL_FT,
                 "p1": first.public(), "p2": second.public()}
        notes += [(first, start), (second, start)]
        emu = first.info.get("emu") or game.split(":", 1)[0]
        party, more = self.parties.open_party(first, game, emu, 2, ft=DUEL_FT, fans=False)
        notes += more
        if isinstance(party, str):
            error = {"t": "party", "op": "error", "code": party}
            return notes + [(first, error), (second, error)]
        return notes + self.parties.admit(party, second)

    def withdraw(self, player):
        """The player's fist bumps go away (it stopped looking): who had one hears "fist-gone"."""
        notes = []
        for (a, b), _ in list(self.fists.items()):
            if a == player.id or b == player.id:
                del self.fists[(a, b)]
                if a == player.id and b in self.hub.players:
                    notes.append((self.hub.players[b], {"t": "duel", "op": "fist-gone", "from": a}))
        return notes
