import io
import json
import urllib.error
from pathlib import Path

import pytest

from beat50 import playlists
from beat50.client import TokenExpired
from beat50.errors import Beat50Error


class FakeClient:
    def __init__(self, public=False, bulk_fails=False, inside=None, create_fails=None, reread_fails=False,
                 create_response="normal"):
        self.public, self.bulk_fails = public, bulk_fails
        self.create_fails, self.reread_fails, self.create_response = create_fails, reread_fails, create_response
        self.inside = inside
        self.calls = []

    def post(self, path, body):
        self.calls.append(("POST", path, body))
        if path == "/my/playlists/":
            if self.create_fails:
                raise self.create_fails
            if self.create_response is None:
                return None
            return {"id": 77, "name": body["name"], "is_public": self.public}
        if self.bulk_fails:
            raise RuntimeError("502 Bad Gateway")
        if self.inside is None:
            self.inside = list(body["track_ids"])
        return {"items": [], "playlist": {}}

    def paged(self, path, **kw):
        self.calls.append(("GET", path, None))
        if self.reread_fails:
            raise TimeoutError("timed out")
        return [{"track": {"id": i}} for i in (self.inside or [])] + [{"track": None}]


def test_creates_it_private_and_adds_in_order():
    c = FakeClient()
    r = playlists.create_playlist(c, "202609 Techno", [3, 1, 2])
    assert c.calls == [("POST", "/my/playlists/", {"name": "202609 Techno"}),
                       ("POST", "/my/playlists/77/tracks/bulk/", {"track_ids": [3, 1, 2]}),
                       ("GET", "/my/playlists/77/tracks/", None)]
    assert r == {"id": 77, "name": "202609 Techno", "track_ids": [3, 1, 2], "requested": 3, "warnings": []}


def test_the_name_is_cleaned_of_extra_spaces():
    c = FakeClient()
    assert playlists.create_playlist(c, "  202609   Techno ", [1])["name"] == "202609 Techno"


def test_valid_name_cleans_and_returns_the_name():
    assert playlists.valid_name("  a   b ") == "a b"
    assert playlists.valid_name("x" * playlists.MAX_NAME) == "x" * playlists.MAX_NAME


def test_if_it_comes_out_public_it_stops_without_adding_tracks():
    c = FakeClient(public=True)
    with pytest.raises(playlists.PlaylistPublic) as err:
        playlists.create_playlist(c, "x", [1, 2])
    assert err.value.code == "created_public"
    assert err.value.params == {"name": "x", "id": 77}
    assert isinstance(err.value, playlists.PlaylistError)
    assert [p for m, p, b in c.calls] == ["/my/playlists/"]


def test_counts_only_the_tracks_that_got_in():
    r = playlists.create_playlist(FakeClient(inside=[3, 2]), "x", [3, 1, 2])
    assert r["track_ids"] == [3, 2] and r["requested"] == 3
    assert r["warnings"] == []


def test_if_adding_fails_it_returns_the_playlist_with_a_warning():
    r = playlists.create_playlist(FakeClient(bulk_fails=True, inside=[]), "x", [1, 2])
    assert r["id"] == 77 and r["track_ids"] == []
    assert [w["code"] for w in r["warnings"]] == ["add_failed"]
    assert "502" in r["warnings"][0]["detail"]


@pytest.mark.parametrize("name, ids, code", [("", [1], "name_required"),
                                             ("   ", [1], "name_required"),
                                             ("x" * 101, [1], "name_too_long"),
                                             ("ok", [], "no_starred")])
def test_invalid_data_does_not_call_beatport(name, ids, code):
    c = FakeClient()
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.create_playlist(c, name, ids)
    assert err.value.code == code
    assert c.calls == []


def test_a_too_long_name_reports_the_maximum():
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.valid_name("x" * (playlists.MAX_NAME + 1))
    assert err.value.params == {"max": playlists.MAX_NAME}


def _http(code):
    return urllib.error.HTTPError("https://api", code, "x", {}, io.BytesIO(b""))


def test_if_the_reread_fails_the_playlist_is_still_returned():
    r = playlists.create_playlist(FakeClient(reread_fails=True), "x", [1, 2])
    assert r["id"] == 77 and r["track_ids"] == []
    assert [w["code"] for w in r["warnings"]] == ["count_unknown"]


@pytest.mark.parametrize("failure", [_http(502), urllib.error.URLError("no network"), TimeoutError("timed out")])
def test_an_ambiguous_failure_while_creating_says_to_check_before_retrying(failure):
    c = FakeClient(create_fails=failure)
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.create_playlist(c, "x", [1])
    assert err.value.code == "create_unsure"
    assert err.value.params["name"] == "x"
    assert "Check beatport.com" in str(err.value)
    assert len(c.calls) == 1


def test_a_4xx_rejection_while_creating_just_says_so():
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.create_playlist(FakeClient(create_fails=_http(400)), "x", [1])
    assert err.value.code == "create_rejected"
    assert err.value.params["name"] == "x"


def test_creating_without_a_response_says_to_check():
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.create_playlist(FakeClient(create_response=None), "x", [1])
    assert err.value.code == "create_unsure"
    assert "Check beatport.com" in str(err.value)


def test_playlist_errors_are_beat50_errors():
    assert issubclass(playlists.PlaylistError, Beat50Error)


def _http(code):
    return urllib.error.HTTPError("https://api", code, "x", {}, io.BytesIO(b""))


def _track(t):
    return {"id": t, "name": f"Song {t}", "mix_name": "Original Mix", "artists": [{"id": 1, "name": "Artist"}]}


class FakePlaylist:
    """A Beatport playlist that can be renamed and edited. Items have their own ids, apart from track ids."""

    def __init__(self, tracks, gone=False, fail=()):
        self.items = [{"id": 500 + t, "position": n, "track": _track(t)} for n, t in enumerate(tracks, 1)]
        self.name = "old"
        self.gone, self.fail = gone, set(fail)
        self.calls = []

    def get(self, path, **kw):
        self.calls.append(("GET", path, None))
        if self.gone:
            raise _http(404)
        return {"id": 7, "name": self.name, "is_public": False}

    def paged(self, path, **kw):
        self.calls.append(("GET", path, None))
        if self.gone:
            raise _http(404)
        if "reread" in self.fail and any(c[0] != "GET" for c in self.calls):
            raise TimeoutError("timed out")
        return sorted(self.items, key=lambda x: x["position"])

    def patch(self, path, body):
        self.calls.append(("PATCH", path, body))
        if "rename" in self.fail:
            raise _http(502)
        self.name = body["name"]
        return {"id": 7, "name": self.name, "is_public": False}

    def delete(self, path, body):
        self.calls.append(("DELETE", path, body))
        if "remove" in self.fail:
            raise _http(502)
        self.items = [x for x in self.items if x["id"] not in body["item_ids"]]

    def post(self, path, body):
        self.calls.append(("POST", path, body))
        if "add" in self.fail:
            raise _http(502)
        last = max((x["position"] for x in self.items), default=0)
        self.items += [{"id": 900 + t, "position": last + n, "track": _track(t)}
                       for n, t in enumerate(body["track_ids"], 1)]


def test_edit_renames_removes_and_adds_in_one_go():
    pl = FakePlaylist([1, 2, 3])
    r = playlists.edit_playlist(pl, 7, name="  New   name ", remove=[2], add=[4, 5])
    assert ("PATCH", "/my/playlists/7/", {"name": "New name"}) in pl.calls
    assert ("DELETE", "/my/playlists/7/tracks/bulk/", {"item_ids": [502]}) in pl.calls  # item ids, not track ids
    assert ("POST", "/my/playlists/7/tracks/bulk/", {"track_ids": [4, 5]}) in pl.calls
    assert r == {"id": 7, "name": "New name", "track_ids": [1, 3, 4, 5], "warnings": []}
    assert pl.name == "New name"


def test_edit_without_a_new_name_does_not_rename():
    pl = FakePlaylist([1, 2])
    r = playlists.edit_playlist(pl, 7, name=None, remove=[1])
    assert not any(c[0] == "PATCH" for c in pl.calls)
    assert r["name"] == "old" and r["track_ids"] == [2]  # the name it has on Beatport


def test_edit_reads_the_real_playlist_first():
    # The track was already removed on beatport.com: nothing to delete. The one to add is already there.
    pl = FakePlaylist([1, 4])
    r = playlists.edit_playlist(pl, 7, remove=[2], add=[4])
    assert [c[0] for c in pl.calls] == ["GET", "GET"]  # nothing to change on Beatport: no writes, no re-read
    assert r["track_ids"] == [1, 4]


def test_edit_of_a_playlist_gone_from_beatport():
    with pytest.raises(Beat50Error) as e:
        playlists.edit_playlist(FakePlaylist([1], gone=True), 7, remove=[1])
    assert e.value.code == "playlist_gone"


def test_edit_checks_the_name_before_touching_beatport():
    pl = FakePlaylist([1])
    with pytest.raises(Beat50Error) as e:
        playlists.edit_playlist(pl, 7, name="   ")
    assert e.value.code == "name_required" and pl.calls == []


@pytest.mark.parametrize("fails, code, kept", [("rename", "rename_failed", [1, 3, 4]),
                                               ("remove", "remove_failed", [1, 2, 3, 4]),
                                               ("add", "add_failed", [1, 3])])
def test_edit_reports_what_failed_and_keeps_the_rest(fails, code, kept):
    pl = FakePlaylist([1, 2, 3], fail=[fails])
    r = playlists.edit_playlist(pl, 7, name="New", remove=[2], add=[4])
    assert [w["code"] for w in r["warnings"]] == [code]
    assert r["track_ids"] == kept
    assert r["name"] == ("old" if fails == "rename" else "New")


def test_edit_that_cannot_reread_says_so():
    pl = FakePlaylist([1, 2], fail=["reread"])
    r = playlists.edit_playlist(pl, 7, remove=[2])
    assert [w["code"] for w in r["warnings"]] == ["count_unknown"]
    assert r["track_ids"] is None


def test_edit_that_cannot_read_the_playlist_says_so_in_the_users_terms():
    class Down(FakePlaylist):
        def paged(self, path, **kw):
            raise _http(502)
    with pytest.raises(Beat50Error) as e:
        playlists.edit_playlist(Down([1]), 7, remove=[1])
    assert e.value.code == "edit_failed"


def test_an_expired_session_while_editing_is_not_hidden_as_a_warning():
    from beat50.client import TokenExpired

    class Expired(FakePlaylist):
        def patch(self, path, body):
            raise TokenExpired("session_expired", "Beatport answered 401: sign in again.")
    with pytest.raises(TokenExpired):
        playlists.edit_playlist(Expired([1, 2]), 7, name="New", remove=[2])


def test_read_playlist_gives_its_name_tracks_and_their_titles():
    pl = FakePlaylist([2, 1])
    pl.name = "Renamed on beatport.com"
    r = playlists.read_playlist(pl, 7)
    assert r["name"] == "Renamed on beatport.com" and r["track_ids"] == [2, 1]
    assert r["tracks"][2] == {"name": "Song 2", "mix_name": "Original Mix", "artists": ["Artist"]}


def test_read_playlist_of_one_deleted_on_beatport():
    with pytest.raises(Beat50Error) as e:
        playlists.read_playlist(FakePlaylist([1], gone=True), 7)
    assert e.value.code == "playlist_gone"


def test_edit_compares_the_name_with_the_one_on_beatport():
    # Renamed on beatport.com to "Peak"; renaming it back to "old" must reach Beatport, "Peak" must not.
    pl = FakePlaylist([1])
    pl.name = "Peak"
    assert playlists.edit_playlist(pl, 7, name="old")["name"] == "old"
    assert ("PATCH", "/my/playlists/7/", {"name": "old"}) in pl.calls
    pl2 = FakePlaylist([1])
    pl2.name = "Peak"
    playlists.edit_playlist(pl2, 7, name="Peak", remove=[1])
    assert not any(c[0] == "PATCH" for c in pl2.calls)


class FakeMine(FakePlaylist):
    """One of the user's own playlists: public or not, and maybe not theirs at all. With owner None its record
    does not say, and `listed` is what the list of the user's playlists answers."""

    def __init__(self, tracks, public=False, owner=True, listed=(), **kw):
        super().__init__(tracks, **kw)
        self.public, self.owner, self.listed = public, owner, list(listed)

    def get(self, path, **kw):
        record = dict(super().get(path), is_public=self.public)
        return record if self.owner is None else dict(record, is_owner=self.owner)

    def paged(self, path, **kw):
        if path == "/my/playlists/":
            self.calls.append(("GET", path, None))
            return self.listed
        return super().paged(path, **kw)


def _writes(c):
    return [(m, p, b) for m, p, b in c.calls if m != "GET"]


def test_add_to_playlist_leaves_out_what_is_already_in_it():
    c = FakeMine([1, 2])
    r = playlists.add_to_playlist(c, 7, [3, 2, 4, 3])
    assert _writes(c) == [("POST", "/my/playlists/7/tracks/bulk/", {"track_ids": [3, 4]})]
    assert r == {"id": 7, "name": "old", "track_ids": [1, 2, 3, 4], "added": [3, 4], "already": 1, "warnings": []}


def test_add_to_playlist_with_everything_already_in_it_writes_nothing():
    c = FakeMine([1, 2])
    r = playlists.add_to_playlist(c, 7, [2, 1])
    assert _writes(c) == []
    assert r["added"] == [] and r["already"] == 2 and r["track_ids"] == [1, 2]


@pytest.mark.parametrize("public, owner, code", [(True, True, "playlist_public"), (None, True, "playlist_public"),
                                                 (False, False, "not_owner"), (False, "yes", "not_owner"),
                                                 (False, None, "not_owner")])
def test_add_to_playlist_only_writes_to_the_users_private_playlists(public, owner, code):
    c = FakeMine([1], public=public, owner=owner)
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.add_to_playlist(c, 7, [2])
    assert err.value.code == code and err.value.params == {"name": "old"}
    assert _writes(c) == []


def test_add_to_playlist_of_one_gone_from_beatport():
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.add_to_playlist(FakeMine([1], gone=True), 7, [2])
    assert err.value.code == "playlist_gone"


def test_add_to_playlist_without_tracks_does_not_call_beatport():
    c = FakeMine([1])
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.add_to_playlist(c, 7, [])
    assert err.value.code == "no_starred" and c.calls == []


def test_add_to_playlist_reports_a_failed_add_and_a_failed_reread():
    r = playlists.add_to_playlist(FakeMine([1], fail={"add"}), 7, [2])
    assert [w["code"] for w in r["warnings"]] == ["add_failed"] and r["added"] == [] and r["track_ids"] == [1]
    r = playlists.add_to_playlist(FakeMine([1], fail={"reread"}), 7, [2])
    assert [w["code"] for w in r["warnings"]] == ["count_unknown"] and r["track_ids"] is None and r["added"] == []


def test_an_expired_session_while_adding_is_not_hidden_as_a_warning():
    c = FakeMine([1])

    def expired(path, body):
        raise TokenExpired("session_expired", "Beatport answered 401: sign in again.")
    c.post = expired
    with pytest.raises(TokenExpired):
        playlists.add_to_playlist(c, 7, [2])


class FakeList:
    def __init__(self, items=None, fails=None):
        self.items, self.fails = items, fails

    def paged(self, path, **kw):
        assert path == "/my/playlists/"
        if self.fails:
            raise self.fails
        return self.items


def test_list_playlists_gives_only_the_users_own_newest_first():
    fixture = json.loads((Path(__file__).parent / "fixtures" / "my_playlists.json").read_text())["results"]
    items = fixture + [
        dict(fixture[0], id=3, name="Followed", is_owner=False, updated_date="2030-01-01T00:00:00"),
        dict(fixture[0], id=4, name="Live", is_public=True, updated_date="2029-01-01T00:00:00")]
    r = playlists.list_playlists(FakeList(items))
    assert [p["name"] for p in r][0] == "Live" and "Followed" not in [p["name"] for p in r]
    assert r[0] == {"id": 4, "name": "Live", "track_count": fixture[0]["track_count"], "is_public": True,
                    "length_ms": fixture[0]["length_ms"], "bpm_range": fixture[0]["bpm_range"],
                    "genres": fixture[0]["genres"], "image": fixture[0]["release_images"][0]}
    assert all(p["is_public"] is False for p in r[1:]) and len(r) == len(fixture) + 1


def test_list_playlists_that_beatport_cannot_answer_says_so():
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.list_playlists(FakeList(fails=_http(502)))
    assert err.value.code == "list_failed"
    with pytest.raises(TokenExpired):
        playlists.list_playlists(FakeList(fails=TokenExpired("session_expired", "Beatport answered 401: sign in again.")))


def test_add_to_playlist_whose_record_does_not_say_whose_it_is_asks_the_list():
    c = FakeMine([1], owner=None, listed=[{"id": 7, "is_owner": True}, {"id": 8, "is_owner": False}])
    r = playlists.add_to_playlist(c, 7, [2])
    assert ("GET", "/my/playlists/", None) in c.calls and r["added"] == [2]
    c = FakeMine([1], owner=None, listed=[{"id": 7, "is_owner": False}])
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.add_to_playlist(c, 7, [2])
    assert err.value.code == "not_owner" and _writes(c) == []


class FakeOrder:
    """One of the user's playlists for the manager: items (item id, track id or None for a withdrawn track) that a
    PATCH puts in the order it is sent, unless it fails or Beatport keeps another order."""

    def __init__(self, items, public=False, owner=True, listed=(), patch_fails=None, keeps=False):
        self.items, self.public, self.owner, self.listed = list(items), public, owner, list(listed)
        self.patch_fails, self.keeps = patch_fails, keeps
        self.calls = []

    def get(self, path, **kw):
        self.calls.append(("GET", path, None))
        record = {"id": 7, "name": "Warm-up", "is_public": self.public}
        return record if self.owner is None else dict(record, is_owner=self.owner)

    def paged(self, path, **kw):
        self.calls.append(("GET", path, None))
        if path == "/my/playlists/":
            return self.listed
        fixture = json.loads((Path(__file__).parent / "fixtures" / "my_playlist_tracks.json").read_text())["results"]
        rows = [{"id": i, "position": n, "tombstoned": t is None, "track": dict(fixture[0]["track"], id=t) if t else None}
                for n, (i, t) in enumerate(self.items, 1)]
        return rows[::-1]  # the order that counts is the position, not the order of the answer

    def patch(self, path, body):
        self.calls.append(("PATCH", path, body))
        if self.patch_fails:
            raise self.patch_fails
        if not self.keeps:
            by_id = dict(self.items)
            self.items = [(x["item_id"], by_id[x["item_id"]]) for x in sorted(body["items"], key=lambda x: x["position"])]
        return {"id": 7}


def test_read_items_gives_every_item_in_order_with_what_the_manager_shows():
    r = playlists.read_items(FakeOrder([(11, 101), (12, None), (13, 103)]), 7)
    assert r["id"] == 7 and r["name"] == "Warm-up" and r["owner"] is True and r["private"] is True
    assert [x["item_id"] for x in r["items"]] == [11, 12, 13] and r["items"][1]["track"] is None
    t = r["items"][0]["track"]
    assert t["id"] == 101 and t["key"] == "8A" and t["bpm"] == 104 and t["length"] == "3:04"
    assert t["sample_url"].endswith(".mp3") and t["image"].endswith(".jpg") and "120x120" in t["image"]
    assert t["artists"] == ["Son Of Sam", "I Just Will"]


def test_reorder_sends_every_item_with_its_new_position_and_checks_it():
    c = FakeOrder([(11, 101), (12, None), (13, 103)])
    r = playlists.reorder_playlist(c, 7, [13, 11, 12])
    assert _writes(c) == [("PATCH", "/my/playlists/7/tracks/bulk/", {"items": [
        {"position": 1, "item_id": 13}, {"position": 2, "item_id": 11}, {"position": 3, "item_id": 12}]})]
    assert r == {"id": 7, "name": "Warm-up", "warnings": []}
    assert [i for i, _ in c.items] == [13, 11, 12]


def test_reorder_in_the_same_order_writes_nothing():
    c = FakeOrder([(11, 101), (12, 102)])
    assert playlists.reorder_playlist(c, 7, [11, 12])["warnings"] == [] and _writes(c) == []


@pytest.mark.parametrize("public, owner, listed, code", [
    (True, True, (), "public_order"), (None, True, (), "public_order"), (False, False, (), "not_owner_order"),
    (False, None, [{"id": 7, "is_owner": False}], "not_owner_order")])
def test_reorder_only_writes_in_the_users_private_playlists(public, owner, listed, code):
    c = FakeOrder([(11, 101), (12, 102)], public=public, owner=owner, listed=listed)
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.reorder_playlist(c, 7, [12, 11])
    assert err.value.code == code and err.value.params == {"name": "Warm-up"} and _writes(c) == []


def test_reorder_asks_the_list_when_the_record_does_not_say_whose_it_is():
    c = FakeOrder([(11, 101), (12, 102)], owner=None, listed=[{"id": 7, "is_owner": True}])
    playlists.reorder_playlist(c, 7, [12, 11])
    assert [i for i, _ in c.items] == [12, 11]


@pytest.mark.parametrize("sent", [[12], [12, 11, 13], [12, 99], [11, 11]])
def test_reorder_refuses_a_playlist_that_changed_since_it_was_read(sent):
    c = FakeOrder([(11, 101), (12, 102)])
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.reorder_playlist(c, 7, sent)
    assert err.value.code == "playlist_changed" and _writes(c) == []


def test_reorder_that_beatport_rejects_says_so_and_a_lost_session_is_not_hidden():
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.reorder_playlist(FakeOrder([(11, 101), (12, 102)], patch_fails=_http(502)), 7, [12, 11])
    assert err.value.code == "order_failed" and err.value.params["name"] == "Warm-up"
    with pytest.raises(TokenExpired):
        playlists.reorder_playlist(FakeOrder([(11, 101), (12, 102)], patch_fails=TokenExpired("session_expired", "x")),
                                   7, [12, 11])


def test_reorder_that_does_not_read_back_as_asked_warns():
    r = playlists.reorder_playlist(FakeOrder([(11, 101), (12, 102)], keeps=True), 7, [12, 11])
    assert r["warnings"] == [{"code": "order_unknown", "detail": ""}]


class FakeSync:
    """One of the user's playlists that a draft updates: items (item id, track id or None for a withdrawn track)
    renamed, removed, added at the end and put in order like Beatport does; `fail` makes one of those writes fail."""

    def __init__(self, items, public=False, owner=True, fail=()):
        self.items, self.public, self.owner, self.fail = list(items), public, owner, set(fail)
        self.name = "Warm-up"
        self.next_id = 900
        self.calls = []

    def _write(self, kind):
        if kind in self.fail:
            raise _http(502)

    def get(self, path, **kw):
        self.calls.append(("GET", path, None))
        return {"id": 7, "name": self.name, "is_public": self.public, "is_owner": self.owner}

    def paged(self, path, **kw):
        self.calls.append(("GET", path, None))
        if "reread" in self.fail and any(c[0] != "GET" for c in self.calls):
            raise TimeoutError("timed out")
        rows = [{"id": i, "position": n, "track": _track(t) if t else None} for n, (i, t) in enumerate(self.items, 1)]
        return rows[::-1]  # the order that counts is the position

    def patch(self, path, body):
        self.calls.append(("PATCH", path, body))
        if path.endswith("/tracks/bulk/"):
            self._write("order")
            by_id = dict(self.items)
            self.items = [(x["item_id"], by_id[x["item_id"]]) for x in sorted(body["items"], key=lambda x: x["position"])]
        else:
            self._write("rename")
            self.name = body["name"]

    def delete(self, path, body):
        self.calls.append(("DELETE", path, body))
        self._write("remove")
        self.items = [x for x in self.items if x[0] not in body["item_ids"]]

    def post(self, path, body):
        self.calls.append(("POST", path, body))
        self._write("add")
        for t in body["track_ids"]:
            self.next_id += 1
            self.items.append((self.next_id, t))


def test_sync_renames_removes_adds_and_orders_the_same_playlist():
    c = FakeSync([(11, 1), (12, 2), (13, 3)])
    r = playlists.sync_playlist(c, 7, " Peak   time ", [3, 4, 1], [11, 12, 13])
    assert ("PATCH", "/my/playlists/7/", {"name": "Peak time"}) in c.calls
    assert ("DELETE", "/my/playlists/7/tracks/bulk/", {"item_ids": [12]}) in c.calls
    assert ("POST", "/my/playlists/7/tracks/bulk/", {"track_ids": [4]}) in c.calls
    assert c.items == [(13, 3), (901, 4), (11, 1)]
    assert r == {"id": 7, "name": "Peak time", "track_ids": [3, 4, 1], "item_ids": [13, 901, 11], "requested": 3,
                 "warnings": []}


def test_sync_with_nothing_to_change_writes_nothing():
    c = FakeSync([(11, 1), (12, 2)])
    r = playlists.sync_playlist(c, 7, "Warm-up", [1, 2], [11, 12])
    assert _writes(c) == [] and r["warnings"] == [] and r["track_ids"] == [1, 2]


def test_sync_keeps_withdrawn_tracks_at_the_end_and_a_repeated_track_once():
    c = FakeSync([(11, None), (12, 1), (13, 2), (14, 1)])
    r = playlists.sync_playlist(c, 7, "Warm-up", [2, 1], [11, 12, 13, 14])
    assert ("DELETE", "/my/playlists/7/tracks/bulk/", {"item_ids": [14]}) in c.calls
    assert c.items == [(13, 2), (12, 1), (11, None)]
    assert r["track_ids"] == [2, 1] and r["item_ids"] == [13, 12, 11]


@pytest.mark.parametrize("public, owner, code", [(True, True, "public_edit"), (False, False, "not_owner_edit")])
def test_sync_only_writes_in_the_users_private_playlists(public, owner, code):
    c = FakeSync([(11, 1)], public=public, owner=owner)
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.sync_playlist(c, 7, "x", [1, 2], [11])
    assert err.value.code == code and _writes(c) == []


def test_sync_refuses_a_playlist_that_changed_on_beatport_since_it_was_opened():
    c = FakeSync([(11, 1), (15, 5)])  # 15 was added on beatport.com
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.sync_playlist(c, 7, "x", [1, 2], [11])
    assert err.value.code == "draft_changed" and err.value.params == {"name": "Warm-up"} and _writes(c) == []


def test_sync_ignores_an_order_changed_on_beatport_since_it_was_opened():
    c = FakeSync([(12, 2), (11, 1)])
    playlists.sync_playlist(c, 7, "Warm-up", [1, 2], [11, 12])
    assert c.items == [(11, 1), (12, 2)]


@pytest.mark.parametrize("fails, code", [("rename", "rename_failed"), ("remove", "remove_failed"),
                                         ("add", "add_failed"), ("order", "order_failed")])
def test_sync_reports_a_failed_write_and_still_runs_the_others(fails, code):
    c = FakeSync([(11, 1), (12, 2)], fail=[fails])
    r = playlists.sync_playlist(c, 7, "New", [3, 1], [11, 12])
    assert [w["code"] for w in r["warnings"]] == [code]
    assert r["item_ids"] == [x[0] for x in c.items]  # what the draft is linked to next is what Beatport has
    if fails == "remove":  # the track it could not remove stays, after the ones the draft wants
        assert [t for _, t in c.items] == [3, 1, 2]


def test_sync_that_cannot_read_the_playlist_again_says_so():
    c = FakeSync([(11, 1)], fail=["reread"])
    r = playlists.sync_playlist(c, 7, "Warm-up", [1, 2], [11])
    assert r["track_ids"] is None and r["item_ids"] is None
    assert [w["code"] for w in r["warnings"]] == ["count_unknown"]


def test_an_expired_session_while_syncing_is_not_hidden_as_a_warning():
    c = FakeSync([(11, 1)])

    def expired(*a):
        raise TokenExpired("session_expired", "Beatport answered 401: sign in again.")

    c.post = expired
    with pytest.raises(TokenExpired):
        playlists.sync_playlist(c, 7, "Warm-up", [1, 2], [11])


def test_sync_checks_the_name_before_touching_beatport():
    c = FakeSync([(11, 1)])
    with pytest.raises(playlists.PlaylistError) as err:
        playlists.sync_playlist(c, 7, "  ", [1], [11])
    assert err.value.code == "name_required" and c.calls == []
