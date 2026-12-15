"""The packages the Telegram group's bot checked (admin area, page Pacotes).

The bot (tools/telegram-customgame.py) checks every custom game package and
frontend theme sent to the group (ClamAV, VirusTotal) and keeps, in the group's
Worker (tools/telegram-translate/worker.js), the signed verdict the cabinets
read and a record for us: the name, who sent it, what the scanners said, what
the bot did (posted, held for a moderator, revoked) and the Worker's request.

    list()               GET  {VERIFY_URL}/checks            (header x-fliperos-key: VERIFY_KEY)
    get(sha)             GET  {VERIFY_URL}/checks/<sha256>
    approve(sha)         the workflow "Telegram custom game" with the request and approve=true: the bot checks it
                         again, posts the card and signs it "ok" (released by a moderator)
    revoke(sha, reason)  the same workflow with revoke="<sha256> <reason>": the cabinets stop installing it

Only the bot holds the signing key, so both actions go through the workflow
(GITHUB_TOKEN: a fine-grained token of GITHUB_REPO with Actions: read and write).
Without VERIFY_KEY the page says it is not set up.
"""
import json
import re
import urllib.error
import urllib.request

SHA = re.compile(r"^[0-9a-f]{64}$")
WORKFLOW = "telegram-customgame.yml"
TIMEOUT = 20


class PackagesError(Exception):
    """code: off (not set up), gone (no such package), request (no request to release it), upstream (the Worker or GitHub
    failed), bad (a bad value)."""


class Packages:
    def __init__(self, url="", key="", github_token="", repo="", opener=None):
        self.url, self.key = (url or "").rstrip("/"), key or ""
        self.github_token, self.repo = github_token or "", repo or ""
        self.opener = opener or urllib.request.urlopen

    @classmethod
    def from_env(cls, env):
        return cls(env.get("VERIFY_URL") or "https://fliperos-verify.juniorter.in", env.get("VERIFY_KEY", ""),
                   env.get("GITHUB_TOKEN", ""), env.get("GITHUB_REPO") or "juniorterin/fliperOS")

    @property
    def configured(self):
        return bool(self.url and self.key)

    @property
    def can_act(self):
        return bool(self.configured and self.github_token and self.repo)

    def _call(self, req):
        try:
            with self.opener(req, timeout=TIMEOUT) as r:
                body = r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise PackagesError("gone")
            raise PackagesError("upstream")
        except (OSError, ValueError):
            raise PackagesError("upstream")
        return json.loads(body.decode("utf-8", "replace")) if body.strip() else {}

    def _worker(self, path):
        if not self.configured:
            raise PackagesError("off")
        return self._call(urllib.request.Request(self.url + path, headers={"x-fliperos-key": self.key,
                                                                           "user-agent": "fliperos-admin"}))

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

    def _dispatch(self, inputs):
        if not self.can_act:
            raise PackagesError("off")
        req = urllib.request.Request(
            "https://api.github.com/repos/%s/actions/workflows/%s/dispatches" % (self.repo, WORKFLOW),
            data=json.dumps({"ref": "main", "inputs": inputs}).encode(), method="POST",
            headers={"authorization": "Bearer " + self.github_token, "accept": "application/vnd.github+json",
                     "content-type": "application/json", "user-agent": "fliperos-admin",
                     "x-github-api-version": "2022-11-28"})
        self._call(req)

    def approve(self, sha):
        record = self.get(sha)
        request = record.get("request")
        if not isinstance(request, str) or not request.strip():
            raise PackagesError("request")
        self._dispatch({"payload": request, "approve": "true"})
        return {"sha256": sha, "name": record.get("name", "")}

    def revoke(self, sha, reason):
        if not isinstance(sha, str) or not SHA.match(sha):
            raise PackagesError("bad")
        reason = " ".join(str(reason or "").split())
        if not 3 <= len(reason) <= 200:
            raise PackagesError("bad")
        self._dispatch({"revoke": "%s %s" % (sha, reason)})
        return {"sha256": sha}
