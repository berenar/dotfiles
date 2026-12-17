#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import threading
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

COMMAND_TIMEOUT_SECONDS = 45
DEFAULT_CLAUDE_CONFIG_DIR = Path.home() / ".claude-mvst"
DEFAULT_CODEX_HOME = Path.home() / ".codex"
FRESH_SNAPSHOT_AGE = timedelta(minutes=15)
RECENT_CODEX_SESSION_COUNT = 10
CODEX_SESSION_TAIL_BYTES = 512 * 1024
CODEX_MAIN_LIMIT_ID = "codex"
SESSION_WINDOW = timedelta(hours=5)
WEEKLY_WINDOW = timedelta(days=7)

EMPTY_LEFT_PERCENT = 2
LOW_LEFT_PERCENT_WITHOUT_PACE = 20
SAVE_BELOW_PACE = 0.8
FREE_FROM_PACE = 1.2
MODES_BY_SEVERITY = ("empty", "save", "normal", "free")

ALL_PROVIDERS_ARGUMENT = "all"
PROVIDERS_BY_PROCESS_NAME = {
    "claude": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "agy": "antigravity",
    "antigravity": "antigravity",
}
PROVIDERS_BY_ENVIRONMENT_MARKER = {
    "CLAUDECODE": "claude",
    "CODEX_THREAD_ID": "codex",
    "OPENCODE": "opencode",
    "ANTIGRAVITY_CONVERSATION_ID": "antigravity",
}

class UsageError(Exception):
    pass


@dataclass(frozen=True)
class Limit:
    name: str
    left_percent: float
    resets_at: datetime | None = None
    window: timedelta | None = None
    is_model_specific: bool = False


@dataclass(frozen=True)
class Snapshot:
    limits: list[Limit]
    taken_at: datetime
    is_live: bool = False


def is_still_valid(snapshot: Snapshot, now: datetime) -> bool:
    return bool(snapshot.limits) and all(
        limit.resets_at is None or limit.resets_at > now for limit in snapshot.limits
    )


def is_fresh(snapshot: Snapshot, now: datetime) -> bool:
    return is_still_valid(snapshot, now) and now - snapshot.taken_at <= FRESH_SNAPSHOT_AGE


def run_command(command: list[str], environment: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=COMMAND_TIMEOUT_SECONDS,
        env=environment,
    )
    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()[:300]
        raise UsageError(f"{command[0]} exited with {result.returncode}: {details}")
    return result.stdout


def get_claude_config_dir() -> Path:
    configured = os.environ.get("CLAUDE_CONFIG_DIR")
    if configured:
        return Path(configured).expanduser()
    return DEFAULT_CLAUDE_CONFIG_DIR if DEFAULT_CLAUDE_CONFIG_DIR.is_dir() else Path.home()


def parse_claude_limit(entry: dict) -> Limit:
    is_session = entry["group"] == "session"
    base_name = "session" if is_session else "weekly"
    model = (entry.get("scope") or {}).get("model") or {}
    model_name = model.get("display_name")
    used_percent = entry.get("percent_precise")
    return Limit(
        name=f"{base_name} ({model_name})" if model_name else base_name,
        left_percent=100 - (entry["percent"] if used_percent is None else used_percent),
        resets_at=datetime.fromisoformat(entry["resets_at"]) if entry.get("resets_at") else None,
        window=SESSION_WINDOW if is_session else WEEKLY_WINDOW,
        is_model_specific=bool(model_name),
    )


def read_claude_snapshot() -> Snapshot | None:
    config = json.loads((get_claude_config_dir() / ".claude.json").read_text())
    cached = config.get("cachedUsageUtilization")
    account_id = (config.get("oauthAccount") or {}).get("accountUuid")
    if not cached or cached["accountUuid"] != account_id:
        return None
    return Snapshot(
        limits=[parse_claude_limit(entry) for entry in cached["utilization"]["limits"]],
        taken_at=datetime.fromtimestamp(cached["fetchedAtMs"] / 1000, timezone.utc),
    )


def fetch_claude_snapshot() -> Snapshot:
    environment = dict(os.environ)
    if DEFAULT_CLAUDE_CONFIG_DIR.is_dir():
        environment.setdefault("CLAUDE_CONFIG_DIR", str(DEFAULT_CLAUDE_CONFIG_DIR))
    environment.pop("CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", None)
    started_at = datetime.now(timezone.utc)
    run_command(
        [
            "claude",
            "-p",
            "/usage",
            "--no-session-persistence",
            "--strict-mcp-config",
            "--setting-sources",
            "",
        ],
        environment,
    )
    snapshot = read_claude_snapshot()
    if not snapshot or snapshot.taken_at < started_at:
        raise UsageError("claude did not refresh its limits")
    return replace(snapshot, is_live=True)


def send_message(process: subprocess.Popen, message: dict) -> None:
    process.stdin.write(json.dumps(message) + "\n")
    process.stdin.flush()


def read_response(process: subprocess.Popen, request_id: int) -> dict:
    for line in process.stdout:
        message = json.loads(line)
        if message.get("id") != request_id:
            continue
        if "error" in message:
            raise UsageError(f"codex: {message['error'].get('message')}")
        return message["result"]
    raise UsageError("codex app-server closed without an answer")


def read_codex_rate_limits() -> dict:
    process = subprocess.Popen(
        ["codex", "app-server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    watchdog = threading.Timer(COMMAND_TIMEOUT_SECONDS, process.kill)
    watchdog.start()
    try:
        client = {"name": "usage-check", "version": "1.0.0"}
        send_message(process, {"id": 1, "method": "initialize", "params": {"clientInfo": client}})
        read_response(process, 1)
        send_message(process, {"method": "initialized"})
        send_message(process, {"id": 2, "method": "account/rateLimits/read"})
        return read_response(process, 2)
    finally:
        watchdog.cancel()
        process.kill()
        process.wait()


def describe_window(window: timedelta) -> str:
    if window == SESSION_WINDOW:
        return "session"
    if window == WEEKLY_WINDOW:
        return "weekly"
    return f"{window.total_seconds() / 3600:g}h"


def parse_codex_limits(payload: dict) -> list[Limit]:
    snapshots = payload.get("rateLimitsByLimitId") or {CODEX_MAIN_LIMIT_ID: payload["rateLimits"]}
    limits = []
    for limit_id, snapshot in snapshots.items():
        is_model_specific = limit_id != CODEX_MAIN_LIMIT_ID
        for bucket in (snapshot.get("primary"), snapshot.get("secondary")):
            if not bucket:
                continue
            minutes = bucket.get("windowDurationMins")
            window = timedelta(minutes=minutes) if minutes else None
            base_name = describe_window(window) if window else "limit"
            scope = snapshot.get("limitName") or limit_id
            limits.append(
                Limit(
                    name=f"{base_name} ({scope})" if is_model_specific else base_name,
                    left_percent=100 - bucket["usedPercent"],
                    resets_at=datetime.fromtimestamp(bucket["resetsAt"], timezone.utc)
                    if bucket.get("resetsAt")
                    else None,
                    window=window,
                    is_model_specific=is_model_specific,
                )
            )
    return limits


def fetch_codex_snapshot() -> Snapshot:
    return Snapshot(parse_codex_limits(read_codex_rate_limits()), datetime.now(timezone.utc), is_live=True)


def read_file_tail(path: Path, size: int) -> str:
    with path.open("rb") as file:
        file.seek(max(0, path.stat().st_size - size))
        return file.read().decode(errors="ignore")


def parse_codex_session_event(line: str) -> Snapshot | None:
    try:
        event = json.loads(line)
    except ValueError:
        return None
    rate_limits = (event.get("payload") or {}).get("rate_limits")
    if not rate_limits or rate_limits.get("limit_id") != CODEX_MAIN_LIMIT_ID:
        return None
    buckets = [rate_limits.get("primary"), rate_limits.get("secondary")]
    return Snapshot(
        limits=[
            Limit(
                name=describe_window(timedelta(minutes=bucket["window_minutes"])),
                left_percent=100 - bucket["used_percent"],
                resets_at=datetime.fromtimestamp(bucket["resets_at"], timezone.utc),
                window=timedelta(minutes=bucket["window_minutes"]),
            )
            for bucket in buckets
            if bucket
        ],
        taken_at=datetime.fromisoformat(event["timestamp"]),
    )


def read_last_session_snapshot(path: Path) -> Snapshot | None:
    for line in reversed(read_file_tail(path, CODEX_SESSION_TAIL_BYTES).splitlines()):
        if '"rate_limits"' not in line:
            continue
        snapshot = parse_codex_session_event(line)
        if snapshot:
            return snapshot
    return None


def read_codex_snapshot() -> Snapshot | None:
    codex_home = Path(os.environ.get("CODEX_HOME") or DEFAULT_CODEX_HOME)
    session_files = sorted(
        (codex_home / "sessions").rglob("*.jsonl"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    snapshots = [
        snapshot
        for path in session_files[:RECENT_CODEX_SESSION_COUNT]
        if (snapshot := read_last_session_snapshot(path))
    ]
    return max(snapshots, key=lambda snapshot: snapshot.taken_at, default=None)


def parse_antigravity_limits(payload: dict) -> list[Limit]:
    return [
        Limit(
            name=f"{bucket['window']} ({group['name']})",
            left_percent=bucket["remaining_fraction"] * 100,
            resets_at=datetime.fromisoformat(bucket["reset_time"])
            if bucket.get("reset_time")
            else None,
            window=WEEKLY_WINDOW if bucket["window"] == "weekly" else None,
        )
        for group in payload["command"]["data"]["groups"]
        for bucket in group["buckets"]
    ]


def fetch_antigravity_snapshot() -> Snapshot:
    payload = json.loads(run_command(["agy", "usage", "--json"]))
    return Snapshot(parse_antigravity_limits(payload), datetime.now(timezone.utc), is_live=True)


def parse_opencode_limits(payload: dict) -> list[Limit]:
    return [
        Limit(
            name=f"{'shared ' if budget.get('shared') else ''}budget (${budget['limit']:g})",
            left_percent=max(0, 100 * (1 - budget["spent"] / budget["limit"])),
            resets_at=datetime.fromtimestamp(budget["resetsAt"] / 1000, timezone.utc)
            if budget.get("resetsAt")
            else None,
        )
        for budget in payload["data"]["budgets"]
        if budget["limit"] > 0
    ]


def fetch_opencode_snapshot() -> Snapshot:
    payload = json.loads(run_command(["opencode", "api", "experimental.usage.limits"]))
    return Snapshot(parse_opencode_limits(payload), datetime.now(timezone.utc), is_live=True)


FETCHERS: dict[str, Callable[[], Snapshot]] = {
    "claude": fetch_claude_snapshot,
    "codex": fetch_codex_snapshot,
    "opencode": fetch_opencode_snapshot,
    "antigravity": fetch_antigravity_snapshot,
}
LOCAL_READERS: dict[str, Callable[[], Snapshot | None]] = {
    "claude": read_claude_snapshot,
    "codex": read_codex_snapshot,
}
EXPECTED_ERRORS = (UsageError, OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError)


def read_local_snapshot(provider: str) -> Snapshot | None:
    if provider not in LOCAL_READERS:
        return None
    try:
        return LOCAL_READERS[provider]()
    except EXPECTED_ERRORS:
        return None


def load_snapshot(provider: str) -> Snapshot:
    local_snapshot = read_local_snapshot(provider)
    if local_snapshot and is_fresh(local_snapshot, datetime.now(timezone.utc)):
        return local_snapshot
    try:
        return FETCHERS[provider]()
    except EXPECTED_ERRORS:
        if local_snapshot and is_still_valid(local_snapshot, datetime.now(timezone.utc)):
            return local_snapshot
        raise


def list_ancestor_process_names() -> list[str]:
    try:
        output = run_command(["ps", "-axo", "pid=,ppid=,comm="])
    except (UsageError, OSError, subprocess.SubprocessError):
        return []
    processes = {}
    for line in output.splitlines():
        process_id, parent_id, command = line.split(maxsplit=2)
        processes[int(process_id)] = (int(parent_id), Path(command).name)
    names = []
    process_id = os.getppid()
    while process_id in processes:
        process_id, name = processes[process_id]
        names.append(name)
    return names


def detect_provider(ancestor_names: list[str], environment: Mapping[str, str]) -> str | None:
    for name in ancestor_names:
        if name in PROVIDERS_BY_PROCESS_NAME:
            return PROVIDERS_BY_PROCESS_NAME[name]
    marked_providers = [
        provider
        for marker, provider in PROVIDERS_BY_ENVIRONMENT_MARKER.items()
        if environment.get(marker)
    ]
    return marked_providers[0] if len(marked_providers) == 1 else None


def resolve_providers(arguments: list[str]) -> list[str]:
    if arguments == [ALL_PROVIDERS_ARGUMENT]:
        return list(FETCHERS)
    if arguments:
        return arguments
    provider = detect_provider(list_ancestor_process_names(), os.environ)
    return [provider] if provider else []


def calculate_pace(limit: Limit, now: datetime) -> float | None:
    if not limit.resets_at or not limit.window:
        return None
    time_left_percent = 100 * ((limit.resets_at - now) / limit.window)
    if time_left_percent <= 0:
        return None
    return limit.left_percent / time_left_percent


def choose_mode(limit: Limit, now: datetime) -> str:
    if limit.left_percent <= EMPTY_LEFT_PERCENT:
        return "empty"
    pace = calculate_pace(limit, now)
    if pace is None:
        return "save" if limit.left_percent < LOW_LEFT_PERCENT_WITHOUT_PACE else "normal"
    if pace < SAVE_BELOW_PACE:
        return "save"
    if pace >= FREE_FROM_PACE:
        return "free"
    return "normal"


def choose_provider_mode(limits: list[Limit], now: datetime) -> str:
    shared_limits = [limit for limit in limits if not limit.is_model_specific]
    modes = [choose_mode(limit, now) for limit in shared_limits or limits]
    return min(modes, key=MODES_BY_SEVERITY.index)


def format_duration(duration: timedelta) -> str:
    total_minutes = max(0, int(duration.total_seconds() // 60))
    days, remaining_minutes = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(remaining_minutes, 60)
    return f"{days}d {hours}h" if days else f"{hours}h {minutes}m"


def format_limit(limit: Limit, now: datetime) -> str:
    pace = calculate_pace(limit, now)
    reset = f"resets in {format_duration(limit.resets_at - now)}" if limit.resets_at else "reset unknown"
    pace_text = f"pace {pace:.2f}" if pace is not None else "pace unknown"
    return (
        f"  {limit.name:<26} {limit.left_percent:5.1f}% left  "
        f"{reset:<20} {pace_text:<13} {choose_mode(limit, now)}"
    )


def format_source(snapshot: Snapshot, now: datetime) -> str:
    if snapshot.is_live:
        return "live"
    age = now - snapshot.taken_at
    if age < timedelta(minutes=1):
        return f"saved {max(0, int(age.total_seconds()))}s ago"
    return f"saved {format_duration(age)} ago"


def build_report(provider: str) -> tuple[str, bool]:
    try:
        snapshot = load_snapshot(provider)
        if not snapshot.limits:
            raise UsageError("no limits in the answer, the output format may have changed")
        now = datetime.now(timezone.utc)
        mode = choose_provider_mode(snapshot.limits, now)
        lines = [f"{provider}: {mode} ({format_source(snapshot, now)})"]
        lines.extend(format_limit(limit, now) for limit in snapshot.limits)
        return "\n".join(lines), True
    except FileNotFoundError:
        return f"{provider}: unknown (CLI not installed)", False
    except EXPECTED_ERRORS as error:
        return f"{provider}: unknown ({type(error).__name__}: {error})", False


def main() -> int:
    providers = resolve_providers(sys.argv[1:])
    if not providers:
        print(f"Cannot detect the calling agent. Pass your provider: {', '.join(FETCHERS)}", file=sys.stderr)
        return 2
    unknown_providers = [provider for provider in providers if provider not in FETCHERS]
    if unknown_providers:
        print(f"Unknown provider: {', '.join(unknown_providers)}. Use: {', '.join(FETCHERS)}", file=sys.stderr)
        return 2
    with ThreadPoolExecutor(max_workers=len(providers)) as executor:
        reports = list(executor.map(build_report, providers))
    print("\n".join(text for text, _ in reports))
    return 0 if any(succeeded for _, succeeded in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
