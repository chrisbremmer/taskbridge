"""Synthetic local data. No account connection."""

from .engine import Stop


def demo(tool, args):
    if tool == "list_task_lists":
        return {"taskLists": [{"id": "sample", "title": "Inbox"}]}
    row = {
        "id": "demo",
        "taskListId": "sample",
        "title": "Return library book",
        "deadlineDate": "2001-01-01",
        "starred": True,
        "lastModified": "2000-12-31T12:00:00Z",
    }
    if tool == "list_tasks":
        f = args["filter"]
        return {
            "tasks": [] if f.get("state") == "COMPLETED" or f.get("starred") is False else [row]
        }
    if tool == "get_task" and args.get("taskId") == "demo":
        return row
    raise Stop("Demo item unavailable.")
