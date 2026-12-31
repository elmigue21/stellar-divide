# Stellar Divide: first version design

Date: 2026-12-28. Status: approved by the owner on 2026-12-28.

Items marked **(call)** were filled in by the designer, not requested by the owner. Everything else comes from the owner's concept file or answers.

## Intent

A multiplayer RTS in the spirit of StarCraft and Warcraft, where four fantasy races turned sci-fi fight over a planet and its native aliens. What makes it special is that each race builds, spawns and fights by different rules.

The owner wants everything in the game early, in small form, and to improve each piece over time. The owner has not said what the game is ultimately for (friends, sale, learning), so nothing here depends on that.

## Goals

- All 4 races playable, each with 9 buildings, 11 army units, its own way of building, and its specialty.
- Multiplayer from the start: one player hosts, others join.
- A basic computer opponent, so one person can test alone.
- Aliens on the map that guard and drop resources.
- Units, buildings and upgrades defined as data, so they can be tuned or replaced without touching game logic.

## Non-goals for this version

- Final art, animation, sound, music or story.
- Flying units. Added since, together with Corepower, supply and more workers: see [two resources and air](2026-12-31-two-resources-and-air-design.md), which goes before this document wherever they differ.
- Heroes and leveling. Aliens are for resources.
- Campaign or planet-to-planet play.
- Accounts, matchmaking, dedicated servers, replays, saved games, reconnecting.
- Careful balance. Numbers here are starting points.
- Changing names. The owner said to leave them for now. Some are close to Warhammer 40,000 names and need a look before any public release.

## Anti-goals

- Four races that differ only in color.
- Multiplayer bolted on after a single-player build.
- Placeholder work that must be thrown away to improve it.

## Constraints

- Godot, latest stable 4.x standard edition, GDScript. Not found on the PC's command path; installing it needs the owner's OK.
- Windows desktop.
- 3D, angled RTS camera, simple shapes.
- No fixed limit on player count.
- UI uses Godot's default theme. No custom visual styling is invented; the owner supplies exact design values when the UI gets designed.

## Approaches considered

1. **A player hosts (picked by the owner).** One PC runs the match and others send orders. Quickest to playable and free to run. The host has less lag and could cheat, and the match ends if they leave.
2. **Lockstep.** Every PC runs the same simulation and exchanges only orders. Best for huge armies, but needs fully deterministic movement and is hard to debug.
3. **Dedicated server.** Fairest, but costs money and upkeep. The picked approach can move here later, since the simulation runs without graphics.

## Architecture

Four parts with one-way dependencies:

- **Data:** definitions of races, buildings, units and upgrades. No logic.
- **Simulation:** all rules. Plain script objects, no scene nodes, rendering or input. Runs only on the host, at 20 steps per second. Must run headless.
- **Network:** carries orders to the host and state to clients.
- **Presentation:** camera, models, selection, UI. Reads received state and sends orders. Never changes the simulation.

The host's own screen and the computer opponent use the same order path as remote players. A solo match is a hosted match with no remote players.

**Orders:** move, attack-move, attack target, stop, build, join construction, cancel, train, set rally point, research, use specialty. The host checks every order for ownership, cost, requirements and placement, and rejects invalid ones with a reason shown to that player.

**Movement (call):** the ground is flat with impassable obstacles. The simulation uses a 2D grid of 1 m cells with Godot's `AStarGrid2D`, plus simple steering so units don't stack. Buildings block cells. Units ordered as a group share a path where possible.

### Networking

- Godot's built-in ENet networking, UDP port 7777 **(call)**. Join by IP address.
- Joining over the internet needs port forwarding on the host's router or a virtual network such as ZeroTier. The join screen says so.
- Lobby and one-off events (spawn, death, construction, resources, research) are sent reliably. Positions and health are sent 10 times per second, unreliably, split into packets under 1,200 bytes. Clients smooth movement between updates.
- The host sends each player only what that player can see, so fog of war is enforced by the host.
- Game version is checked on joining; a mismatch is refused with a message.
- If a player disconnects, the computer opponent takes over their side **(call)**. If the host leaves, the match ends for everyone with a message.

### "No limit" on players

There is no player cap in the lobby or the code. The map generates a start position per player and grows with the count. The practical limit is the host's PC and upload speed. The tested target is 8 sides at full population, 480 army units **(call)**; larger matches are allowed but not promised to run smoothly.

## A match

1. The host creates a lobby. Each player picks a race and a team; the host can add computer players. Races may repeat.
2. Everyone starts with a town hall, 4 workers (orcs: none, see below) and 300 minerals **(call)**.
3. Gather, build, train and research.
4. A side is out when all its buildings are destroyed. The last team standing wins.

**Defeat rules (call):**

- Only finished, anchored buildings count. Flags, sprouts, construction sites, falling orc buildings and detached dwarf towers don't. A dwarf player can't detach their last counted building.
- A defeated side's units and leftovers are removed. Its player can keep watching.
- A side with no town hall, finished or on the way, can call a new one from its home planet to any visible spot. It needs no worker but costs the normal price.
- If a side has had no town hall for 3 minutes, its buildings are shown to everyone.
- Players can surrender.

**Teams (call):** allies share vision. There is no friendly fire. Flags and sprouts help allies; upgrades and minerals aren't shared.

**Map (call):** generated from a seed: start positions in a ring, one safe mineral deposit at each start, further deposits guarded by aliens, scattered obstacles. Every start must be reachable from every other.

**Fog of war:** unexplored, explored and visible.

**Controls:** left-click and drag to select, right-click for the obvious order, A for attack-move, S for stop, Ctrl+number to save a group, screen edge or arrow keys to pan, wheel to zoom, minimap to jump.

### Economy (call)

- One resource: minerals.
- The resource building is placed on a deposit and produces 5 minerals per second until the deposit's 3,000 run out. Workers also mine: right-click a deposit and they dig for 3 seconds, carry 5 minerals to the nearest town hall and go back for more. The first workers and newly trained ones start by themselves, move to another deposit within 25 m when theirs runs out, and return to mining after building. Mining and the resource building can share a deposit and drain it together; an enemy's resource building keeps others off. Orcs have no workers, so they get 3 more per second for free. Every side also gets 1 per second for free, even without a town hall and after deposits run out, so nobody gets stuck.
- Population cap of 60 army units per side. Workers are capped at 12 separately.

### Workers

The concept mentions workers but lists none in the armies. Humans, elves and dwarves each get one, trained at the town hall, simply called "Worker" **(call)**. Orcs have none, because their buildings fall from the sky.

### Aliens

One species in two sizes, small and large **(call)**. Camps guard deposits, attack anyone who comes close, and return home if led away. Killing one gives minerals to the killer's side at once: 25 for small, 75 for large. They don't respawn.

## Races

### How each race builds

| Race | Rule |
|---|---|
| Humans | Workers stay at the site. Each worker after the first adds 50% speed, up to 5 workers. Work pauses if all leave. |
| Elves | A worker places the building and is then free. Roots rise around the spot and grow it. The whole building has to stand on their roots, except a new Elderheart, which can go on any visible ground and spreads its own. |
| Dwarves | A worker anchors the spot and must stay. They stand back and haul the premade building out of the ground on ropes, in half the normal time, but it costs 20% more. |
| Orcs | No worker. The player picks a visible spot within 20 m of any orc unit or building. The building drops from the sky after half the normal time, dealing 50 damage to enemies it lands on, and arrives at 60% health. |

Damage or cancelling during construction works the same for all: destroyed means lost, cancelled refunds 75%. An orc drop can't be cancelled.

### How troops appear

- Humans and dwarves walk out of the building.
- Elves sprout from the ground beside it.
- Orcs fall from the sky beside it, taking 3 seconds.

### Racial traits (call)

The concept's planet-scale traits become small economy rules within a match:

| Race | Trait | Rule |
|---|---|---|
| Humans | Conquer | Each working refinery after the first adds 10% income, up to 50%. |
| Elves | Absorb | Any non-mech unit that dies on their roots gives the elves 20% of its cost. |
| Dwarves | Devour | Extractors work 25% faster (50% before the balance matches), so deposits run out sooner. |
| Orcs | Pillage | Destroying an enemy building gives 25% of its cost. |

### Specialties

Numbers are **(call)**.

- **Humans, Rally Beacon:** place a flag on any visible ground for 50 minerals, up to 5. Human infantry within 10 m move 15% faster and deal 10% more damage. Bonuses don't stack. Flags give vision, can be destroyed, and can be a barracks' rally point.
- **Elves, Lifebloom:** plant a sprout on their roots for 50 minerals, up to 10. It heals the 2 most injured friendly units within 8 m by 3 health per second. An upgrade makes it heal everyone in range.
- **Elves, Verdant Network:** the Elderheart, finished buildings and sprouts each spread roots over the ground around them, 0.4 m a second up to 12 m; an Elderheart spreads its own three times as fast. The starting Elderheart has all of its roots. Elves build and plant only on roots. Whatever doesn't stand on roots leading back to an Elderheart is cut off: it stops producing, healing and spreading, and its roots wither four times as fast as they grew, until it is reached again. Roots are cut by destroying what they grow from. Elves expand to far deposits by planting another Elderheart there or by chaining buildings and sprouts.
- **Dwarves, Fortress Protocol:** both towers can detach in 3 seconds and walk, taking normal orders, then anchor again in 3 seconds. Mobile towers deal 30% less damage, and each uses 3 population while detached, so it can't detach without room under the cap. An upgrade removes that penalty. The Iron Golem uses the same switch: anchored, it can't move but takes half damage.
- **Orcs, Death from Above:** choose up to 8 infantry within 15 m of a Warlord's Landing and any explored spot. They land there 3 seconds later. Costs 100 minerals with a 60-second wait between uses. Heavy infantry need an upgrade.

## Buildings

Same roles for all races; names from the concept. Numbers are **(call)**.

| Role | Humans | Elves | Dwarves | Orcs | Cost | Time | Health | Needs |
|---|---|---|---|---|---|---|---|---|
| Town hall | Command Nexus | Elderheart | Worldforge Citadel | Warlord's Landing | 400 | 60 s | 1500 | none |
| Resource | Extraction Refinery | Nectar Well | Deepcore Extractor | Scrap Harvester | 100 | 20 s | 500 | a deposit |
| Melee barracks | War Academy | Thorn Sanctuary | Runebound Hall | Bloodpit | 150 | 25 s | 800 | town hall |
| Ranged barracks | Ballistics Foundry | Spore Enclave | Thunderforge Arsenal | Ravager's Den | 150 | 25 s | 800 | town hall |
| Upgrade | Military Research Complex | Genesis Bloom | Grand Anvil | Warboss Foundry | 200 | 30 s | 700 | either barracks |
| Heavy barracks | Armored Operations Center | Briar Cathedral | Ironclad Bastion | Warcrusher Depot | 250 | 35 s | 1000 | upgrade building |
| Mech factory | Mechanized Assembly Plant | Colossus Grove | Titanforge | Scrapworks | 350 | 45 s | 1200 | heavy barracks |
| Ground tower | Bastion Turret | Thornspire | Stonebreaker Cannon | Skullbreaker Turret | 125 | 20 s | 600 | either barracks |
| Air tower | Skywatch Battery | Sporewatch | Stormhammer Battery | Skymauler Flak Tower | 125 | 20 s | 600 | either barracks |

The ground tower deals 25 damage every 1.5 s at 11 m.

**Air towers:** flying units come later, by the owner's decision. Until then, air towers are buildable by every race but only shoot orc troops falling from the sky, both paratroopers and newly trained ones, dealing 40 damage every second at 13 m (call). They don't shoot falling buildings. Every attack is marked as able to hit ground, air or both from stage 1, so flyers can be added without reworking combat (call).

**Upgrades:** weapons I and II, armor I and II (10% each), and one racial upgrade: humans' flags get 50% more radius, plus the elf, dwarf and orc ones above. Costs 150, or 250 for level II; 40 s each; one at a time per building.

## Units

Each unit takes its role's numbers **(call)** plus one effect from a shared list. The first unit in each barracks is available at once; the second and third need the upgrade building. Both mechs are available once the factory is up.

| Role | Cost | Time | Health | Damage | Every | Range | Speed |
|---|---|---|---|---|---|---|---|
| Worker | 50 | 10 s | 60 | 4 | 1.0 s | melee | 4 m/s |
| Melee 1 / 2 / 3 | 50 / 80 / 120 | 10 / 14 / 18 s | 100 / 140 / 220 | 10 / 15 / 20 | 1.0 s | melee | 4.5 / 4.5 / 3.5 |
| Ranged 1 / 2 / 3 | 60 / 90 / 130 | 11 / 15 / 19 s | 70 / 80 / 100 | 8 / 16 / 18 | 1.0 / 1.6 / 1.6 s | 7 / 10 / 8 m | 4 / 4 / 3.5 |
| Heavy 1 / 2 / 3 | 150 / 170 / 190 | 22 / 24 / 26 s | 320 / 280 / 300 | 18 / 28 / 24 | 1.5 s | melee, or 7 m if ranged | 3 |
| Mech 1 / 2 | 350 / 350 | 40 s | 800 / 1000 | 50 / 35 | 2.0 s | melee, or 9 m if ranged | 2.5 |

Race adjustment: humans none; elves 10% faster, same health; dwarves about 10% more health, 10% slower; orcs 10% cheaper, 10% less health. Heavies and mechs that fight hand to hand have a good deal more health than those that shoot. The exact numbers are in `data/units.json`, set by computer matches (see the two-resources design).

**Effects:** *shield* (extra 30% health that regrows out of combat), *splash* (hits within 2 m), *slow* (30% for 2 s), *root* (can't move for 1.5 s, at most once every 6 s per target), *poison* (3 per second for 4 s), *anti-armor* (50% more to heavies and mechs), *siege* (100% more to buildings), *tough* (takes 20% less damage), *fast* (25% faster), *frenzy* (attacks 30% faster below half health).

| Role | Humans | Elves | Dwarves | Orcs |
|---|---|---|---|---|
| Melee 1 | Vanguard: none | Thornling: fast | Ironguard: shield | Gretchin Raider: half cost, half health |
| Melee 2 | Breacher: shield | Sylvan Stalker: fast | Rune Berserker: frenzy | Gorefang: frenzy |
| Melee 3 | Juggernaut: tough | Briar Guardian: tough | Mountainbreaker: tough | Warbrute: tough |
| Ranged 1 | Rifleman: none | Sporeling: poison | Thunderer: anti-armor | Scrapshot: none |
| Ranged 2 | Marksman: anti-armor | Vineweaver: slow | Longshot: anti-armor | Boomshoota: splash |
| Ranged 3 | Suppressor: slow | Bloomcaster: splash | Bombardier: splash | Deadeye: anti-armor |
| Heavy 1 | Aegis: melee, shield | Rootbound: melee, root | Bulwark: melee, shield | Crusher: melee, siege |
| Heavy 2 | Demolisher: ranged, siege | Ironbark: melee, tough | Siegebreaker: ranged, siege | Bombardier: ranged, siege |
| Heavy 3 | Incinerator: ranged, splash | Carnivora: melee, frenzy | Runewarden: melee, shield | Dreadnought: ranged, slow |
| Mech 1 | Atlas: ranged, splash | Treant Colossus: melee, splash | Behemoth: ranged, siege | Stomper: melee, splash |
| Mech 2 | Paladin: melee, shield | Spore Titan: ranged, splash | Iron Golem: melee, can anchor | Dreadmaw: ranged, splash |

Dwarves and orcs both have a Bombardier. They keep the shared display name but have separate internal identifiers.

## Computer opponent (call)

One difficulty. It runs on the host and sends ordinary orders. It follows a fixed build order, keeps training, clears nearby alien camps, expands to a second deposit, defends its base, and attacks in growing waves. It uses its race's specialty in one simple way. It obeys fog of war and gets no bonus resources.

## Placeholder look

Each race has a team-colored set of basic shapes. Role is readable from shape and size, and the name shows on selection. Construction and spawning must look different per race even with basic shapes: scaffold rising, vine growing in, building pulled up, building falling.

## Build order

This is too big to build in one go. Each stage ends playable, over the network, and gets its own plan.

1. **Core match, humans only:** camera, selection, movement, fog, economy, human buildings and units, combat, win condition, lobby, host and join.
2. **Aliens and computer opponent.**
3. **Elves**, with vine network and sprouts.
4. **Dwarves**, with mobile towers.
5. **Orcs**, with drops and paratroopers.
6. **Scale and polish pass:** 8-side test, map growth, tuning.

## How we know it works

- Automated headless tests for the simulation: costs, requirements, combat effects, each race's build rule and specialty, winning, and rejection of invalid orders.
- An automated test that starts a host and a client on one PC and checks they agree on the result.
- A check that players are never sent units hidden by fog.
- A computer-versus-computer match for each race pairing that reaches a winner.
- A test at 8 sides and 480 units on the owner's PC, holding 20 simulation steps per second. A rough version runs in stage 1, before the rest is built on top. If GDScript is too slow, the heaviest calculations move to native code and the target stays (call).
- Hands-on play of each stage by the owner.

## Left to the builder

File layout, class design, packet format, exact map generation, steering details, AI timings, and placeholder shapes. Any number above may be adjusted in testing.
