#!/bin/sh
# Runs a heavy command only when no other one is running and enough memory is free, at low priority:
#   sh tools/gently.sh sh tests/run.sh
# Every worktree shares the same lock, so builds, tests and renders take turns.
lock=/d/dev/.rts-busy
need=${NEED_MB:-5000}
free_mb() { awk '/MemFree/ {print int($2 / 1024)}' /proc/meminfo; }
while :; do
	if mkdir "$lock" 2>/dev/null; then
		echo $$ >"$lock/pid"
		[ "$(free_mb)" -ge "$need" ] && break
		rm -r "$lock"
	elif ! kill -0 "$(cat "$lock/pid" 2>/dev/null || echo $$)" 2>/dev/null; then
		# Whoever held it is gone, after a crash for instance.
		rm -r "$lock"
		continue
	fi
	sleep 3
done
trap 'rm -rf "$lock"' EXIT
trap 'exit 130' INT TERM
nice -n 10 "$@"
