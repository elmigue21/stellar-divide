#!/bin/sh
# Refreshes Godot's class list, then runs each test file in its own process, 2 at a time (JOBS changes that).
# Arguments pick test files, e.g. `sh tests/run.sh test_map.gd`. Needs $GODOT.
cd "$(dirname "$0")/.." || exit 1
"$GODOT" --headless --path . --import >/dev/null 2>&1
logs=$(mktemp -d)
[ $# -gt 0 ] || set -- $(cd tests && ls test_*.gd)
printf '%s\n' "$@" | xargs -P "${JOBS:-2}" -I{} sh -c \
	'"$GODOT" --headless --path . -s tests/run.gd -- "$2" >"$1/$2.log" 2>&1; echo $? >"$1/$2.exit"' _ "$logs" {}
bad=0
for file in "$@"; do
	if [ "$(cat "$logs/$file.exit")" != 0 ]; then
		bad=$((bad + 1))
		grep -E "^FAIL|ERROR|   at: [A-Z]" "$logs/$file.log" | sort | uniq -c | head -25
	fi
	echo "$file: $(grep ' passed, ' "$logs/$file.log" || echo 'did not finish')"
done
rm -r "$logs"
echo "$bad failed files"
[ "$bad" = 0 ]
