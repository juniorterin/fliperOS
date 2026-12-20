"""The ISO's emulators at their projects' latest code (admin area, page Emuladores).

Each recipe of packaging/packages that knows where its code comes from (PKG_UPSTREAM) can be rebuilt at the
project's latest commit, stable tag or release, the same one the Setup builds on a cabinet (config/fliperos-emulators
edge). The GitHub workflow Emuladores (.github/workflows/emulators.yml) does the work: it pins the newest code in the
recipe (tools/emulator-bump.sh), builds the .deb, one recipe at a time, publishes it with the update that takes it to
the cabinets and a new FliperOS version, and starts the Release workflow, which builds the ISO.

The repository's Actions run one heavy job at a time, so the queue lives here: the next request goes to GitHub only
when no run of Emuladores nor of Release is going, with every recipe queued by then (one update, one ISO).

    status(refresh)      the recipes (pinned and newest, commits behind), the queue, the request on GitHub, the last ones
    enqueue(names)       recipes to the queue
    unqueue(name)
    launch(run, force)   the update and the ISO of the .deb an earlier run built (it stopped at "Mudancas sem update no
                         main": the main had changes in no update yet), without building again; force skips that check
    tick()               every minute (adminweb.Admin.emulators_loop): follows the request, sends the next one

State: DATA_DIR/emulators.json. GitHub: FLIPEROS_GH_TOKEN (a fine-grained token of the repository with Actions read and
write, Contents read); without it the page says it is not set up.
"""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

REPO = "juniorterin/fliperOS"
WORKFLOW = "emulators.yml"
RELEASE = "release.yml"
TIMEOUT = 30
REFRESH = 1800.0              # how long the newest commit of each project is kept
LOST = 900.0                  # a dispatched request with no run after this is lost
ISO_WAIT = 3600.0             # the Release run of the new tag must show up by then
HISTORY = 30
NAME = re.compile(r"^fliperos-[a-z0-9-]+$")
GUARD_STEP = "Mudancas sem update no main"
RELEASE_STEP = "Update e versao nova"
RELEASED = re.compile(r"update (\d+) and FliperOS ([0-9.]+): (.*)")
UP_TO_DATE = "was already at the project's latest code"


class EmulatorsError(Exception):
    """code: off (no token), github (GitHub did not answer), missing (404), bad (a bad value), busy (already queued or running),
    gone (no such run to launch)."""


def urlopen_http(method, url, body=None, headers=None):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers=dict(headers or {}))
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read() if e.fp else b""


def parse_recipe(text):
    """The one-line VAR="value", VAR='value' and VAR=value assignments of a recipe, the first of each."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"""^([A-Z][A-Z0-9_]*)=(?:(["'])(.*)\2|([^\s"'#$]+))\s*$""", line)
        if m and m.group(1) not in out:
            out[m.group(1)] = m.group(3) if m.group(2) else m.group(4)
    return out


def parse_labels(text):
    """fliperos-flycast -> Flycast (the table of config/fliperos-emulators)."""
    out = {}
    for line in text.splitlines():
        cols = line.split("|")
        if len(cols) == 4 and re.match(r"^[a-z0-9-]+$", cols[0]):
            out["fliperos-" + cols[0]] = cols[3].split(" (")[0]
    return out


def parse_refs(data):
    """git ls-remote from the smart HTTP answer (info/refs?service=git-upload-pack): {ref: sha}."""
    refs, i = {}, 0
    while i + 4 <= len(data):
        try:
            size = int(data[i:i + 4], 16)
        except ValueError:
            break
        if size == 0:
            i += 4
            continue
        line = data[i + 4:i + size].decode("utf-8", "replace").rstrip("\n").split("\0")[0]
        i += size
        if line.startswith("#"):
            continue
        sha, _, ref = line.partition(" ")
        if re.match(r"^[0-9a-f]{40}$", sha) and ref:
            refs[ref] = sha
    return refs


def version_key(text):
    """sort -V, near enough for tags: numbers as numbers."""
    return [(0, int(p), "") if p.isdigit() else (1, 0, p) for p in re.findall(r"\d+|\D+", text)]


def is_commit(pin):
    return bool(re.match(r"^[0-9a-f]{40}$", pin or ""))


class Emulators:
    def __init__(self, token="", repo=REPO, path=None, http=None, clock=time.time):
        self.token, self.repo, self.clock = token or "", repo or REPO, clock
        self.path = path
        self.http = http or urlopen_http
        self.lock = threading.Lock()
        self.cache, self.cache_at = None, 0.0

    @classmethod
    def from_env(cls, env):
        data = env.get("DATA_DIR", "/data")
        return cls(env.get("FLIPEROS_GH_TOKEN", ""), env.get("FLIPEROS_GH_REPO") or REPO,
                   os.path.join(data, "emulators.json"))

    @property
    def configured(self):
        return bool(self.token)

    # -- GitHub --
    def _get(self, url, api=True):
        headers = {"User-Agent": "fliperos-admin"}
        if api:
            headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                            "Authorization": "Bearer " + self.token})
        try:
            status, body = self.http("GET", url, None, headers)
        except (OSError, ValueError):
            raise EmulatorsError("github")
        if status == 404:
            raise EmulatorsError("missing")
        if status != 200:
            raise EmulatorsError("github")
        return body

    def api(self, path, method="GET", body=None):
        if not self.configured:
            raise EmulatorsError("off")
        url = "https://api.github.com" + path
        if method == "GET":
            return json.loads(self._get(url).decode("utf-8", "replace"))
        headers = {"User-Agent": "fliperos-admin", "Accept": "application/vnd.github+json",
                   "X-GitHub-Api-Version": "2022-11-28", "Authorization": "Bearer " + self.token}
        try:
            status, data = self.http(method, url, body, headers)
        except (OSError, ValueError):
            raise EmulatorsError("github")
        if status >= 300:
            raise EmulatorsError("github")
        return json.loads(data.decode("utf-8", "replace")) if data and data.strip() else {}

    def raw(self, path):
        return self._get("https://raw.githubusercontent.com/%s/main/%s" % (self.repo, path), api=False) \
            .decode("utf-8", "replace")

    # -- The recipes --
    def newest(self, recipe):
        """The newest code of the recipe's project, as config/fliperos-emulators edge asks for it."""
        upstream = recipe["PKG_UPSTREAM"].rstrip("/")
        project = upstream[len("https://github.com/"):] if upstream.startswith("https://github.com/") else None
        if recipe.get("PKG_EDGE_RELEASE"):
            if project is None:
                raise EmulatorsError("github")
            return self.api("/repos/%s/releases/latest" % project).get("tag_name") or None
        refs = parse_refs(self._get(upstream + ".git/info/refs?service=git-upload-pack", api=False))
        if recipe.get("PKG_EDGE_TAGS"):
            pattern = re.compile(recipe["PKG_EDGE_TAGS"])
            tags = [r[len("refs/tags/"):] for r in refs if r.startswith("refs/tags/") and not r.endswith("^{}")]
            tags = sorted((t for t in tags if pattern.search(t)), key=version_key)
            return tags[-1] if tags else None
        return refs.get("HEAD")

    def recipes(self):
        listing = self.api("/repos/%s/contents/packaging/packages?ref=main" % self.repo)
        try:
            labels = parse_labels(self.raw("config/fliperos-emulators"))
        except EmulatorsError:
            labels = {}
        out = []
        for entry in listing if isinstance(listing, list) else []:
            name = str(entry.get("name", ""))
            if not name.endswith(".sh") or not NAME.match(name[:-3]):
                continue
            recipe = parse_recipe(self.raw("packaging/packages/" + name))
            if "PKG_UPSTREAM" not in recipe or recipe.get("PKG_COMMIT_VAR") not in recipe:
                continue
            name = name[:-3]
            pinned = recipe[recipe["PKG_COMMIT_VAR"]]
            row = {"name": name, "label": labels.get(name, name[len("fliperos-"):]), "upstream": recipe["PKG_UPSTREAM"],
                   "pinned": pinned, "version": "%s-%s" % (recipe.get("PKG_VERSION", "?"), recipe.get("PKG_REVISION", "?")),
                   "kind": "release" if recipe.get("PKG_EDGE_RELEASE") else "tag" if recipe.get("PKG_EDGE_TAGS") else "commit",
                   "newest": None, "behind": None, "error": None}
            try:
                row["newest"] = self.newest(recipe)
                if row["newest"] and row["newest"] != pinned and row["kind"] == "commit" and is_commit(pinned):
                    project = recipe["PKG_UPSTREAM"].rstrip("/")[len("https://github.com/"):]
                    row["behind"] = self.api("/repos/%s/compare/%s...%s" % (project, pinned, row["newest"])).get("ahead_by")
            except EmulatorsError:
                row["error"] = "github"
            out.append(row)
        return sorted(out, key=lambda r: r["label"].lower())

    # -- State --
    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                state = json.load(f)
        except (OSError, ValueError, TypeError):
            state = {}
        state.setdefault("queue", [])
        state.setdefault("launch", None)
        state.setdefault("current", None)
        state.setdefault("history", [])
        state.setdefault("next", 1)
        state.setdefault("busy", False)
        return state

    def save(self, state):
        if not self.path:
            return
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(tmp, self.path)

    # -- The page --
    def status(self, refresh=False):
        if not self.configured:
            raise EmulatorsError("off")
        if refresh or self.cache is None or self.clock() - self.cache_at >= REFRESH:
            self.cache, self.cache_at = self.recipes(), self.clock()
        with self.lock:
            state = self.load()
        return {"repo": self.repo, "emulators": self.cache, "checked": self.cache_at, "queue": state["queue"],
                "launch": state["launch"], "current": state["current"], "history": state["history"],
                "busy": state["busy"]}

    def enqueue(self, names):
        if not self.configured:
            raise EmulatorsError("off")
        if not isinstance(names, list) or not names or len(names) > 30 or \
                not all(isinstance(n, str) and NAME.match(n) for n in names):
            raise EmulatorsError("bad")
        known = {r["name"] for r in (self.cache or self.recipes())}
        if not set(names) <= known:
            raise EmulatorsError("bad")
        with self.lock:
            state = self.load()
            running = set((state["current"] or {}).get("recipes") or [])
            added = [n for n in dict.fromkeys(names) if n not in state["queue"] and n not in running]
            if not added:
                raise EmulatorsError("busy")
            state["queue"] += added
            self.save(state)
        return {"queue": state["queue"], "added": added}

    def unqueue(self, name):
        with self.lock:
            state = self.load()
            if name not in state["queue"]:
                raise EmulatorsError("gone")
            state["queue"].remove(name)
            self.save(state)
        return {"queue": state["queue"]}

    def launch(self, run, force):
        if not self.configured:
            raise EmulatorsError("off")
        if isinstance(run, bool) or not isinstance(run, int) or not isinstance(force, bool):
            raise EmulatorsError("bad")
        with self.lock:
            state = self.load()
            if not any(h.get("run") == run and h.get("built") for h in state["history"]):
                raise EmulatorsError("gone")
            if state["launch"] or (state["current"] or {}).get("from_run") == run:
                raise EmulatorsError("busy")
            state["launch"] = {"run": run, "force": force}
            self.save(state)
        return {"launch": state["launch"]}

    # -- Following GitHub --
    def runs(self, workflow, query=""):
        """The workflow's last runs (none if it is not in the main yet)."""
        try:
            data = self.api("/repos/%s/actions/workflows/%s/runs?per_page=20%s" % (self.repo, workflow, query))
        except EmulatorsError as e:
            if str(e) == "missing":
                return []
            raise
        return data.get("workflow_runs") or []

    def active(self):
        return any(r.get("status") != "completed" for wf in (WORKFLOW, RELEASE) for r in self.runs(wf))

    def summarize(self, run_id):
        """What a finished run of Emuladores did: each recipe, the check of the main, the update and the version."""
        jobs = self.api("/repos/%s/actions/runs/%d/jobs?per_page=100" % (self.repo, run_id)).get("jobs") or []
        out = {"builds": {}, "blocked": False, "built": False, "version": None, "update": None, "title": None}
        for job in jobs:
            m = re.match(r"^build \((fliperos-[a-z0-9-]+)\)$", job.get("name", ""))
            notes = []
            if m or job.get("name") == "release":
                try:
                    notes = [a.get("message", "") for a in self.api("/repos/%s/check-runs/%d/annotations" %
                                                                       (self.repo, job["id"]))]
                except EmulatorsError:
                    notes = []
            if m:
                done = job.get("conclusion")
                if done == "success" and any(UP_TO_DATE in t for t in notes):
                    done = "uptodate"
                elif done == "success":
                    out["built"] = True
                out["builds"][m.group(1)] = done
            elif job.get("name") == "release":
                for step in job.get("steps") or []:
                    if step.get("name") == GUARD_STEP and step.get("conclusion") == "failure":
                        out["blocked"] = True
                for t in notes:
                    hit = RELEASED.search(t)
                    if hit:
                        out["update"], out["version"], out["title"] = int(hit.group(1)), hit.group(2), hit.group(3)
        return out

    def finish(self, state, result):
        cur = dict(state["current"], result=result, finished=self.clock())
        state["history"] = ([cur] + state["history"])[:HISTORY]
        state["current"] = None

    def tick(self):
        if not self.configured:
            return
        with self.lock:
            state = self.load()
            self._follow(state)
            state["busy"] = self.active()
            if state["current"] is None and not state["busy"] and (state["launch"] or state["queue"]):
                self._send(state)
            self.save(state)

    def _follow(self, state):
        cur, now = state["current"], self.clock()
        if cur is None:
            return
        if not cur.get("run"):
            prefix = "Emuladores #%d:" % cur["request"]
            for r in self.runs(WORKFLOW, "&event=workflow_dispatch"):
                if str(r.get("display_title", "")).startswith(prefix):
                    cur.update(run=r["id"], url=r.get("html_url"))
                    break
            else:
                if now - cur["at"] > LOST:
                    self.finish(state, "lost")
                return
        if cur["phase"] == "build":
            run = self.api("/repos/%s/actions/runs/%d" % (self.repo, cur["run"]))
            cur["status"] = run.get("status")
            if run.get("status") != "completed":
                return
            cur.update(self.summarize(cur["run"]))
            if cur.get("from_run"):
                cur["built"] = True
            if cur["version"]:
                cur.update(phase="iso", iso_since=now)
            elif cur["blocked"]:
                self.finish(state, "blocked")
                return
            else:
                failed = [r for r, c in cur["builds"].items() if c not in ("success", "uptodate")]
                self.finish(state, "failed" if failed or run.get("conclusion") != "success" else "nothing")
                return
        if cur["phase"] == "iso":
            for r in self.runs(RELEASE):
                if r.get("head_branch") == cur["version"]:
                    cur.update(iso_run=r["id"], iso_url=r.get("html_url"), iso_status=r.get("status"))
                    if r.get("status") == "completed":
                        self.finish(state, "ok" if r.get("conclusion") == "success" else "iso_failed")
                    return
            if now - cur["iso_since"] > ISO_WAIT:
                self.finish(state, "iso_missing")

    def _send(self, state):
        request = state["next"]
        state["next"] += 1
        launch = state["launch"]
        inputs = {"request": "#%d" % request}
        if launch:
            inputs.update(from_run=str(launch["run"]), force="true" if launch["force"] else "false")
            recipes = [h for h in state["history"] if h.get("run") == launch["run"]][0].get("recipes", []) \
                if any(h.get("run") == launch["run"] for h in state["history"]) else []
        else:
            recipes = list(state["queue"])
            inputs["recipes"] = " ".join(recipes)
        self.api("/repos/%s/actions/workflows/%s/dispatches" % (self.repo, WORKFLOW), "POST",
                 {"ref": "main", "inputs": inputs})
        state["current"] = {"request": request, "recipes": recipes, "at": self.clock(), "phase": "build",
                            "run": None, "from_run": launch["run"] if launch else None,
                            "force": bool(launch and launch["force"])}
        if launch:
            state["launch"] = None
        else:
            state["queue"] = []
