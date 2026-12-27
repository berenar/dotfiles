#!/usr/bin/env python3
"""Weekly numbers for the AI usage review, always counted the same way.

Usage: ai-review-numbers.py [--weeks N]   (weeks start on Monday, default 5)
"""

import argparse
import collections
import datetime
import json
import os
import re
import statistics
import subprocess
import tempfile
import zoneinfo
from multiprocessing import Pool
from pathlib import Path

PROJECTS = Path.home() / ".claude-mvst/projects"
CLAUDE = Path.home() / ".local/bin/claude"
TIMEZONE = zoneinfo.ZoneInfo("Europe/Madrid")
CACHE_SECONDS = 300
MIN_REWRITE_TOKENS = 20_000
ZSH_FAILURE = re.compile(
    r"\(eval\):\d+: (?:no matches found: |command not found: [^\n]* )"
)


def local_week(timestamp):
    moment = datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    day = moment.astimezone(TIMEZONE).date()
    return (day - datetime.timedelta(days=day.weekday())).isoformat()


def seconds(timestamp):
    return datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()


def result_text(block):
    content = block.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(x.get("text", "") for x in content or [] if isinstance(x, dict))


def read_transcript(path):
    """Return (is_subagent, agent_type, bash_failures, messages) of one transcript."""
    failures, bash, messages = [], {}, {}
    with open(path, errors="replace") as lines:
        for line in lines:
            is_answer = '"type":"assistant"' in line
            is_failure = '"tool_result"' in line and "(eval):" in line
            if not is_answer and not is_failure:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            message = entry.get("message") or {}
            timestamp = entry.get("timestamp")
            blocks = message.get("content")
            if not timestamp or not isinstance(blocks, list):
                continue
            blocks = [b for b in blocks if isinstance(b, dict)]
            if entry.get("type") == "assistant":
                usage = message.get("usage") or {}
                saved = messages.setdefault(
                    message.get("id"),
                    {"at": timestamp, "words": 0, "final": False, "read": 0, "written": 0, "total": 0},
                )
                saved["words"] += sum(
                    len(b.get("text", "").split()) for b in blocks if b.get("type") == "text"
                )
                saved["final"] |= message.get("stop_reason") == "end_turn"
                saved["read"] = usage.get("cache_read_input_tokens") or 0
                saved["written"] = usage.get("cache_creation_input_tokens") or 0
                saved["total"] = (usage.get("input_tokens") or 0) + saved["read"] + saved["written"]
                for b in blocks:
                    if b.get("type") == "tool_use" and b.get("name") == "Bash":
                        bash[b["id"]] = timestamp
                continue
            for b in blocks:
                call = b.get("tool_use_id")
                if b.get("type") == "tool_result" and call in bash and ZSH_FAILURE.search(result_text(b)):
                    failures.append((call, bash[call]))
    is_subagent = "/subagents/" in path
    agent_type = None
    meta = Path(path[: -len(".jsonl")] + ".meta.json")
    if is_subagent and meta.exists():
        agent_type = json.loads(meta.read_text()).get("agentType")
    return is_subagent, agent_type, failures, messages


def is_long_wait(previous, current):
    return (
        seconds(current["at"]) - seconds(previous["at"]) > CACHE_SECONDS
        and current["read"] < previous["total"] / 2
        and current["written"] > MIN_REWRITE_TOKENS
    )


def start_tokens():
    with tempfile.TemporaryDirectory() as folder:
        output = subprocess.run(
            [CLAUDE, "-p", "/context", "--no-session-persistence"],
            cwd=folder,
            env={**os.environ, "CLAUDE_CONFIG_DIR": str(PROJECTS.parent)},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=90,
        ).stdout
    match = re.search(r"\*\*Tokens:\*\* (\S+)", output)
    return match[1] if match else "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weeks", type=int, default=5)
    weeks = parser.parse_args().weeks
    today = datetime.datetime.now(TIMEZONE).date()
    first = today - datetime.timedelta(days=today.weekday() + 7 * (weeks - 1))
    cutoff = datetime.datetime.combine(first, datetime.time(), TIMEZONE).timestamp()
    paths = [str(p) for p in PROJECTS.rglob("*.jsonl") if p.stat().st_mtime >= cutoff]
    paths.sort(key=os.path.getsize, reverse=True)

    failed_calls, seen = {}, set()
    waits, workers, subagents = (collections.Counter() for _ in range(3))
    answers = collections.defaultdict(list)
    with Pool(8) as pool:
        transcripts = pool.map(read_transcript, paths, chunksize=1)
    transcripts.sort(key=lambda t: min((m["at"] for m in t[3].values()), default=""))
    for is_subagent, agent_type, failures, messages in transcripts:
        failed_calls.update(failures)
        ordered = sorted(messages.items(), key=lambda item: item[1]["at"])
        fresh = [m for key, m in ordered if key not in seen]
        if is_subagent and fresh:
            week = local_week(fresh[0]["at"])
            subagents[week] += 1
            workers[week] += agent_type == "worker"
        previous = None
        for key, message in ordered:
            if key not in seen:
                week = local_week(message["at"])
                if is_subagent and previous and is_long_wait(previous, message):
                    waits[week] += 1
                if not is_subagent and message["final"] and message["words"]:
                    answers[week].append(message["words"])
            seen.add(key)
            previous = message

    failed = collections.Counter(local_week(at) for at in failed_calls.values())
    print("| Week from | Killed by zsh | Subagents as `worker` | Subagent waits over 5 min | Median words |")
    print("| --- | --- | --- | --- | --- |")
    for index in range(weeks):
        week = (first + datetime.timedelta(days=7 * index)).isoformat()
        share = f"{workers[week] / subagents[week]:.0%} of {subagents[week]}" if subagents[week] else "none"
        words = round(statistics.median(answers[week])) if answers[week] else "none"
        print(f"| {week} | {failed[week]} | {share} | {waits[week]} | {words} |")
    print(f"\nTokens at the start of a new session, today: {start_tokens()}")


if __name__ == "__main__":
    main()
