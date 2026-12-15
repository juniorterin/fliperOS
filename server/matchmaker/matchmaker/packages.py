"""The packages the Telegram group's bot checked (admin area, page Pacotes).

The bot (tools/telegram-customgame.py) checks every custom game package and
frontend theme sent to the group (ClamAV, VirusTotal) and keeps, in the group's
Worker (tools/telegram-translate/worker.js), the signed verdict the cabinets
read and a record for us: the name, who sent it, what the scanners said, what
the bot did (posted, held for a moderator, revoked) and the Worker's request.

    list()               GET  {VERIFY_URL}/checks            (header x-fliperos-key: VERIFY_KEY)
    get(sha)             GET  {VERIFY_URL}/checks/<sha256>
    approve(sha)         POST {VERIFY_URL}/moderate  {"action": "approve", "sha256"}: the Worker runs the bot's
                         workflow with the request it kept; the bot checks it again, posts the card and signs it
                         "ok" (released by a moderator)
    revoke(sha, reason)  POST {VERIFY_URL}/moderate  {"action": "revoke", "sha256", "reason"}: the bot signs it
                         "revoked" and the cabinets stop installing it

Only the bot holds the signing key, so both actions go through its workflow, which the Worker starts with the
GitHub token it already has for the packages: here only VERIFY_KEY is needed. Without it the page says it is not
set up.
"""
import json
import re
import urllib.error
import urllib.request

SHA = re.compile(r"^[0-9a-f]{64}$")
TIMEOUT = 20


class PackagesError(Exception):
    """code: off (not set up), gone (no such package), request (no request to release it), upstream (the Worker or GitHub
    failed), bad (a bad value)."""


class Packages:
    def __init__(self, url="", key="", opener=None):
        self.url, self.key = (url or "").rstrip("/"), key or ""
        self.opener = opener or urllib.request.urlopen

    @classmethod
    def from_env(cls, env):
        return cls(env.get("VERIFY_URL") or "https://fliperos-verify.juniorter.in", env.get("VERIFY_KEY", ""))

    @property
    def configured(self):
        return bool(self.url and self.key)

    can_act = configured

    def _call(self, req):
        try:
            with self.opener(req, timeout=TIMEOUT) as r:
                body = r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise PackagesError("gone")
            if e.code == 409:
                raise PackagesError("request")
            raise PackagesError("upstream")
        except (OSError, ValueError):
            raise PackagesError("upstream")
        return json.loads(body.decode("utf-8", "replace")) if body.strip() else {}

    def _worker(self, path, body=None):
        if not self.configured:
            raise PackagesError("off")
        headers = {"x-fliperos-key": self.key, "user-agent": "fliperos-admin"}
        if body is not None:
            headers["content-type"] = "application/json"
        return self._call(urllib.request.Request(self.url + path, headers=headers,
                                                 data=None if body is None else json.dumps(body).encode(),
                                                 method="GET" if body is None else "POST"))

    def list(self):
        data = self._worker("/checks")
        checks = data.get("checks") if isinstance(data, dict) else None
        return {"checks": checks if isinstance(checks, list) else [], "can_act": self.can_act}

    def get(self, sha):
        if not isinstance(sha, str) or not SHA.match(sha):
            raise PackagesError("bad")
        data = self._worker("/checks/" + sha)
        if not isinstance(data, dict) or not data:
            raise PackagesError("gone")
        return data

    def approve(self, sha):
        if not isinstance(sha, str) or not SHA.match(sha):
            raise PackagesError("bad")
        done = self._worker("/moderate", {"action": "approve", "sha256": sha})
        return {"sha256": sha, "name": done.get("name", "") if isinstance(done, dict) else ""}

    def revoke(self, sha, reason):
        if not isinstance(sha, str) or not SHA.match(sha):
            raise PackagesError("bad")
        reason = " ".join(str(reason or "").split())
        if not 3 <= len(reason) <= 200:
            raise PackagesError("bad")
        self._worker("/moderate", {"action": "revoke", "sha256": sha, "reason": reason})
        return {"sha256": sha}
