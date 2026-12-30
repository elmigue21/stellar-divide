#!/bin/sh
# Plays every pairing of races, computer against computer, on two maps, 2 at a time (JOBS changes that). Needs $GODOT.
cd "$(dirname "$0")/.." || exit 1
for game in "human elf" "human dwarf" "human orc" "elf dwarf" "elf orc" "dwarf orc" "human human" "elf elf" "dwarf dwarf" "orc orc"; do
	echo "$game 1"
	echo "$game 2"
done | xargs -P "${JOBS:-2}" -I{} sh -c '"$GODOT" --headless --path . -s tests/computer_match.gd -- $1 2>&1 | grep -E " vs |ERROR|  at: "' _ {}
