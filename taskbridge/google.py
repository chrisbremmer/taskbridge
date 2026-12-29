"""Google desktop enrollment and the documented stateless Tasks tools/call transport."""

import json
import time
import uuid
from pathlib import Path

import requests
from google_auth_oauthlib.flow import InstalledAppFlow

from .engine import Stop

# Ignore ambient .netrc credentials, proxies and environment CA overrides.
http = requests.Session()
http.trust_env = False

BASE = "https://tasksmcp.googleapis.com/mcp/v1self"
TOKEN = "https://oauth2.googleapis.com/token"
EMAIL = "https://www.googleapis.com/auth/userinfo.email"
TASKS = "https://www.googleapis.com/auth/tasks"
READS = {"list_task_lists", "list_tasks", "get_task"}
WRITES = {"create_task", "update_task", "move_task", "complete_task", "uncomplete_task"}


def scopes(write):
    return {"openid", EMAIL, TASKS if write else TASKS + ".readonly"}


def validate_scope(grant, write):
    actual = {EMAIL if s == "email" else s for s in grant}
    if actual != scopes(write):
        raise Stop("Unexpected OAuth scopes. Review the dedicated grant.")


def identity(token, expected, subject=None):
    response = http.get(
        "https://openidconnect.googleapis.com/v1/userinfo",
        headers={"Authorization": "Bearer " + token},
        timeout=12,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise Stop("Identity unavailable.")
    user = response.json()
    if (
        not expected
        or user.get("email_verified") is not True
        or user.get("email", "").casefold() != expected.casefold()
        or not user.get("sub")
        or (subject and user["sub"] != subject)
    ):
        raise Stop("Account mismatch. Access blocked.")
    return user["sub"]


def keychain():
    # Never fall back to a plaintext backend.
    from keyring.backends.macOS import Keyring

    return Keyring()


def service(write):
    return "taskbridge.local." + ("writer" if write else "reader")


def enroll(path, email, write):
    store = keychain()
    if store.get_password(service(write), "grant"):
        raise Stop("Profile exists. Disconnect before replacing it.")
    client = json.loads(Path(path).read_text())["installed"]
    if (
        client["auth_uri"] != "https://accounts.google.com/o/oauth2/auth"
        or client["token_uri"] != TOKEN
    ):
        raise Stop("Unexpected OAuth endpoints.")
    other = store.get_password(service(not write), "grant")
    if other and json.loads(other)["project"] == client["project_id"]:
        raise Stop("Use separate projects for reader and writer.")
    if other and json.loads(other)["email"].casefold() != email.casefold():
        raise Stop("Reader and writer must have the same owner.")
    flow = InstalledAppFlow.from_client_config(
        {"installed": client}, scopes=sorted(scopes(write)), autogenerate_code_verifier=True
    )
    flow.oauth2session.trust_env = False
    cred = flow.run_local_server(
        host="127.0.0.1",
        port=0,
        timeout_seconds=180,
        authorization_prompt_message=None,
        prompt="select_account consent",
        access_type="offline",
        include_granted_scopes="false",
    )
    validate_scope(
        flow.oauth2session.token["scope"].split()
        if isinstance(flow.oauth2session.token["scope"], str)
        else flow.oauth2session.token["scope"],
        write,
    )
    sub = identity(cred.token, email)
    if other and json.loads(other)["sub"] != sub:
        raise Stop("Google subject mismatch.")
    if not cred.refresh_token:
        raise Stop("Offline consent missing.")
    store.set_password(
        service(write),
        "grant",
        json.dumps(
            dict(
                email=email,
                sub=sub,
                project=client["project_id"],
                client_id=client["client_id"],
                client_secret=client["client_secret"],
                refresh_token=cred.refresh_token,
            )
        ),
    )


def forget(write):
    keychain().delete_password(service(write), "grant")


class Session:
    def __init__(self, write):
        self.write = write
        self.until = 0
        self.subject = None

    def token(self):
        if time.monotonic() < self.until:
            return self.access
        record = keychain().get_password(service(self.write), "grant")
        if not record:
            raise Stop("No matching Keychain grant.")
        saved = json.loads(record)
        if self.subject and saved["sub"] != self.subject:
            raise Stop("Profile changed. Restart.")
        form = {k: saved[k] for k in ("client_id", "client_secret", "refresh_token")}
        response = http.post(
            TOKEN, data=dict(form, grant_type="refresh_token"), timeout=15, allow_redirects=False
        )
        if response.status_code != 200:
            raise Stop("Refresh failed. Check grant or connectivity.")
        body = response.json()
        validate_scope(body["scope"].split(), self.write)
        token = body["access_token"]
        self.subject = identity(token, saved["email"], saved["sub"])
        if body.get("refresh_token") and body["refresh_token"] != saved["refresh_token"]:
            saved["refresh_token"] = body["refresh_token"]
            keychain().set_password(service(self.write), "grant", json.dumps(saved))
        self.access = token
        self.until = time.monotonic() + max(0, int(body["expires_in"]) - 120)
        return token


def parse(response, request_id):
    if response.headers.get("Content-Type", "").lower().startswith("text/event-stream"):
        events = response.text.replace("\r\n", "\n").split("\n\n")
        messages = [
            json.loads(
                "\n".join(
                    line[5:].lstrip() for line in event.splitlines() if line.startswith("data:")
                )
            )
            for event in events
            if any(line.startswith("data:") for line in event.splitlines())
        ]
        message = next(m for m in messages if m.get("id") == request_id)
    else:
        message = response.json()
    if message.get("id") != request_id or "error" in message:
        raise Stop("Google rejected request. Review access or parameters.")
    result = message["result"]
    if result.get("isError"):
        raise Stop("Tool failed. Review permission or use Google Tasks.")
    data = result.get("structuredContent")
    if data is None:
        content = result["content"]
        if len(content) != 1 or content[0]["type"] != "text":
            raise Stop("Unsupported result format.")
        data = json.loads(content[0]["text"])
    if not isinstance(data, dict):
        raise Stop("Unexpected result.")
    return data


class Google:
    def __init__(self, session):
        self.session = session

    def __call__(self, name, args):
        read = name in READS
        if not read and not (self.session.write and name in WRITES):
            raise Stop("Tool disabled.")
        for n in range(3 if read else 1):
            rid = uuid.uuid4().hex
            body = {
                "jsonrpc": "2.0",
                "id": rid,
                "method": "tools/call",
                "params": {"name": name, "arguments": args},
            }
            headers = {
                "Authorization": "Bearer " + self.session.token(),
                "Accept": "application/json, text/event-stream",
            }
            try:
                r = http.post(
                    BASE, json=body, headers=headers, timeout=(5, 20), allow_redirects=False
                )
            except requests.RequestException:
                if read and n < 2:
                    time.sleep(0.5 * 2**n)
                    continue
                raise Stop("Network error.") from None
            if r.status_code == 200:
                data = parse(r, rid)
                if name == "list_tasks":
                    if set(data) - {"tasks", "nextPageToken"} or not isinstance(
                        data.get("tasks", []), list
                    ):
                        raise Stop("Unknown task page format.")
                    if not isinstance(data.get("nextPageToken", ""), str):
                        raise Stop("Invalid cursor.")
                    for row in data.get("tasks", []):
                        if not isinstance(row, dict) or not row.get("id"):
                            raise Stop("Missing task identity.")
                return data
            if read and n == 0 and r.status_code == 401:
                self.session.until = 0
                continue
            if read and n < 2 and r.status_code in (429, 500, 502, 503, 504):
                wait = r.headers.get("Retry-After", str(2**n))
                if wait.isdigit() and int(wait) <= 5:
                    time.sleep(int(wait))
                    continue
            raise Stop("Google request failed (HTTP %d)." % r.status_code)


def probe():
    r = http.get(
        "https://tasksmcp.googleapis.com/.well-known/oauth-protected-resource/mcp/v1self",
        timeout=10,
        allow_redirects=False,
    )
    data = r.json()
    if (
        r.status_code != 200
        or data["resource"] != BASE
        or not {TASKS, TASKS + ".readonly"}.issubset(data["scopes_supported"])
        or "https://accounts.google.com/" not in data["authorization_servers"]
    ):
        raise Stop("Discovery metadata mismatch.")
