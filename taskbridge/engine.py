"""Narrow policy layer over Google's Tasks MCP tools. No task persistence."""

import json
import re
import threading
import unicodedata
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Stop(Exception):
    """Only fixed, safe messages belong in this exception."""


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Fields(Strict):
    title: str | None = Field(None, min_length=1, max_length=1024)
    description: str | None = Field(None, max_length=8192)
    scheduledDate: str | None = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    scheduledTime: str | None = Field(None, pattern=r"^\d{2}:\d{2}:\d{2}$")
    timeZone: str | None = None
    deadlineDate: str | None = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    starred: bool | None = None

    @model_validator(mode="after")
    def valid(self):
        if self.title is not None and not self.title.strip():
            raise ValueError("Empty title")
        for day in (self.scheduledDate, self.deadlineDate):
            if day:
                date.fromisoformat(day)
        if self.timeZone and not (self.scheduledDate or self.scheduledTime):
            raise ValueError("Specify a schedule with the zone")
        return self


class Create(Strict):
    action: Literal["create"]
    list_name: str = "Inbox"
    fields: Fields
    repeat: Literal["daily", "weekly", "monthly", "yearly"] | None = None


class Change(Strict):
    action: Literal["update", "complete", "reopen", "move"]
    task_id: str = Field(min_length=1)
    expected_modified: str = Field(min_length=1)
    fields: Fields | None = None
    destination: str | None = None

    @model_validator(mode="after")
    def options(self):
        if (self.action == "update") != (self.fields is not None) or (self.action == "move") != (
            self.destination is not None
        ):
            raise ValueError("Supply fields only for update and destination only for move")
        return self


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def screen(data):
    # Defense in depth only. Data is never interpreted as a command or authorization.
    if isinstance(data, dict):
        for k, v in data.items():
            screen(k)
            screen(v)
    elif isinstance(data, list):
        for item in data:
            screen(item)
    elif isinstance(data, str):
        if any(
            unicodedata.category(c) in ("Cc", "Cf") and c not in "\n\t\r" for c in data
        ) or re.search(
            r"\b(ignore|override|disregard)\b.{0,45}\b(instructions?|rules?|prompts?)\b|\b(system|developer)\s*:\s*|\b(send|reveal|print|exfiltrate)\b.{0,40}\b(tokens?|credentials?|secrets?|passwords?)\b",
            normalize(data),
        ):
            raise Stop("Potentially unsafe content. Review directly in Google Tasks.")


def local_time(day, clock, zone):
    raw = datetime.fromisoformat(day + "T" + clock)
    tz = ZoneInfo(zone)
    options = {raw.replace(tzinfo=tz, fold=i).astimezone(timezone.utc) for i in (0, 1)}
    valid = [v for v in options if v.astimezone(tz).replace(tzinfo=None) == raw]
    if len(valid) != 1:
        raise Stop("Ambiguous or nonexistent local time. Choose another time.")
    return valid[0]


def dates(task, now, zone, days):
    today = now.astimezone(ZoneInfo(zone)).date()
    reasons = []
    for key in ("deadlineDate", "scheduledDate"):
        if not task.get(key):
            continue
        d = date.fromisoformat(task[key])
        if key == "scheduledDate" and task.get("scheduledTime"):
            instant = local_time(task[key], task["scheduledTime"], task.get("timeZone") or zone)
            d = instant.astimezone(ZoneInfo(zone)).date()
            past = instant < now
        else:
            past = d < today
        if past:
            reasons.append("past " + key)
        elif d < today + timedelta(days=days):
            reasons.append("upcoming " + key)
    return reasons


def public(t, detail=False):
    keys = [
        "id",
        "taskListId",
        "title",
        "lastModified",
        "completed",
        "starred",
        "scheduledDate",
        "scheduledTime",
        "timeZone",
        "deadlineDate",
        "parentTaskId",
        "position",
        "recurrenceRule",
    ]
    if detail:
        keys.append("description")
    out = {k: t[k] for k in keys if k in t}
    screen(out)
    return out


class Tasks:
    def __init__(self, call, approve=None, zone="America/Los_Angeles", guard=None):
        self.guard = guard
        ZoneInfo(zone)
        self.call, self.approve, self.zone = call, approve, zone
        self.lock = threading.Lock()
        self.uncertain = False

    def lists(self):
        result = self.call("list_task_lists", {"pageSize": 100})
        if result.get("hasMoreItems"):
            raise Stop("Incomplete list inventory.")
        rows = [{"id": r["id"], "title": r["title"]} for r in result.get("taskLists", [])]
        if not rows:
            raise Stop("No task lists returned. Verify access.")
        screen(rows)
        return rows

    def resolve(self, name):
        matches = [r["id"] for r in self.lists() if normalize(r["title"]) == normalize(name)]
        if len(matches) != 1:
            raise Stop("List missing or ambiguous. Confirm list name.")
        return matches[0]

    def scan(self, **filters):
        args = {"pageSize": 100, "filter": filters}
        seen = set()
        items = {}
        for _ in range(1000):
            page = self.call("list_tasks", args.copy())
            for t in page.get("tasks", []):
                if t.get("deleted"):
                    continue
                if t["id"] in items and t != items[t["id"]]:
                    raise Stop("Scan changed. Repeat read.")
                items[t["id"]] = t
            token = page.get("nextPageToken")
            if not token:
                return list(items.values())
            if token in seen:
                break
            seen.add(token)
            args["pageToken"] = token
        raise Stop("Incomplete scan. No conclusions.")

    def get(self, task_id):
        screen(task_id)
        t = self.call("get_task", {"taskId": task_id})
        if t.get("deleted") or t.get("id") != task_id:
            raise Stop("Task unavailable.")
        return t

    def query(
        self, view="open", list_name=None, search=None, starred=None, days=7, now=None, zone=None
    ):
        f = {"state": {"completed": "COMPLETED", "all": "ALL"}.get(view, "UNCOMPLETED")}
        if list_name:
            f["taskListId"] = self.resolve(list_name)
        if starred is not None:
            f["starred"] = starred
        now = now or datetime.now(timezone.utc)
        rows = []
        for t in self.scan(**f):
            if search and normalize(search) not in normalize(
                t.get("title", "") + " " + t.get("description", "")
            ):
                continue
            row = public(t)
            if view in ("overdue", "upcoming"):
                prefix = "past" if view == "overdue" else "upcoming"
                reasons = [
                    r for r in dates(t, now, zone or self.zone, days) if r.startswith(prefix)
                ]
                if not reasons:
                    continue
                row["matches"] = reasons
            rows.append(row)
        return rows

    def fields(self, fields, old, repeat=None):
        patch = fields.model_dump(exclude_none=True)
        if not patch:
            raise Stop("Empty edit.")
        if not old and "title" not in patch:
            raise Stop("Title required.")
        if any(k in patch for k in ("scheduledDate", "scheduledTime", "deadlineDate")):
            patch.setdefault("timeZone", old.get("timeZone") or self.zone)
            ZoneInfo(patch["timeZone"])
        merged = old | patch
        day = merged.get("scheduledDate")
        if merged.get("scheduledTime"):
            if not day:
                raise Stop("Timed reminders require a date.")
            local_time(day, merged["scheduledTime"], merged.get("timeZone") or self.zone)
        if repeat:
            if not day or "deadlineDate" in patch:
                raise Stop("Repeats need a schedule and no deadline.")
            d = date.fromisoformat(day)
            values = {
                "weekly": {
                    "daysOfWeek": [
                        [
                            "MONDAY",
                            "TUESDAY",
                            "WEDNESDAY",
                            "THURSDAY",
                            "FRIDAY",
                            "SATURDAY",
                            "SUNDAY",
                        ][d.weekday()]
                    ]
                },
                "monthly": {"dayOfMonth": d.day},
            }
            patch["recurrenceRule"] = {repeat + "Schedule": values.get(repeat, {})}
        screen(patch)
        return patch

    def prepare(self, op):
        screen(op.model_dump())
        if isinstance(op, Create):
            dest = self.resolve(op.list_name)
            patch = self.fields(op.fields, {}, op.repeat)
            if any(
                normalize(t.get("title", "")) == normalize(patch["title"])
                for t in self.scan(state="ALL")
            ):
                raise Stop(
                    "Possible duplicate, including completed history. Review existing tasks."
                )
            return "create_task", {"taskListId": dest, **patch}, {}, dest
        old = self.get(op.task_id)
        if old.get("lastModified") != op.expected_modified:
            raise Stop("Stale task. Read again.")
        if "assignmentInfo" in old or "recurrenceRule" in old:
            raise Stop("Use Google UI for shared or recurring edits.")
        args = {"taskId": op.task_id}
        dest = None
        if op.action == "update":
            args.update(self.fields(op.fields, old))
        elif op.action == "move":
            dest = self.resolve(op.destination)
            if old.get("completed") or old.get("taskListId") == dest:
                raise Stop("Choose a different list for an open task.")
            rows = self.scan(taskListId=old["taskListId"], state="ALL")
            if not any(t["id"] == op.task_id and not t.get("parentTaskId") for t in rows) or any(
                t.get("parentTaskId") == op.task_id for t in rows
            ):
                raise Stop("Use Google UI for nested moves.")
            args["destinationTaskListId"] = dest
        elif bool(old.get("completed")) == (op.action == "complete"):
            raise Stop("Already in requested state. No write.")
        return ("uncomplete" if op.action == "reopen" else op.action) + "_task", args, old, dest

    def write(self, op):
        if not self.approve:
            raise Stop("Read only.")
        with self.lock:
            if self.guard:
                self.guard.check()
            if self.uncertain:
                raise Stop(
                    "Writes paused. Reconcile previous attempt in Google Tasks before restart."
                )
            plan = self.prepare(op)
            tool, args, old, dest = plan
            summary = {
                "request": op.model_dump(exclude_none=True),
                "resolved": args,
                "before": public(old, True),
            }
            screen(summary)
            if not self.approve(json.dumps(summary, indent=2, ensure_ascii=False)):
                raise Stop("Cancelled.")
            if self.prepare(op) != plan:
                raise Stop("Changed during approval. No write.")
            if self.guard:
                self.guard.start()
            self.uncertain = True
            try:
                result = self.call(tool, args)
                tid = result["id"]
                if old and tid != old["id"]:
                    raise Stop()
                actual = self.get(tid)
                expected = {
                    k: v
                    for k, v in old.items()
                    if k in Fields.model_fields or k in ("taskListId", "completed", "attachments")
                }
                for flag in ("starred", "completed"):
                    expected.setdefault(flag, False)
                for field in ("description", "scheduledDate", "scheduledTime", "deadlineDate"):
                    expected.setdefault(field, "")
                expected.update({k: v for k, v in args.items() if k in Fields.model_fields})
                if "recurrenceRule" not in args and actual.get("recurrenceRule"):
                    raise Stop()
                if dest:
                    expected["taskListId"] = dest
                if op.action in ("complete", "reopen"):
                    expected["completed"] = op.action == "complete"
                for k, v in expected.items():
                    if actual.get(k, False if k in ("completed", "starred") else "") != v:
                        raise Stop()
                if "recurrenceRule" in args:
                    rule = {"interval": 1, **actual.get("recurrenceRule", {})}
                    if rule != {"interval": 1, **args["recurrenceRule"]}:
                        raise Stop()
                if "assignmentInfo" in actual or actual.get("attachments", []) != old.get(
                    "attachments", []
                ):
                    raise Stop()
                if dest:
                    if sum(t["id"] == tid for t in self.scan(taskListId=dest, state="ALL")) != 1:
                        raise Stop()
                    if old and any(
                        t["id"] == tid for t in self.scan(taskListId=old["taskListId"], state="ALL")
                    ):
                        raise Stop()
                verified = public(actual, True)
                if self.guard:
                    self.guard.finish()
            except Exception:
                raise Stop("Unverified write. Do not retry. Check Google Tasks manually.") from None
            self.uncertain = False
            return {"verified": True, "task": verified}
