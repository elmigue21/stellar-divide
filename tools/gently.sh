#!/bin/sh
# Runs a heavy command only when no other one is running and enough memory is free, at low priority:
#   sh tools/gently.sh sh tests/run.sh
# Every worktree shares the same queue, so builds, tests and renders take turns, first come first served.
lock=${GENTLY_LOCK:-/d/dev/.rts-busy}
queue=$lock-queue
need=${NEED_MB:-5000}
free_mb() { awk '/MemFree/ {print int($2 / 1024)}' /proc/meminfo; }
alive() { [ -n "$1" ] && kill -0 "$1" 2>/dev/null; }
mkdir -p "$queue"
ticket=$(date +%s%N).$$
: >"$queue/$ticket"
trap 'rm -f "$queue/$ticket"; [ "$(cat "$lock/pid" 2>/dev/null)" = $$ ] && rm -rf "$lock"' EXIT
trap 'exit 130' INT TERM
while :; do
	# Whoever is gone, after a crash for instance, loses their place.
	for other in $(ls "$queue"); do
		alive "${other##*.}" || rm -f "$queue/$other"
	done
	if [ "$(ls "$queue" | head -1)" = "$ticket" ] && [ "$(free_mb)" -ge "$need" ]; then
		if mkdir "$lock" 2>/dev/null; then
			echo $$ >"$lock/pid"
			break
		fi
		holder=$(cat "$lock/pid" 2>/dev/null)
		[ -z "$holder" ] && sleep 1 && holder=$(cat "$lock/pid" 2>/dev/null)
		if ! alive "$holder"; then
			rm -rf "$lock"
			continue
		fi
	fi
	sleep 2
done
rm -f "$queue/$ticket"
nice -n 10 "$@"
