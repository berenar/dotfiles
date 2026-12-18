#!/bin/bash
set -euo pipefail

readonly SCENE_THRESHOLD=0.2
readonly SCENE_SETTLE_SECONDS=1
readonly MIN_GAP_SECONDS=3
readonly MAX_GAP_SECONDS=20
readonly DEFAULT_MAX_FRAMES=24
readonly FRAMES_PER_SHEET=4
readonly SHEET_TILE_WIDTH=772

usage() {
	cat >&2 <<'EOF'
usage:
  loom-frames.sh <work-dir> [--at TIMES] [--max N]   overview: cues + scene changes + gap fillers, as 2x2 sheets
  loom-frames.sh <work-dir> --only-at TIMES          single full-size frames at these times
TIMES is a comma-separated list of ss, mm:ss or h:mm:ss. Cues from --at are always kept, on top of --max.
EOF
	exit 2
}

[[ $# -lt 1 ]] && usage
"$(dirname "$0")/loom-check.sh"

work_dir=$1
shift
video_file="$work_dir/video.mp4"
frames_dir="$work_dir/frames"
sheets_dir="$work_dir/sheets"
cue_list=""
only_list=""
max_frames=$DEFAULT_MAX_FRAMES

while [[ $# -gt 0 ]]; do
	[[ $# -ge 2 ]] || usage
	case $1 in
	--at) cue_list=$2 ;;
	--only-at) only_list=$2 ;;
	--max) max_frames=$2 ;;
	*) usage ;;
	esac
	shift 2
done

[[ $max_frames =~ ^[0-9]+$ ]] || usage
[[ -n $cue_list && -n $only_list ]] && usage

if [[ ! -f $video_file ]]; then
	video_error=$(jq -r '.video.error // empty' "$work_dir/loom.json" 2>/dev/null || true)
	if [[ -n $video_error ]]; then
		echo "this Loom has no video ($video_error): use the transcript only" >&2
	else
		echo "missing $video_file: run loom-prepare.sh first" >&2
	fi
	exit 2
fi
mkdir -p "$frames_dir"

duration=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$video_file")
duration_seconds=${duration%.*}
if [[ ! $duration_seconds =~ ^[0-9]+$ || $duration_seconds -lt 1 ]]; then
	echo "video is shorter than 1s or unreadable: $video_file" >&2
	exit 2
fi

to_seconds() {
	local value=$1
	if [[ $value =~ ^[0-9]+$ ]]; then
		echo $((10#$value))
		return
	fi
	if [[ $value =~ ^([0-9]+):([0-5]?[0-9])$ ]]; then
		echo $((10#${BASH_REMATCH[1]} * 60 + 10#${BASH_REMATCH[2]}))
		return
	fi
	if [[ $value =~ ^([0-9]+):([0-5][0-9]):([0-5][0-9])$ ]]; then
		echo $((10#${BASH_REMATCH[1]} * 3600 + 10#${BASH_REMATCH[2]} * 60 + 10#${BASH_REMATCH[3]}))
		return
	fi
	echo "bad timestamp '$value': use ss, mm:ss or h:mm:ss" >&2
	return 1
}

parse_timestamps() {
	local list=$1
	local timestamp
	local second
	[[ -z $list ]] && return
	IFS=',' read -ra timestamps <<<"$list"
	for timestamp in "${timestamps[@]}"; do
		second=$(to_seconds "$timestamp") || return 1
		if [[ $second -ge $duration_seconds ]]; then
			echo "timestamp '$timestamp' is past the end of the video (${duration_seconds}s)" >&2
			return 1
		fi
		echo "$second"
	done
}

format_timestamp() {
	local second=$1
	printf "%02d:%02d" $((second / 60)) $((second % 60))
}

frame_path() {
	local second=$1
	printf "%s/t%02d-%02d.jpg" "$frames_dir" $((second / 60)) $((second % 60))
}

extract_frame() {
	local second=$1
	local path
	path=$(frame_path "$second")
	[[ -f $path ]] || ffmpeg -nostdin -loglevel error -y -ss "$second" -i "$video_file" -frames:v 1 -vf "scale='min(1280,iw)':-2" -q:v 3 "$path"
	echo "$path"
}

list_scene_changes() {
	ffmpeg -nostdin -i "$video_file" -an -vf "scale=320:-2,select='gt(scene,$SCENE_THRESHOLD)',showinfo" -f null - 2>&1 |
		sed -n 's/.*pts_time:\([0-9.]*\).*/\1/p' |
		awk -v settle="$SCENE_SETTLE_SECONDS" '{ printf "%d scene\n", $1 + settle }'
}

drop_close_candidates() {
	awk -v min_gap="$MIN_GAP_SECONDS" -v duration="$duration_seconds" '
		$1 < 0 || $1 >= duration { next }
		{ second[++count] = $1; kind[count] = $2; if ($2 == "cue") cue_seconds[++cues] = $1 }
		function near_cue(value,   i) {
			for (i = 1; i <= cues; i++) if (value - cue_seconds[i] < min_gap && cue_seconds[i] - value < min_gap) return 1
			return 0
		}
		END {
			last = -min_gap
			last_cue = -1
			for (i = 1; i <= count; i++) {
				if (kind[i] == "cue") { if (second[i] != last_cue) print second[i], "cue"; last_cue = second[i]; continue }
				if (near_cue(second[i]) || second[i] - last < min_gap) continue
				print second[i], kind[i]
				last = second[i]
			}
		}
	'
}

add_gap_fillers() {
	awk -v max_gap="$MAX_GAP_SECONDS" -v duration="$duration_seconds" '
		{ for (t = previous + max_gap; t < $1 - max_gap / 2; t += max_gap) print t, "filler"; print; previous = $1 }
		END { for (t = previous + max_gap; t < duration - max_gap / 2; t += max_gap) print t, "filler" }
	'
}

apply_frame_cap() {
	awk -v max="$max_frames" '
		function keep_evenly(position, total, kept) {
			if (kept <= 0) return 0
			if (kept >= total) return 1
			return int(position * kept / total) > int((position - 1) * kept / total)
		}
		{ second[NR] = $1; kind[NR] = $2; total[$2]++ }
		END {
			budget = max - total["cue"]
			if (budget < 0) budget = 0
			kept["scene"] = (total["scene"] < budget) ? total["scene"] : budget
			kept["filler"] = budget - kept["scene"]
			for (i = 1; i <= NR; i++) {
				if (kind[i] == "cue") { print second[i]; continue }
				seen[kind[i]]++
				if (keep_evenly(seen[kind[i]], total[kind[i]], kept[kind[i]])) print second[i]
			}
		}
	'
}

build_sheets() {
	local seconds=("$@")
	local font
	font=$(fc-match -f '%{file}' sans 2>/dev/null || true)
	[[ -f $font ]] || font=/System/Library/Fonts/Helvetica.ttc
	rm -rf "$sheets_dir"
	mkdir -p "$sheets_dir"
	local sheet_number=0
	local start
	for ((start = 0; start < ${#seconds[@]}; start += FRAMES_PER_SHEET)); do
		sheet_number=$((sheet_number + 1))
		local group=("${seconds[@]:start:FRAMES_PER_SHEET}")
		local paths=()
		local labels=""
		local second
		for second in "${group[@]}"; do
			paths+=("$(frame_path "$second")")
			labels="$labels $(format_timestamp "$second")"
		done
		local sheet
		sheet=$(printf "%s/sheet-%02d.jpg" "$sheets_dir" "$sheet_number")
		magick montage -label '%t' "${paths[@]}" -tile 2x2 -geometry "${SHEET_TILE_WIDTH}x+6+6" -font "$font" -pointsize 22 -quality 80 "$sheet"
		echo "$sheet:$labels"
	done
}

if [[ -n $only_list ]]; then
	only_seconds=$(parse_timestamps "$only_list")
	while read -r second; do
		extract_frame "$second"
	done <<<"$only_seconds"
	exit 0
fi

cue_seconds=$(parse_timestamps "$cue_list")

selected_seconds=$({
	echo "0 cue"
	[[ -n $cue_seconds ]] && sed 's/$/ cue/' <<<"$cue_seconds"
	list_scene_changes
} | sort -n -k1,1 | drop_close_candidates | add_gap_fillers | apply_frame_cap)

frame_seconds=()
while read -r second; do
	extract_frame "$second" >/dev/null
	frame_seconds+=("$second")
done <<<"$selected_seconds"

echo "frames: ${#frame_seconds[@]} in $frames_dir"
build_sheets "${frame_seconds[@]}"
