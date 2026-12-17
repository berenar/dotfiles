#!/usr/bin/env python3
import argparse
import json
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

MIN_HISTORY_DAYS = 21
COMMAND_PATTERN = re.compile(r"<command-name>/?([^<]+)</command-name>")


def read_json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def find_paths():
    custom_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    if custom_dir:
        config_dir = Path(custom_dir).expanduser()
        return config_dir, config_dir / ".claude.json"
    return Path.home() / ".claude", Path.home() / ".claude.json"


def parse_time(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def classify_tool(block):
    name = block.get("name", "")
    tool_input = block.get("input") or {}
    if name == "Skill":
        return "skills", tool_input.get("skill") or "unknown"
    if name in ("Agent", "Task"):
        return "agents", tool_input.get("subagent_type") or "default"
    if name.startswith("mcp__"):
        return "mcp", name.split("__")[1]
    return None


def find_uses(entry):
    message = entry.get("message")
    if not isinstance(message, dict):
        return
    content = message.get("content")
    if entry.get("type") == "user":
        blocks = content if isinstance(content, list) else [{"type": "text", "text": content}]
        for block in blocks:
            if not isinstance(block, dict) or block.get("type") != "text":
                continue
            for command in COMMAND_PATTERN.findall(block.get("text") or ""):
                yield f"{entry.get('uuid')}:{command}", "commands", command.strip()
        return
    if entry.get("type") != "assistant" or not isinstance(content, list):
        return
    for block in content:
        if isinstance(block, dict) and block.get("type") == "tool_use":
            use = classify_tool(block)
            if use:
                yield block.get("id"), *use


def scan_transcripts(projects_dir, since):
    uses = defaultdict(lambda: defaultdict(list))
    seen = set()
    oldest = None
    for path in projects_dir.rglob("*.jsonl"):
        try:
            with path.open(errors="replace") as lines:
                for line in lines:
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(entry, dict):
                        continue
                    time = parse_time(entry.get("timestamp"))
                    if not time:
                        continue
                    oldest = min(oldest or time, time)
                    if time < since:
                        continue
                    for use_id, kind, name in find_uses(entry):
                        if use_id in seen:
                            continue
                        seen.add(use_id)
                        uses[kind][name].append(time)
        except OSError:
            continue
    return uses, oldest


def print_uses(title, items):
    print(f"\n## {title}")
    if not items:
        print("none")
    for name, times in sorted(items.items(), key=lambda item: -len(item[1])):
        print(f"{len(times):6}  last {max(times):%Y-%m-%d}  {name}")


def print_lifetime(title, items):
    print(f"\n## {title}")
    if not items:
        print("not available")
    for name, usage in sorted(items.items(), key=lambda item: -item[1].get("usageCount", 0)):
        last = datetime.fromtimestamp(usage.get("lastUsedAt", 0) / 1000, timezone.utc)
        print(f"{usage.get('usageCount', 0):6}  last {last:%Y-%m-%d}  {name}")


def describe_server(server):
    if server.get("url"):
        return f"host {urlparse(server['url']).hostname}"
    command = Path(server.get("command", "unknown")).name
    if command not in ("npx", "uvx", "bunx", "pipx"):
        return f"command {command}"
    packages = [arg for arg in server.get("args", []) if re.fullmatch(r"@?[a-z][\w./-]*(@[\w.-]+)?", arg)]
    package = next((arg for arg in packages if arg != "run"), "unknown")
    return f"{command} {package}"


def print_servers(state):
    print("\n## MCP servers in .claude.json (claude.ai connectors and plugin servers are not listed here)")
    scopes = [("user", state)] + list(state.get("projects", {}).items())
    for scope, config in scopes:
        for name, server in (config.get("mcpServers") or {}).items():
            print(f"{name}  [{scope}]  {describe_server(server)}")
        disabled = config.get("disabledMcpServers") or []
        if disabled:
            print(f"disabled in {scope}: {', '.join(disabled)}")


def print_plugins(config_dir):
    enabled = read_json(config_dir / "settings.json").get("enabledPlugins", {})
    installed = read_json(config_dir / "plugins" / "installed_plugins.json").get("plugins", {})
    print("\n## Installed plugins (user settings only, a project can override them)")
    for name, installs in installed.items():
        if name in enabled:
            status = "enabled" if enabled[name] else "disabled"
        else:
            status = "not in user settings"
        copies = ", ".join(f"{copy.get('scope')} since {(copy.get('installedAt') or '?')[:10]}" for copy in installs)
        print(f"{name}  {status}  ({copies})")


def main():
    parser = argparse.ArgumentParser(description="Count Claude Code usage. Read-only, prints no secrets.")
    parser.add_argument("--days", type=int, default=90)
    days = parser.parse_args().days
    config_dir, state_path = find_paths()
    state = read_json(state_path)
    now = datetime.now(timezone.utc)
    uses, oldest = scan_transcripts(config_dir / "projects", now - timedelta(days=days))
    history_days = (now - oldest).days if oldest else 0
    print(f"Config: {config_dir}\nHistory: {history_days} days of transcripts, counting the last {days}")
    if history_days < MIN_HISTORY_DAYS:
        print(f"WARNING: less than {MIN_HISTORY_DAYS} days of history, too thin to call anything unused")
    print_uses("Skills loaded by Claude", uses["skills"])
    print_uses("Slash commands typed by the user", uses["commands"])
    print_uses("MCP servers", uses["mcp"])
    print_uses("Agents", uses["agents"])
    print_lifetime("Lifetime skill uses (.claude.json)", state.get("skillUsage", {}))
    print_lifetime("Lifetime plugin uses (.claude.json, can include hook runs)", state.get("pluginUsage", {}))
    print_servers(state)
    print_plugins(config_dir)


if __name__ == "__main__":
    main()
