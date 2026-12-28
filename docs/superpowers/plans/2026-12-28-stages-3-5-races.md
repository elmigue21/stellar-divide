# Stages 3-5: Elves, Dwarves, Orcs

**Goal:** all four races playable against each other, each with its own way of building and its specialty.
**Spec:** `docs/superpowers/specs/2026-12-28-stellar-divide-design.md`. Same constraints as the stage 1 plan.
**Order:** the owner asked for the races before stage 2 (aliens and computer opponent).

## Rules settled here

- Race adjustments, the dwarves' 20% higher building costs, and the halved dwarf and orc building times are written into the JSON, so buttons show true numbers.
- The network counts centre to centre: something can be placed within 12 m of a connected Elderheart, finished building or sprout. Towers cut off from the network still shoot.
- An elf building starts growing once the worker reaches the spot; then the worker is free.
- Absorb pays for deaths in combat, own units included, not for surrender or cancelling.
- Poison and roots don't stack; a new hit restarts poison.
- Extra dwarf workers don't speed up building.
- Walking towers move at 2.5 m/s. Detaching and anchoring stop the tower from acting for 3 s. Anchoring needs a free 2x2 spot within 2 m.
- A falling orc building doesn't block the ground until it lands. If something was built there meanwhile, it is refunded in full.
- Falling troops can be hit by anything that can hit air, so ranged infantry as well as air towers.
- Death from Above takes the first 8 suitable infantry selected. The 60 s wait is per player.

## Tasks

1. Data for three races; effects poison, root, frenzy, fast.
2. Elves: `network.gd`, planting, sprouts, absorb.
3. Dwarves: anchored building, faster extractors, detach and anchor, Iron Golem.
4. Orcs: `drops.gd`, falling buildings and troops, pillage, paratroopers.
5. Lobby race choice, buttons, race visuals, window test with every race.

Each task: failing tests, code, whole suite green, commit.
