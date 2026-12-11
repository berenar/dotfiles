#!/usr/bin/env bash
set -euo pipefail

readonly RESTORE_MESSAGE='Delegate mode was on before the compaction, so it is still on. Load the delegate-down skill again now and keep its tiers for every request. Start your next reply with the line "delegate mode: on".'

transcript_path=$(jq -r '.transcript_path // empty')
if [ ! -f "$transcript_path" ]; then
  exit 0
fi

last_mode_change=$(jq -R -r '
  fromjson? |
  if .type == "assistant" then
    .message.content[]? |
    select(.type == "tool_use" and .name == "Skill" and ((.input.skill // "") | test("delegate-down$"))) |
    "on"
  elif .type == "user" and .isMeta != true and .isCompactSummary != true and (.message.content | type) == "string" then
    .message.content |
    if test("<command-name>/delegate-down</command-name>") then "on"
    elif test("stop delegating|do it yourself|delegate off"; "i") then "off"
    else empty end
  else empty end
' "$transcript_path" | tail -1)

if [ "$last_mode_change" != "on" ]; then
  exit 0
fi

jq -n --arg context "$RESTORE_MESSAGE" \
  '{hookSpecificOutput: {hookEventName: "SessionStart", additionalContext: $context}}'
