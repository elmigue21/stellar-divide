# Stage 2: Aliens and Computer Opponent

**Goal:** camps of aliens guard the deposits, and one person can play a full match against computer players of any race.
**Spec:** `docs/superpowers/specs/2026-12-28-stellar-divide-design.md` (Aliens, Computer opponent). Same constraints as the stage 1 plan.

## Rules settled here

- Every deposit except the ones at the starts has a camp: 3 small and 1 large, and 4 small and 2 large in the middle of the map.
- Small: 120 health, 8 damage a second, light. Large: 500 health, 25 damage every 1.5 s, heavy. Both fight hand to hand and are hidden by fog like any unit.
- Aliens chase up to 14 m from their camp, then walk home. They cost nothing, so elves get nothing extra for deaths among the vines.
- The computer thinks once a second, using only `Sim.issue`, what its team can see, and what it remembers having seen. Deposits are on every player's map, so it searches for enemies at deposits it hasn't looked at lately.
- Build order, each step waiting for an army of the given size: refinery, melee barracks, ranged barracks (2), ground tower (4), second refinery (8), upgrades (10), heavy (12), third refinery (16), mechs (18), more barracks (20+). An air tower is added against orcs.
- Waves start at 12 population and grow by 6, up to 50. A wave that falls below a third goes home.
- Specialties: humans plant flags with the army; elves keep sprouts by the gathering point; dwarf golems anchor in a fight; orcs drop reinforcements onto a wave that is fighting.
- A player who disconnects is replaced by a computer, and everyone is told.

## Tasks

1. Aliens: data, camps from `MapGen`, `aliens.gd`, bounty, fog, screen.
2. `computer.gd`: economy, building, training, research.
3. Defence, camps and expansion, waves, specialties.
4. Lobby: add, set and remove computer players; takeover on disconnect.
5. Computer against computer for every pairing of races; bench with 8 computers; window test.
