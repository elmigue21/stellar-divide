#!/bin/sh
# Runs a heavy command only when no other one is running and enough memory is free, at low priority:
#   sh tools/gently.sh sh tests/run.sh
# It keeps to the processor's 8 low-power cores and rests between jobs, because this laptop resets when it is
# worked hard. Expect a build to take several times longer than flat out.
# Every worktree shares the same queue, so builds, tests and renders take turns, first come first served.
lock=${GENTLY_LOCK:-/d/dev/.rts-busy}
queue=$lock-queue
need=${NEED_MB:-5000}
cores=${GENTLY_CORES:-0xFF000}
rest=${GENTLY_REST:-30}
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
# Whatever starts from here on inherits the cores this shell may use.
powershell.exe -NoProfile -Command "(Get-Process -Id $(cat /proc/$$/winpid)).ProcessorAffinity = $cores" </dev/null ||
	echo "gently: could not limit the cores" >&2
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 NUMBA_NUM_THREADS=8 JOBS="${JOBS:-1}"
nice -n 15 "$@"
result=$?
# The next in line waits until the machine has cooled down a little.
[ -z "$(ls "$queue")" ] || sleep "$rest"
exit $result
