"""Finalize active T3 hours; retain missed intervals and uncertain deliveries."""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.request
from zoneinfo import ZoneInfo

PREFIX = "[agent-module hourly-close "
NOTICE = "[agent-module delivery-notice "
UTC = timezone.utc


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def boundary(now, zone):
    return now.astimezone(ZoneInfo(zone)).replace(minute=0, second=0, microsecond=0).astimezone(UTC).isoformat()


def pending_hours(saved, now, zone):
    end = instant(boundary(now, zone))
    prior = instant(saved.get("lastBoundary", saved.get("lastCheckedHour", end.isoformat())))
    first = prior + timedelta(hours=1) if prior < end else end
    hours = set(saved.get("pendingHours", []))
    while first <= end:
        key = first.isoformat()
        if key != saved.get("lastHandledHour"):
            hours.add(key)
        first += timedelta(hours=1)
    saved["pendingHours"] = sorted(hours)
    saved["lastBoundary"] = end.isoformat()


class NativeRead:
    """Short-lived read-only MCP access, issued/revoked by the supported T3 CLI."""
    def __init__(self, binary):
        self.binary, self.session, self.sequence = binary, None, 0
        issued = subprocess.check_output([binary, "auth", "session", "issue", "--scope",
            "orchestration:read", "--subject", "mcp-client", "--ttl", "5m", "--label",
            "agent-module-hourly-reader", "--json"], text=True, timeout=30)
        info = json.loads(issued)
        self.token, self.auth_id = info["token"], info["sessionId"]
        try:
            self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                "clientInfo": {"name": "agent-module-hourly-reader", "version": "1"}})
            self.rpc("notifications/initialized", notify=True)
        except Exception:
            self.close()
            raise

    def rpc(self, method, params=None, notify=False):
        self.sequence += 1
        body = {"jsonrpc": "2.0", "method": method}
        if not notify:
            body["id"] = self.sequence
        if params is not None:
            body["params"] = params
        headers = {"Authorization": "Bearer " + self.token, "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request("http://127.0.0.1:3773/mcp",
            json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(request, timeout=45) as response:
            self.session = response.headers.get("Mcp-Session-Id", self.session)
            raw = response.read().decode()
        if not raw.strip():
            return {}
        if not raw.lstrip().startswith("{"):
            raw = [line[5:].strip() for line in raw.splitlines() if line.startswith("data:")][-1]
        result = json.loads(raw)
        if "error" in result:
            raise RuntimeError("Native read request failed")
        return result.get("result", {})

    def read(self, name, arguments):
        result = self.rpc("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise RuntimeError("Native read tool failed")
        if "structuredContent" in result:
            return result["structuredContent"]
        return json.loads(next(item["text"] for item in result["content"] if item["type"] == "text"))

    def close(self):
        subprocess.run([self.binary, "auth", "session", "revoke", self.auth_id],
            capture_output=True, timeout=30, check=False)


def refresh(project, saved, read):
    listed = read("t3_thread_list", {"projectId": project["projectId"], "limit": 100, "includeSubagents": True})
    threads = list(listed["threads"])
    while listed.get("nextCursor") is not None:
        listed = read("t3_thread_list", {"projectId": project["projectId"],
            "limit": 100, "cursor": listed["nextCursor"], "includeSubagents": True})
        threads.extend(listed["threads"])
    ledger = saved.setdefault("threads", {})
    coordinator_found = False
    for shell in threads:
        tid = shell["threadId"]
        entry = ledger.setdefault(tid, {"runs": {}, "markers": {}})
        cursor = entry.get("cursor")
        while True:
            arguments = {"threadId": tid, "view": "messages", "limit": 100,
                         "runLimit": 50, "maxCharsPerItem": 256}
            if cursor is not None:
                arguments["afterPosition"] = cursor
            detail = read("t3_thread_read", arguments)
            if detail["thread"]["projectId"] != project["projectId"]:
                raise ValueError("Cross-project thread; no dispatch")
            entry["activeRunId"] = detail["thread"].get("activeRunId")
            coordinator_found |= tid == project["coordinatorThreadId"]
            for run in detail["recentRuns"]:
                entry["runs"].setdefault(run["runId"], {}).update(run)
            for item in detail["items"]:
                if item.get("runId"):
                    run = entry["runs"].setdefault(item["runId"], {})
                    times = set(run.get("eventTimes", []))
                    times.add(item["updatedAt"])
                    run["eventTimes"] = sorted(times)
                if item["type"] == "user_message" and item.get("runId"):
                    run.setdefault("requestedAt", item["updatedAt"])
                    text = item.get("text") or ""
                    if text.startswith((PREFIX, NOTICE)):
                        marker = text.split("\n", 1)[0]
                        entry["markers"][marker] = item["runId"]
                        run["finalizer"] = True
            positions = [item["position"] for item in detail["items"]]
            following = detail.get("nextPosition")
            if following is None and positions:
                following = max(positions)
            if detail["hasMore"] and (following is None or cursor is not None and following <= cursor):
                raise ValueError("History cursor did not advance; no dispatch")
            if following is not None:
                cursor = following
            if not detail["hasMore"]:
                break
        entry["cursor"] = cursor
    if not coordinator_found:
        raise ValueError("Coordinator missing; no dispatch")


def activity(saved, start, end):
    for entry in saved.get("threads", {}).values():
        for run_id, run in entry["runs"].items():
            if run.get("finalizer"):
                continue
            events = run.get("eventTimes", []) + ([run["requestedAt"]] if run.get("requestedAt") else [])
            if any(start <= instant(event) < end for event in events):
                return True
            began = run.get("startedAt") or run.get("requestedAt")
            # Do not invent a span for old runs missing from the recent metadata page.
            if not began or "completedAt" not in run or instant(began) >= end:
                continue
            ended = run["completedAt"]
            if ended and instant(ended) >= start:
                return True
            if not ended and entry.get("activeRunId") == run_id:
                return True
    return False


def dispatch(project, saved, send, persist, dry_run=False, retry=False):
    pending = saved.get("pendingHours", [])
    if not pending:
        return "already-handled"
    entry = saved["threads"][project["coordinatorThreadId"]]
    uncertain = saved.setdefault("uncertainOutboxes", [])
    if saved.get("outbox"):
        uncertain.append(saved.pop("outbox"))
        if not dry_run:
            persist()
    for box in list(uncertain):
        if box["marker"] in entry["markers"]:
            pending = [hour for hour in pending if hour not in box["hours"]]
            uncertain.remove(box)
    saved["pendingHours"] = pending
    if not dry_run:
        persist()
    held = {hour for box in uncertain for hour in box["hours"]}
    hours = [hour for hour in pending if hour not in held]
    if retry and uncertain:
        hours = uncertain.pop(0)["hours"]
    warning = ""
    if uncertain:
        warning = "delivery-uncertain; later hours continue"
        marker = NOTICE + uncertain[0]["hours"][0] + "]"
        notices = saved.setdefault("notices", {})
        if not dry_run and marker not in entry["markers"] and marker not in notices:
            receipt = send(project["coordinatorThreadId"], marker + "\nStandup: an earlier hourly close has "
                "uncertain delivery. Read ~/.t3/agent-module/hourly-state.json for this project. "
                "Show the pending range with one simple retry/hold question; do not retry or "
                "approve it yourself. Later hours continue independently. Do not repeat an "
                "already presented issue or edit the repository.")
            if receipt.get("threadId") != project["coordinatorThreadId"] or not receipt.get("runId"):
                raise ValueError("Uncertain-delivery notice was not confirmed")
            notices[marker] = receipt["runId"]
            entry["runs"].setdefault(receipt["runId"], {})["finalizer"] = True
            persist()
    if not hours:
        return warning or "delivery-recovered"
    start, end = instant(hours[0]) - timedelta(hours=1), instant(hours[-1])
    if not activity(saved, start, end):
        saved["lastHandledHour"] = hours[-1]
        saved["pendingHours"] = [hour for hour in pending if hour not in hours]
        if not dry_run:
            persist()
        return (warning + "; " if warning else "") + "no verified activity"
    if dry_run:
        return (warning + "; " if warning else "") + "would-queue"
    marker = PREFIX + hours[0] + ".." + hours[-1] + "]"
    saved["outbox"] = {"marker": marker, "hours": list(hours), "status": "delivery-uncertain"}
    persist()
    prompt = (f"{marker}\nRead {project['guideAbsolute']}. Finalize observed active hours in "
        f"{start.isoformat()} to {end.isoformat()}; present delayed intervals in one recovery update, "
        "not a burst. State unavailable evidence, including historical runs outside native metadata. "
        "Pair up to three simple steering questions; carry unanswered ones forward. "
        "If this range was already finalized, post nothing. Keep the current hour available on demand. "
        "Do not create workers, edit repositories, merge PRs or approve questions. "
        "This is a queued follow-up, not an interruption.")
    receipt = send(project["coordinatorThreadId"], prompt)
    if receipt.get("threadId") != project["coordinatorThreadId"] or not receipt.get("runId"):
        raise ValueError("No confirmed queue receipt; delivery remains uncertain")
    saved["lastHandledHour"] = hours[-1]
    saved["pendingHours"] = [hour for hour in pending if hour not in hours]
    saved["lastDispatchRunId"] = receipt["runId"]
    entry["runs"].setdefault(receipt["runId"], {})["finalizer"] = True
    saved.pop("outbox")
    persist()
    return (warning + "; " if warning else "") + "queued; completion unverified"


def save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".hourly-")
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(state, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--retry-uncertain", help="Explicitly retry this named project's uncertain delivery")
    args = parser.parse_args()
    args.state.parent.mkdir(parents=True, exist_ok=True)
    with args.state.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Another finalizer is running; skipped")
            return 0
        config = json.loads(args.config.read_text())
        state = json.loads(args.state.read_text()) if args.state.exists() else {}
        reader = NativeRead(config["t3Binary"])
        failures = 0
        try:
            for project in config["projects"]:
                try:
                    saved = state.setdefault(project["projectId"], {})
                    persist = lambda: save_state(args.state, state)
                    pending_hours(saved, datetime.now(UTC), project.get("timezone", "America/New_York"))
                    if not args.dry_run:
                        persist()
                    refresh(project, saved, reader.read)
                    if not args.dry_run:
                        persist()
                    def send(tid, prompt):
                        result = subprocess.run([config["t3Binary"], "thread", "send", tid,
                            prompt, "--json"], check=True, capture_output=True, text=True, timeout=45)
                        return json.loads(result.stdout)
                    result = dispatch(project, saved, send, persist, args.dry_run,
                                      args.retry_uncertain == project["name"])
                    print(project["name"] + ": " + result)
                    if "delivery-uncertain" in result:
                        failures += 1
                except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
                    failures += 1
                    print(project["name"] + ": " + type(error).__name__ + "; pending state retained")
        finally:
            reader.close()
        return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
