"""The user's permission for the app to read their Beatport session in a window of its own.

Asked once in the page and kept in consent.json until the user withdraws it. The command line does not
ask: running `beat50 login` or `generate` is already a deliberate choice.
"""
import json
import os
import tempfile

from .. import config
from ..errors import Beat50Error
from . import state

# Raised whenever the notice says something new, so a consent given to older wording is asked again.
# 2: beat50 also edits the playlists it created. 3: it also adds tracks to the user's own private playlists.
# 4: it also puts the tracks of the user's own private playlists in another order. 5: it also renames and removes
# tracks from any of the user's own private playlists (a draft opened from one).
VERSION = 5


def granted():
    try:
        data = json.loads(config.CONSENT_FILE.read_text())
        return data.get("session") is True and data.get("version") == VERSION
    except (OSError, ValueError, AttributeError):
        return False


def grant():
    config.DATA.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=config.DATA, suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        json.dump({"session": True, "version": VERSION, "granted_at": state.now()}, f)
    os.replace(tmp, config.CONSENT_FILE)


def revoke():
    config.CONSENT_FILE.unlink(missing_ok=True)


def require():
    if not granted():
        raise Beat50Error("consent_required", "beat50 needs your permission to read your Beatport session.")
