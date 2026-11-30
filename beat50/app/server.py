"""The local app's server: routes, security (Host and token) and lifecycle (it lives as long as its window)."""
import json
import re
import secrets
import threading
import urllib.request
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .. import config, profile, webkit
from ..errors import Beat50Error
from . import consent, drafts, i18n, jobs, marks, state, trash, views

STATIC = Path(__file__).parent / "static"
STATIC_FILES = {"app.css": "text/css; charset=utf-8", "app.js": "text/javascript; charset=utf-8"}
# Selection id: YYYYMMDD_HHMMSS; the first ones, from before on-demand selections, are YYYY-MM.
SELECTION = re.compile(r"^(\d{8}_\d{6}|\d{4}-\d{2})$")
MAX_PERIOD_DAYS = 366
# Errors whose cause is not the request itself: a retry later or a sign-in may fix them.
CONFLICTS = {"busy", "session_expired", "login_already", "consent_required", "playlist_changed", "draft_changed"}
# Routes that read the Beatport session (in a window of beat50's): only with the user's consent.
SESSION_ROUTES = ("/api/generate", "/api/session/check", "/api/login/start", "/api/playlist/",
                  "/api/playlists", "/api/my/")


def _period(body):
    """The since/until chosen in the app, validated; (None, None) when none were chosen."""
    if not body.get("since") and not body.get("until"):
        return None, None
    try:
        since, until = date.fromisoformat(body["since"]), date.fromisoformat(body["until"])
    except (KeyError, TypeError, ValueError):
        raise Beat50Error("period_format", "Dates must be YYYY-MM-DD.") from None
    if until > date.today():
        raise Beat50Error("period_future", "'until' cannot be later than today.")
    if since > until:
        raise Beat50Error("period_order", "'since' cannot be later than 'until'.")
    if (until - since).days > MAX_PERIOD_DAYS:
        raise Beat50Error("period_too_long", "The period cannot be longer than a year.")
    return since, until


def _genre_prefs(body):
    """The Genres dialog's choices, validated: levels by genre id (only the ones in config.GENRE_LEVELS) and the
    genre chosen with "Only", or None."""
    levels, only = body.get("levels", {}), body.get("only")
    if not (isinstance(levels, dict) and all(_digits(k) and isinstance(v, (int, float)) and not isinstance(v, bool)
                                              and v in config.GENRE_LEVELS for k, v in levels.items())):
        raise Beat50Error("bad_request", "\"levels\" must map genre ids to levels.")
    if only is not None and not (isinstance(only, int) and not isinstance(only, bool)):
        raise Beat50Error("bad_request", "\"only\" must be a genre id or null.")
    return {"levels": {k: v for k, v in levels.items() if v != 1}, "only": only}


def _selections():
    if not config.CRATES_DIR.exists():
        return []
    return [(f.stem, len(json.loads(f.read_text()).get("tracks", [])))
            for f in sorted(config.CRATES_DIR.glob("*.json"), reverse=True) if SELECTION.match(f.stem)]


def _crate(selection):
    path = config.CRATES_DIR / f"{selection}.json"
    return json.loads(path.read_text()) if SELECTION.match(selection) and path.exists() else None


def _delete(selection):
    """Moves a selection and its marks (stars, record of its playlists) to the Trash. Its tracks may then show up
    in new selections again; the playlists on Beatport are left as they are."""
    trash.move(config.CRATES_DIR / f"{selection}.json")
    marks_file = config.MARKS_DIR / f"{selection}.json"
    if marks_file.exists():
        trash.move(marks_file)


class App(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port):
        super().__init__((config.APP_HOST, port), Handler)
        bound = self.server_address[1]
        self.token = secrets.token_urlsafe(24)
        self.lang = "en"  # the language of the last page shown, for the quit dialog
        # Only these Host values: a site pointing its domain at 127.0.0.1 (DNS rebinding) gets a 403.
        self.hosts = {f"127.0.0.1:{bound}", f"localhost:{bound}"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # keep the log for real errors

    def _lang(self):
        return i18n.pick(self.headers.get("Cookie"), self.headers.get("Accept-Language"))

    def _send(self, status, body, content_type, extra=None):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, obj):
        self._send(status, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def _fail(self, status, code, params=None, fallback=""):
        self._json(status, {"error": i18n.error(self._lang(), code, params, fallback)})

    def _state(self):
        st = dict(state.read(), login_pending=jobs.login_pending())
        # A `running` with nobody working comes from a process that died halfway (Mac switched off).
        if st.get("running") and not jobs.busy() and not state.lock_owner():
            st["running"] = None
        return st

    def do_GET(self):
        if self.headers.get("Host") not in self.server.hosts:
            return self._json(403, {"error": "host not allowed"})
        path = self.path.split("?")[0]
        if path == "/api/health":
            return self._json(200, {"app": "beat50"})
        if path == "/api/state":
            return self._json(200, self._state())
        if path.startswith("/static/") and path[len("/static/"):] in STATIC_FILES:
            name = path[len("/static/"):]
            return self._send(200, (STATIC / name).read_bytes(), STATIC_FILES[name])
        if path == "/":
            selections = _selections()
            if selections:
                return self._send(302, "", "text/plain", {"Location": f"/crate/{selections[0][0]}"})
            return self._page(None, None)
        if path == "/playlists":
            return self._page(None, None, my="list")
        if path.startswith("/playlists/") and _digits(path[len("/playlists/"):]):
            return self._page(None, None, my=int(path[len("/playlists/"):]))
        if path.startswith("/drafts/"):
            draft = drafts.read(path[len("/drafts/"):])
            if draft is not None:
                return self._page(None, None, draft=draft)
        if path.startswith("/crate/"):
            selection, _, rest = path[len("/crate/"):].partition("/playlist/")
            crate = _crate(selection)
            if crate is not None and not rest:
                return self._page(selection, crate)
            playlist = marks.find_playlist(selection, int(rest)) if crate and _digits(rest) else None
            if playlist is not None:
                return self._page(selection, crate, playlist)
        return self._fail(404, "not_found")

    def _page(self, selection, crate, playlist=None, my=None, draft=None):
        st = dict(self._state(), consent=consent.granted())
        self.server.lang = self._lang()
        html = views.render_page(selection, crate, _selections(), st, self.server.token, date.today(),
                                 marks.read(selection) if selection else None, self.server.lang, playlist,
                                 profile.read_profile(), my, drafts.list_all(), draft)
        self._send(200, html, "text/html; charset=utf-8")

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else {}
        if not isinstance(body, dict):
            raise ValueError("the body must be a JSON object")
        return body

    def do_POST(self):
        if self.headers.get("Host") not in self.server.hosts:
            return self._json(403, {"error": "host not allowed"})
        path = self.path.split("?")[0]
        try:
            body = self._body()
        except ValueError as e:
            return self._fail(400, "bad_request", fallback=str(e))
        sent = self.headers.get("X-Beat50-Token", "").encode()
        if not secrets.compare_digest(sent, self.server.token.encode()):
            return self._json(403, {"error": "invalid token"})
        try:
            return self._action(path, body)
        except Beat50Error as e:
            return self._fail(409 if e.code in CONFLICTS else 400, e.code, e.params, str(e))
        except Exception as e:
            return self._json(500, {"error": str(e)})

    def _action(self, path, body):
        if path == "/api/consent":
            if not isinstance(body.get("on"), bool):
                raise Beat50Error("bad_request", "Missing \"on\" (true or false).")
            consent.grant() if body["on"] else consent.revoke()
            return self._json(200, {"ok": True})
        if path == "/api/help-seen":  # the onboarding has been shown; local only, reads nothing from Beatport
            state.update(help_seen=True)
            return self._json(200, {"ok": True})
        if path == "/api/genres":  # the next selection's genre preferences; local only
            prefs = _genre_prefs(body)
            if jobs.busy() or state.lock_owner():
                raise state.Busy("busy", "beat50 is already busy.")
            state.update(genre_prefs=prefs)
            return self._json(200, {"ok": True})
        if path.startswith(SESSION_ROUTES) and not path.endswith("/forget"):  # forgetting is only local
            consent.require()
        if path == "/api/generate":
            since, until = _period(body)
            jobs.start_generation(since=since, until=until)
            return self._json(202, {"ok": True})
        if path == "/api/session/check":
            return self._json(200, {"active": jobs.check_session()})
        if path == "/api/login/start":
            jobs.login_start()
            return self._json(200, {"ok": True})
        if path == "/api/playlists":  # the user's own playlists, to add the starred tracks to one
            if jobs.busy() or state.lock_owner():
                raise state.Busy("busy", "beat50 is already busy.")
            return self._json(200, {"playlists": jobs.list_playlists()})
        if path == "/api/drafts/add" or path.startswith("/api/draft/"):  # local, except uploading one
            return self._draft_action(path, body)
        if path.startswith("/api/my/"):  # the playlist manager: the user's own playlists on Beatport
            return self._my_action(path[len("/api/my/"):], body)
        if path.startswith("/api/star/"):
            parts = path[len("/api/star/"):].split("/")
            crate = _crate(parts[0]) if len(parts) == 2 else None
            if crate is None or not _digits(parts[1]):
                return self._fail(404, "not_found")
            ids = {t["id"] for t in crate["tracks"]}
            if int(parts[1]) not in ids:
                raise Beat50Error("not_in_selection", "That track is not in this selection.")
            if not isinstance(body.get("on"), bool):
                raise Beat50Error("bad_request", "Missing \"on\" (true or false).")
            starred = marks.set_star(parts[0], int(parts[1]), body["on"])
            return self._json(200, {"starred": len([t for t in starred if t in ids])})
        if path.startswith("/api/playlist/"):
            selection, slash, rest = path[len("/api/playlist/"):].partition("/")
            playlist_id, _, action = rest.partition("/")
            if _crate(selection) is None or (slash and not _digits(playlist_id)):
                return self._fail(404, "not_found")
            if slash:
                return self._playlist_action(selection, int(playlist_id), action, body)
            if jobs.busy() or state.lock_owner():
                raise state.Busy("busy", "beat50 is already busy.")
            genres = body.get("genres")
            if genres is not None and not (isinstance(genres, list) and all(isinstance(g, str) for g in genres)):
                raise Beat50Error("bad_request", "\"genres\" must be a list of strings.")
            if "into" in body:  # add to one of the user's playlists instead of creating one
                if not _ids([body["into"]]):
                    raise Beat50Error("bad_request", "\"into\" must be a playlist id.")
                r = jobs.add_to_playlist(selection, body["into"], genres=genres or None)
                return self._json(200, {"ok": True, "message": _added_message(self._lang(), r)})
            if not isinstance(body.get("name"), str):
                raise Beat50Error("name_required", "The playlist needs a name.")
            r = jobs.create_playlist(selection, body["name"], genres=genres or None)
            return self._json(200, {"ok": True, "message": _playlist_message(self._lang(), r)})
        if path.startswith("/api/selection/") and path.endswith("/delete"):  # only local: no permission needed
            selection = path[len("/api/selection/"):-len("/delete")]
            if _crate(selection) is None:
                return self._fail(404, "not_found")
            if jobs.busy() or state.lock_owner():
                raise state.Busy("busy", "beat50 is already busy.")
            _delete(selection)
            return self._json(200, {"ok": True})  # the page knows where to go: home if it was showing it
        return self._fail(404, "not_found")

    def _draft_action(self, path, body):
        """Adding tracks to a draft (a new one, with a name), saving it as the page left it, uploading it to
        Beatport, opening it again from its Beatport playlist or deleting it. Only uploading and reopening read the
        session."""
        lang = self._lang()
        if path == "/api/drafts/add":
            selection, playlist_id, draft_id, name = (body.get(k) for k in ("selection", "playlist", "draft", "name"))
            source_ok = ((isinstance(selection, str) and _crate(selection) is not None and playlist_id is None)
                         or (selection is None and _ids([playlist_id])))
            target_ok = ((isinstance(draft_id, str) and name is None) or (draft_id is None and isinstance(name, str)))
            if not (source_ok and target_ok and _ids(body.get("track_ids"))):
                raise Beat50Error("bad_request", "Missing the tracks, where they come from or the draft.")
            r = jobs.add_to_draft(body["track_ids"], selection, playlist_id, draft_id, name)
            if not r["added"]:
                message = i18n.t(lang, "draft_all_already", name=r["draft"]["name"], n=r["already"])
            else:
                message = i18n.t(lang, "draft_added", name=r["draft"]["name"], n=r["added"])
                if r["already"]:
                    message += i18n.t(lang, "playlist_already", n=r["already"])
            return self._json(200, {"ok": True, "message": message, "created": r["created"], "draft": {
                "id": r["draft"]["id"], "name": r["draft"]["name"], "n": len(r["draft"]["tracks"])}})
        draft_id, _, action = path[len("/api/draft/"):].partition("/")
        draft = drafts.read(draft_id)
        if draft is None or action not in ("", "upload", "reopen", "delete"):
            return self._fail(404, "not_found")
        if action == "delete":  # the local record only: an uploaded draft's playlist stays on Beatport
            trash.move(config.DRAFTS_DIR / f"{draft_id}.json")
            return self._json(200, {"ok": True, "redirect": "/"})
        if action == "upload":
            consent.require()
            if jobs.busy() or state.lock_owner():
                raise state.Busy("busy", "beat50 is already busy.")
            r = jobs.upload_draft(draft_id)
            message = _updated_message(lang, r) if r["updated"] else _playlist_message(lang, r)
            return self._json(200, {"ok": True, "message": message})
        if action == "reopen":  # from Beatport as the playlist is now; a linked draft's changes are dropped
            playlist_id = (draft.get("linked") or draft.get("uploaded") or {}).get("playlist_id")
            if playlist_id is None:
                return self._fail(404, "not_found")
            consent.require()
            if jobs.busy() or state.lock_owner():
                raise state.Busy("busy", "beat50 is already busy.")
            reopened = jobs.edit_as_draft(playlist_id, reload=True)
            return self._json(200, {"ok": True, "redirect": f"/drafts/{reopened['id']}"})
        if not (isinstance(body.get("name"), str) and _ids(body.get("track_ids"))):
            raise Beat50Error("bad_request", "Missing the draft's name or its tracks.")
        saved = drafts.save(draft_id, body["name"], body["track_ids"])
        return self._json(200, {"ok": True, "name": saved["name"], "n": len(saved["tracks"]),
                                "detail": views.draft_detail(saved, lang)})

    def _my_action(self, rest, body):
        """Listing the user's playlists, reading one, saving its order or opening it as a draft; listing and reading
        answer with the HTML to show."""
        if jobs.busy() or state.lock_owner():
            raise state.Busy("busy", "beat50 is already busy.")
        if rest == "playlists":
            return self._json(200, {"html": views.my_list(jobs.list_playlists(), self._lang())})
        playlist_id, _, action = rest.removeprefix("playlist/").partition("/")
        if not rest.startswith("playlist/") or not _digits(playlist_id) or action not in ("", "order", "draft"):
            return self._fail(404, "not_found")
        if not action:
            return self._json(200, {"html": views.my_tracks(jobs.read_my_playlist(int(playlist_id)), self._lang())})
        if action == "draft":
            return self._json(200, {"ok": True, "redirect": f"/drafts/{jobs.edit_as_draft(int(playlist_id))['id']}"})
        if not (_ids(body.get("item_ids")) and body["item_ids"]):
            raise Beat50Error("bad_request", "\"item_ids\" must be the playlist's item ids.")
        r = jobs.reorder_my_playlist(int(playlist_id), body["item_ids"])
        message = i18n.t(self._lang(), "order_saved", name=r["name"] or "")
        for w in r["warnings"]:
            message += i18n.t(self._lang(), f"warn_{w['code']}", detail=w.get("detail", ""))
        return self._json(200, {"ok": True, "message": message})

    def _playlist_action(self, selection, playlist_id, action, body):
        """Saving (no action), refreshing from Beatport or forgetting one of beat50's playlists."""
        if marks.find_playlist(selection, playlist_id) is None or action not in ("", "refresh", "forget"):
            return self._fail(404, "not_found")
        if action == "forget":
            jobs.forget_playlist(selection, playlist_id)
            return self._json(200, {"ok": True, "redirect": f"/crate/{selection}"})
        if jobs.busy() or state.lock_owner():
            raise state.Busy("busy", "beat50 is already busy.")
        if action == "refresh":
            return self._json(200, jobs.refresh_playlist(selection, playlist_id))
        if not isinstance(body.get("name"), str):
            raise Beat50Error("name_required", "The playlist needs a name.")
        if not (_ids(body.get("remove", [])) and _ids(body.get("add", []))):
            raise Beat50Error("bad_request", "\"remove\" and \"add\" must be lists of track ids.")
        r = jobs.edit_playlist(selection, playlist_id, body["name"], remove=body.get("remove", []),
                               add=body.get("add", []))
        return self._json(200, {"ok": True, "message": _saved_message(self._lang(), r)})


def _digits(text):
    return text.isascii() and text.isdigit() and len(text) <= 18


def _ids(value):
    return isinstance(value, list) and all(isinstance(i, int) and not isinstance(i, bool) for i in value)


def _saved_message(lang, r):
    count = len(r["track_ids"]) if r["track_ids"] is not None else "?"
    message = i18n.t(lang, "playlist_saved", name=r["name"], n=count)
    for w in r.get("warnings", []):
        message += i18n.t(lang, f"warn_{w['code']}", detail=w.get("detail", ""))
    return message


def _playlist_message(lang, r):
    message = i18n.t(lang, "playlist_created", name=r["name"], n=len(r["track_ids"]))
    if len(r["track_ids"]) < r["requested"]:
        message += i18n.t(lang, "playlist_partial", n=len(r["track_ids"]), total=r["requested"])
    for w in r.get("warnings", []):
        message += i18n.t(lang, f"warn_{w['code']}", detail=w.get("detail", ""))
    return message


def _updated_message(lang, r):
    count = len(r["track_ids"]) if r["track_ids"] is not None else "?"
    message = i18n.t(lang, "playlist_updated", name=r["name"], n=count)
    if r["track_ids"] is not None and len(r["track_ids"]) < r["requested"]:
        message += i18n.t(lang, "playlist_partial", n=len(r["track_ids"]), total=r["requested"])
    for w in r["warnings"]:
        message += i18n.t(lang, f"warn_{w['code']}", detail=w.get("detail", ""))
    if r["still_linked"]:
        message += i18n.t(lang, "draft_still_linked")
    return message


def _added_message(lang, r):
    if not r["added"] and r["already"] and not r["warnings"]:
        return i18n.t(lang, "playlist_all_already", name=r["name"], n=r["already"])
    message = i18n.t(lang, "playlist_added", name=r["name"], n=len(r["added"]))
    if r["already"]:
        message += i18n.t(lang, "playlist_already", n=r["already"])
    for w in r.get("warnings", []):
        message += i18n.t(lang, f"warn_{w['code']}", detail=w.get("detail", ""))
    return message


def _quit_texts(lang):
    return {"message": i18n.t(lang, "quit_busy"), "quit": i18n.t(lang, "quit"), "cancel": i18n.t(lang, "consent_cancel")}


def _already_open(url):
    try:
        with urllib.request.urlopen(f"{url}/api/health", timeout=2) as r:
            return json.loads(r.read()).get("app") == "beat50"
    except (OSError, ValueError):
        return False


def run_app():
    """Serves the app on 127.0.0.1 and shows it in its own window; quits when the window closes."""
    url = f"http://{config.APP_HOST}:{config.APP_PORT}"
    if _already_open(url):  # e.g. `beat50 app` from the terminal while the app is open
        print("beat50 is already running.")
        return
    app = App(config.APP_PORT)
    threading.Thread(target=app.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True).start()
    try:
        webkit.show_app(f"http://{config.APP_HOST}:{app.server_address[1]}", busy=jobs.busy,
                        texts=lambda: _quit_texts(app.lang))
    finally:
        jobs.abort_login()
        app.shutdown()
        app.server_close()
