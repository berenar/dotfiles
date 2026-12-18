#!/bin/bash
set -euo pipefail

readonly DOWNLOAD_TIMEOUT_SECONDS=600

if [[ $# -lt 1 || $# -gt 2 ]]; then
	echo "usage: loom-prepare.sh <work-dir> [downloaded-result.json]" >&2
	exit 2
fi

"$(dirname "$0")/loom-check.sh"

work_dir=$1
result_file="$work_dir/loom.json"
transcript_file="$work_dir/transcript.txt"
video_file="$work_dir/video.mp4"
partial_video_file="$video_file.part"

mkdir -p "$work_dir"
chmod 700 "$work_dir"
if [[ $# -eq 2 ]]; then
	mv "$2" "$result_file"
	chmod 600 "$result_file"
fi

[[ -f $result_file ]] || {
	echo "missing $result_file: run loom-fetch.js first" >&2
	exit 2
}

echo "title: $(jq -r '.title // "unknown"' "$result_file")"

transcript_text=$(jq -r '.transcript.text // empty' "$result_file")
if [[ -z $transcript_text ]]; then
	echo "transcript: none ($(jq -r '.transcript.error // "missing"' "$result_file"))"
else
	printf '%s\n' "$transcript_text" >"$transcript_file"
	echo "transcript: $transcript_file ($(wc -l <"$transcript_file" | tr -d ' ') lines, $(wc -w <"$transcript_file" | tr -d ' ') words)"
fi

video_url=$(jq -r '.video.url // empty' "$result_file")
if [[ $video_url != https://* ]]; then
	echo "video: none ($(jq -r '.video.error // "no https url"' "$result_file"))"
	exit 0
fi

rm -f "$video_file" "$partial_video_file"
if ! curl -sSf --proto '=https' --retry 2 --max-time "$DOWNLOAD_TIMEOUT_SECONDS" -o "$partial_video_file" "$video_url"; then
	rm -f "$partial_video_file"
	echo "video: download failed. The signed URL may have expired: run loom-fetch.js again." >&2
	exit 1
fi
mv "$partial_video_file" "$video_file"

duration=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$video_file")
echo "video: $video_file (${duration%.*}s)"
