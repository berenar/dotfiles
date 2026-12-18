#!/bin/bash
set -euo pipefail

readonly REQUIRED_TOOLS="jq curl ffmpeg ffprobe magick"

brew_package_for() {
	case $1 in
	ffprobe) echo ffmpeg ;;
	magick) echo imagemagick ;;
	*) echo "$1" ;;
	esac
}

missing_tools=""
missing_packages=""
for tool in $REQUIRED_TOOLS; do
	command -v "$tool" >/dev/null && continue
	missing_tools="$missing_tools $tool"
	package=$(brew_package_for "$tool")
	[[ " $missing_packages " == *" $package "* ]] || missing_packages="$missing_packages $package"
done

[[ -z $missing_tools ]] && exit 0

echo "watch-loom needs these missing tools:$missing_tools" >&2
echo "install them with: brew install$missing_packages" >&2
exit 2
