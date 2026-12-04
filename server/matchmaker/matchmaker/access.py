"""Who may open the admin area: Cloudflare Access (Zero Trust) asks for the
login before the page loads, and passes the admin's token to the server in
the Cf-Access-Jwt-Assertion header. The server checks that token again
(anything that reaches port 8081 without Cloudflare, from the LAN or another
container, carries none): an RS256 JWT signed by the team's keys
(https://TEAM.cloudflareaccess.com/cdn-cgi/access/certs), for this
application (aud), not expired, of an e-mail in ADMIN_EMAILS.

Without CF_ACCESS_TEAM, CF_ACCESS_AUD and ADMIN_EMAILS nobody gets in: the
admin area is closed until it is set up.
"""
import asyncio
import base64
import json
import time
import urllib.request

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

HEADER = "Cf-Access-Jwt-Assertion"
CERTS = "https://%s.cloudflareaccess.com/cdn-cgi/access/certs"
USER_AGENT = "FliperOS-Matchmaker-Server/1"
KEYS_TTL = 3600         # seconds the team's keys are kept
REFETCH_GAP = 30        # a token with an unknown key fetches them again, at most this often
LEEWAY = 60             # seconds of clock difference allowed


def b64d(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


def rsa_key(jwk):
    n = int.from_bytes(b64d(jwk["n"]), "big")
    e = int.from_bytes(b64d(jwk["e"]), "big")
    return rsa.RSAPublicNumbers(e, n).public_key()


class Access:
    def __init__(self, team="", aud="", emails=(), origin="", certs_url=None, fetch=None, clock=time.time):
        self.team = (team or "").strip()
        self.aud = (aud or "").strip()
        self.emails = {e.strip().lower() for e in emails if e and e.strip()}
        self.origin = (origin or "").strip().rstrip("/")
        self.certs_url = certs_url or (CERTS % self.team if self.team else "")
        self.issuer = "https://%s.cloudflareaccess.com" % self.team
        self.fetch = fetch or fetch_json
        self.clock = clock
        self.keys, self.fetched = {}, 0.0

    @classmethod
    def from_env(cls, env):
        return cls(env.get("CF_ACCESS_TEAM"), env.get("CF_ACCESS_AUD"), (env.get("ADMIN_EMAILS") or "").split(","),
                   env.get("ADMIN_ORIGIN") or "https://fliperos-admin.juniorter.in", env.get("CF_ACCESS_CERTS_URL"))

    @property
    def configured(self):
        return bool(self.team and self.aud and self.emails)

    async def _key(self, kid):
        now = self.clock()
        stale = now - self.fetched > KEYS_TTL
        if (kid not in self.keys and now - self.fetched > REFETCH_GAP) or stale:
            try:
                answer = await asyncio.to_thread(self.fetch, self.certs_url)
                keys = {k["kid"]: rsa_key(k) for k in answer.get("keys", []) if k.get("kty") == "RSA" and "kid" in k}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                keys = None
            self.fetched = now
            if keys:
                self.keys = keys
        return self.keys.get(kid)

    async def email(self, token):
        """The admin's e-mail if the token lets it in; None otherwise."""
        if not self.configured or not isinstance(token, str) or token.count(".") != 2:
            return None
        head64, body64, sig64 = token.split(".")
        try:
            head = json.loads(b64d(head64))
            body = json.loads(b64d(body64))
            sig = b64d(sig64)
        except (ValueError, TypeError):
            return None
        if not isinstance(head, dict) or not isinstance(body, dict) or head.get("alg") != "RS256":
            return None
        key = await self._key(head.get("kid"))
        if key is None:
            return None
        try:
            key.verify(sig, (head64 + "." + body64).encode(), padding.PKCS1v15(), hashes.SHA256())
        except InvalidSignature:
            return None
        aud = body.get("aud")
        auds = aud if isinstance(aud, list) else [aud]
        now = self.clock()
        if self.aud not in auds or body.get("iss") != self.issuer:
            return None
        exp = body.get("exp")
        if not isinstance(exp, (int, float)) or exp + LEEWAY < now:
            return None
        nbf = body.get("nbf")
        if isinstance(nbf, (int, float)) and nbf - LEEWAY > now:
            return None
        email = body.get("email")
        if not isinstance(email, str) or email.lower() not in self.emails:
            return None
        return email.lower()

    def origin_ok(self, origin):
        """A WebSocket opened by this site's own page (not another site's page with the admin's cookie)."""
        return bool(self.origin) and (origin or "").rstrip("/") == self.origin
