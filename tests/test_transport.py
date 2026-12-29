import asyncio
import json
import sys
from types import SimpleNamespace

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from taskbridge import google
from taskbridge.engine import Stop, Tasks
from taskbridge.server import approve, server


def test_stdio_demo():
    async def run():
        cmd = StdioServerParameters(command=sys.executable, args=["-m", "taskbridge", "demo"])
        async with stdio_client(cmd) as streams, ClientSession(*streams) as session:
            await session.initialize()
            names = {t.name for t in (await session.list_tools()).tools}
            assert names == google.READS
            result = await session.call_tool("list_tasks", {"view": "overdue"})
            assert result.structuredContent["untrusted_data"]["tasks"][0]["id"] == "demo"
            assert (await session.call_tool("delete_task", {})).isError

    asyncio.run(run())


def test_writer_schema():
    async def run():
        app = server(
            Tasks(
                lambda *a: (
                    {"taskLists": [{"id": "test", "title": "Inbox"}]}
                    if a[0] == "list_task_lists"
                    else {}
                ),
                lambda _: False,
            )
        )
        assert {t.name for t in await app.list_tools()} == google.READS | {"change_task"}
        reply = await app.call_tool(
            "change_task", {"request": {"action": "create", "fields": {"title": "Example"}}}
        )
        assert reply[1] == {"blocked": True, "reason": "Cancelled."}

    asyncio.run(run())


def response(data, status=200):
    return SimpleNamespace(status_code=status, json=lambda: data, headers={})


@pytest.mark.parametrize("mode", ["structured", "text", "sse"])
def test_result(mode):
    item = {"id": "example"}
    result = (
        {"structuredContent": item}
        if mode != "text"
        else {"content": [{"type": "text", "text": json.dumps(item)}]}
    )
    data = {"result": result, "id": "r"}
    r = response(data)
    if mode == "sse":
        r.headers = {"Content-Type": "text/event-stream"}
        r.text = ": hello\n\ndata: " + json.dumps(data) + "\n\n"
    assert google.parse(r, "r") == item


@pytest.mark.parametrize(
    "msg", [{"id": "r", "result": {"isError": True}}, {"id": "r", "error": {}}, {"id": "s"}]
)
def test_reject(msg):
    with pytest.raises(Stop):
        google.parse(response(msg), "r")


def test_no_write_retry(monkeypatch):
    calls = []

    def post(*a, **kw):
        calls.append(kw["json"]["params"]["name"])
        return response({}, 503)

    monkeypatch.setattr(google.http, "post", post)
    g = google.Google(SimpleNamespace(write=True, token=lambda: "fake"))
    for name in ["create_task", "delete_task", "update_task_list", "undelete_task"]:
        with pytest.raises(Stop):
            g(name, {})
    assert calls == ["create_task"]


def test_refresh(monkeypatch):
    session = google.Session(False)
    store = SimpleNamespace(
        get_password=lambda *args: json.dumps(
            dict(
                email="user@example.invalid",
                sub="x",
                client_id="fixture",
                client_secret="fixture",
                refresh_token="fixture",
            )
        )
    )
    monkeypatch.setattr(google, "keychain", lambda: store)
    seen = []

    def post(url, **kw):
        seen.append(url)
        if url == google.TOKEN:
            return response(
                {
                    "access_token": "fixture",
                    "scope": " ".join(google.scopes(False)),
                    "expires_in": 3600,
                }
            )
        if len(seen) == 2:
            return response({}, 401)
        return response({"id": kw["json"]["id"], "result": {"structuredContent": {"tasks": []}}})

    monkeypatch.setattr(google.http, "post", post)
    monkeypatch.setattr(
        google.http,
        "get",
        lambda *a, **k: response(dict(email_verified=True, email="user@example.invalid", sub="x")),
    )
    assert google.Google(session)("list_tasks", {}) == {"tasks": []}
    assert seen == [google.TOKEN, google.BASE] * 2
    with pytest.raises(Stop):
        google.Google(session)("update_task", {})


def test_identity_and_scope(monkeypatch):
    monkeypatch.setattr(
        google.http,
        "get",
        lambda *a, **k: response(dict(email_verified=True, email="user@example.invalid", sub="x")),
    )
    with pytest.raises(Stop):
        google.identity("fixture", "wrong@example.invalid")
    with pytest.raises(Stop):
        google.identity("fixture", "user@example.invalid", "y")
    with pytest.raises(Stop):
        google.validate_scope(google.scopes(True), False)
    with pytest.raises(Stop):
        google.validate_scope(google.scopes(False) | {"extra"}, False)


def test_preview(monkeypatch):
    def cancel(cmd, **options):
        assert "sample" not in str(cmd)
        assert options["input"] == "sample"
        return SimpleNamespace(returncode=1, stdout="Apply once")

    monkeypatch.setattr("subprocess.run", cancel)
    assert not approve("sample")
    with pytest.raises(Stop):
        approve("x" * 1601)


def test_bad_page(monkeypatch):
    def post(*args, **kw):
        return response({"id": kw["json"]["id"], "result": {"structuredContent": {"items": []}}})

    monkeypatch.setattr(google.http, "post", post)
    with pytest.raises(Stop, match="page format"):
        google.Google(SimpleNamespace(write=False, token=lambda: "fixture"))("list_tasks", {})


def test_profile_mismatch(monkeypatch, tmp_path):
    f = tmp_path / "sample"
    f.write_text(
        json.dumps(
            {
                "installed": {
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": google.TOKEN,
                    "project_id": "other",
                }
            }
        )
    )
    store = SimpleNamespace(
        get_password=lambda name, _: (
            None
            if name.endswith("writer")
            else json.dumps(dict(project="a", email="a@example.invalid"))
        )
    )
    monkeypatch.setattr(google, "keychain", lambda: store)
    with pytest.raises(Stop, match="same owner"):
        google.enroll(f, "b@example.invalid", True)


def test_bound_cursor():
    from taskbridge.server import paginate

    rows = [{"id": str(i)} for i in range(111)]
    first = paginate(rows, ["open"], None)
    cursor = first["next_cursor"]
    last = paginate(rows[::-1], ["open"], cursor)
    assert last["next_cursor"] is None
    assert len({t["id"] for t in first["tasks"] + last["tasks"]}) == 111
    with pytest.raises(Stop):
        paginate(rows, ["all"], cursor)
    with pytest.raises(Stop):
        paginate(rows[:-1], ["open"], cursor)
