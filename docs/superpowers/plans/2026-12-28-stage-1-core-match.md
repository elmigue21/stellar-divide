# Stage 1: Core Match (Humans) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A human-vs-human RTS match, hosted by one player and joined by others, with the full human roster, playable from lobby to victory.

**Architecture:** The host runs a graphics-free simulation 20 times a second. Everyone, including the host's own screen, sends orders to it and draws only the state it sends back. Rules numbers live in JSON.

**Tech Stack:** Godot latest stable 4.x (standard edition), typed GDScript, ENet. No addons.

**Spec:** `docs/superpowers/specs/2026-12-28-stellar-divide-design.md`

## Global Constraints

- `src/sim/` and `src/data/` use `RefCounted` classes only: no nodes, input or rendering.
- Presentation never reads or changes `Sim`. It reads `ClientState` and sends orders.
- Simulation: 20 steps per second (`Sim.DT = 0.05`). Position updates: 10 per second, unreliable, packets under 1,200 bytes.
- UDP port 7777. No player cap in code or lobby.
- All costs, times, health, damage, ranges and names come from the spec's tables, through JSON.
- Default Godot theme for UI; no invented styling. Simple shapes for models.
- Commit messages follow `type(scope): subject` with no AI attribution. Never push.
- Test command, called `TEST` below: `& $env:GODOT --headless --path D:\dev\rts -s tests/run.gd`. `$env:GODOT` is the Godot console executable. It passes when it prints `0 failed` and exits 0.

## Stage 1 boundaries

- No aliens or computer opponent (stage 2). Outer deposits are unguarded.
- Until stage 2, a player who disconnects is treated as having surrendered.
- A match that starts with only one team has no win check, so one person can try things alone.
- Air towers can be built but have nothing to shoot until orcs arrive.

## Rules settled by this plan

- Footprints in metres: town hall and mech factory 4x4, barracks, upgrade and resource buildings 3x3, towers 2x2. Flags block nothing.
- Sight: units and buildings 12 m, towers 14 m, flags 10 m.
- Melee range is 1 m edge to edge. Idle and attack-moving army units pick targets within `max(range + 3, 8)` m. Workers never auto-attack.
- Damage = base x (1 + 0.1 x weapon level) x 1.1 if near a flag x effect bonus x (1 - 0.1 x armor level) x 0.8 if tough.
- Shield is lost before health. After 5 s without damage it regrows 10% of its maximum per second.
- Construction sites start at 10% health and gain the rest with progress. Cost is paid at placement.
- Training queue holds 5. Cancelling training or research refunds 100%; cancelling construction refunds 75%.
- Flags have 100 health and appear instantly.
- Map side is `96 + 24 * (sides - 2)` m, minimum 96. Starts sit on a ring at 36% of that. Each start has a deposit 9 m away; one more deposit lies between each pair of neighbouring starts and one at the centre.

## Review Focus

1. Wrong IP, or port 7777 already in use: a clear message and a working menu, not a hang. (Task 9)
2. Malformed orders, or orders naming dead, enemy or unknown units: rejected without a crash. (Task 3)
3. Ordering units onto blocked ground, or building over standing units: units go to the nearest reachable cell, and are nudged off the footprint. (Tasks 2, 4)
4. A barracks walled in on all sides: the finished unit waits and appears when space opens. (Task 5)
5. A position update for a unit the client hasn't been told about, or has already lost: ignored. (Task 8)

## File Structure

| Path | Responsibility |
|---|---|
| `project.godot`, `.gitignore`, `README.md` | Project setup, how to run and test |
| `data/units.json`, `buildings.json`, `upgrades.json` | All numbers and names |
| `src/data/defs.gd` | Loads and validates the JSON |
| `src/sim/map_data.gd`, `map_gen.gd` | Map contents; generation from a seed |
| `src/sim/nav_grid.gd` | Blocked cells and paths |
| `src/sim/entity.gd`, `side.gd` | State of one thing; state of one player |
| `src/sim/sim.gd` | Owns state, runs systems in order |
| `src/sim/orders.gd` | Checks and applies orders |
| `src/sim/movement.gd`, `construction.gd`, `production.gd`, `combat.gd`, `vision.gd`, `victory.gd` | One rule system each |
| `src/net/snapshot.gd`, `client_state.gd`, `match_host.gd`, `session.gd` | Packing; what a client knows; host loop; connection and lobby |
| `src/ui/menu.tscn/.gd`, `lobby.tscn/.gd` | Start screens |
| `src/ui/match.tscn/.gd`, `camera_rig.gd`, `entity_view.gd`, `fog_view.gd`, `selection.gd`, `hud.gd`, `minimap.gd` | The match on screen |
| `tests/run.gd`, `tests/test_*.gd` | Test runner and tests |

---

### Task 1: Project, test runner and data

**Files:** Create `project.godot`, `.gitignore` (ignores `.godot/`), `README.md`, `data/*.json`, `src/data/defs.gd`, `tests/run.gd`, `tests/test_defs.gd`

**Interfaces — Produces:**
- `Defs.load_all() -> Defs`; `unit(id: StringName) -> Dictionary`; `building(id) -> Dictionary`; `upgrade(id) -> Dictionary`; `ids_for(race: StringName, kind: StringName) -> Array[StringName]`
- Unit keys: `name, race, role, class (light|heavy|mech|worker), cost, time, hp, damage, cooldown, range, speed, effect, targets (ground|air|both), from, needs, pop`
- Building keys: `name, race, role, cost, time, hp, size, needs, sight`, and `damage, cooldown, range, targets` for towers
- Upgrade keys: `name, race, cost, time, needs, effect, amount`
- IDs are race-prefixed snake case: `human_vanguard`, `human_command_nexus`, `human_worker`, `human_flag_radius`
- Test files extend `RefCounted`; the runner calls every `test_*` method with a `T` object offering `eq(actual, expected, msg)`, `ok(cond, msg)`, `near(a, b, tolerance, msg)`. It exits 1 on any failure.

- [ ] Ask the owner to approve installing Godot, then: `winget install --id GodotEngine.GodotEngine -e`. Set `$env:GODOT` and confirm `--version` prints 4.x stable. Pin that version in `README.md`.
- [ ] `git init` in `D:\dev\rts`.
- [ ] Write `tests/run.gd` and `test_defs.gd`:

```gdscript
func test_human_roster(t):
    var d := Defs.load_all()
    t.eq(d.ids_for(&"human", &"building").size(), 9, "buildings")
    t.eq(d.ids_for(&"human", &"unit").size(), 12, "11 army units + worker")
    t.eq(d.unit(&"human_vanguard").cost, 50, "cost")
    t.eq(d.unit(&"human_marksman").effect, "anti_armor", "effect")
    t.eq(d.building(&"human_skywatch_battery").targets, "air", "air tower")

func test_references_exist(t):  # every `from` and `needs` id resolves
```

- [ ] Run `TEST`; expect failures. Implement `Defs` and fill the JSON from the spec tables. Run `TEST`; expect `0 failed`.
- [ ] Commit: `feat(data): add project, test runner and human definitions`

### Task 2: Map and paths

**Files:** Create `src/sim/map_data.gd`, `map_gen.gd`, `nav_grid.gd`, `tests/test_map.gd`

**Interfaces — Produces:**
- `MapData`: `size: int`, `starts: Array[Vector2]`, `deposits: Array[Vector2]`, `blocked: Array[Vector2i]`
- `MapGen.generate(seed: int, sides: int) -> MapData`
- `NavGrid.new(map: MapData)`; `path(from: Vector2, to: Vector2) -> PackedVector2Array` (to the nearest reachable cell if blocked); `set_rect(cell: Vector2i, size: int, blocked: bool)`; `is_free(cell: Vector2i, size: int) -> bool`; `nearest_free(pos: Vector2) -> Vector2`

- [ ] Write failing tests:

```gdscript
func test_same_seed_same_map(t)            # equal starts, deposits, blocked
func test_counts(t):                       # for sides in [1, 2, 3, 8, 16]
    # starts == sides; every start has a deposit within 9.5 m
func test_starts_connected(t)              # 20 seeds, 8 sides: path between all neighbouring starts reaches its goal
func test_blocked_goal_goes_nearby(t)      # goal inside a 4x4 block: path ends within 4 m of it, on a free cell
```

- [ ] Run and see them fail. Implement with `AStarGrid2D`, 1 m cells, no corner cutting. If a map fails the connection check, remove obstacles along the straight line between the starts. Run `TEST`; `0 failed`.
- [ ] Commit: `feat(sim): add map generation and pathfinding`

### Task 3: Simulation core, orders and movement

**Files:** Create `src/sim/entity.gd`, `side.gd`, `sim.gd`, `orders.gd`, `movement.gd`, `tests/test_movement.gd`, `tests/test_orders.gd`

**Interfaces — Produces:**
- `Entity`: `id: int, side: int (-1 neutral), def_id: StringName, kind: Kind {UNIT, BUILDING, FLAG, DEPOSIT}, pos: Vector2, facing: float, hp: float, shield: float, finished: bool, progress: float, order: Dictionary, target_id: int, path: PackedVector2Array`
- `Side`: `id, team, race, name, minerals: float, upgrades: Dictionary, alive: bool`
- `Sim.new(defs: Defs, map: MapData, sides: Array[Side])`: creates starting forces: town hall, 4 workers, 300 minerals each
- `Sim`: `step()`, `issue(side_id: int, order: Dictionary) -> String` (empty when accepted, else the reason), `spawn(def_id, side, pos, finished := true) -> Entity`, `remove(id)`, `near(pos, radius) -> Array[Entity]`, `entities: Dictionary[int, Entity]`, `sides`, `tick`, `events: Array[Dictionary]`
- Order shape: `{type, units: Array[int], pos: Vector2, target: int, def: StringName}`; unused keys omitted. Types: `move, attack_move, attack, stop, build, join, cancel, train, rally, research, flag, surrender`

- [ ] Write failing tests:

```gdscript
func test_start_forces(t)              # 1 town hall, 4 workers, 300 minerals per side
func test_move_arrives(t)              # worker ordered 8 m away: within 0.5 m after 2.5 s
func test_group_does_not_stack(t)      # 20 units to one point: after 10 s no pair closer than 0.6 m
func test_rejects_bad_orders(t):       # each returns non-empty and changes nothing:
    # {}, unknown type, units not an Array, enemy unit id, dead id, pos NAN, pos off map
```

- [ ] Run and see them fail. Implement. Group moves share one path with a per-unit offset. Separation uses a spatial hash, which also backs `near`. `issue` validates types before use. Run `TEST`; `0 failed`.
- [ ] Commit: `feat(sim): add simulation core, orders and movement`

### Task 4: Economy and human construction

**Files:** Create `src/sim/construction.gd`, `tests/test_construction.gd`; modify `sim.gd`, `orders.gd`

**Interfaces — Produces:** `Construction.can_place(sim, side_id, def_id, pos) -> String`; `Entity.stock: float` on deposits (3,000)

- [ ] Write failing tests:

```gdscript
func test_build_time_scales(t)         # War Academy, 25 s: 1 worker 25 s, 3 workers 12.5 s, 6 workers same as 5 (8.33 s)
func test_pauses_without_workers(t)
func test_cost_requirements_placement(t) # too poor, missing need, overlap, off map, unseen ground: each a distinct reason
func test_refinery_needs_deposit(t)    # refused elsewhere, and on an occupied deposit
func test_income(t)                    # no refinery 1/s; one 6/s; two 12/s (10 x 1.1 + 1); bonus stops at 50%
func test_deposit_runs_out(t)          # stock ends at 0, income returns to 1/s
func test_conquer_bonus_drains_nothing_extra(t)
func test_cancel_refunds_75_percent(t)
func test_units_pushed_off_footprint(t)
func test_emergency_town_hall(t)       # no town hall, no workers: allowed at full price, builds at one-worker speed; refused if one exists
```

- [ ] Run and see them fail. Implement. Until Task 7 adds fog, `can_place` treats all ground as seen through `Sim.is_visible(side_id, pos) -> bool` returning true; the unseen-ground assertion is added in Task 7. Run `TEST`; `0 failed`.
- [ ] Commit: `feat(sim): add economy and human construction`

### Task 5: Training, upgrades and flags

**Files:** Create `src/sim/production.gd`, `tests/test_production.gd`; modify `sim.gd`, `orders.gd`

**Interfaces — Produces:** `Entity.queue: Array[Dictionary]` (`{def, left}`), `Entity.rally: Vector2`, `Entity.rally_flag: int`; `Side.population(sim) -> int`; `Sim.flag_bonus(entity: Entity) -> bool`

- [ ] Write failing tests:

```gdscript
func test_train_and_rally(t)           # Vanguard after 10 s, walks to rally point
func test_tier_needs_upgrade_building(t) # Breacher refused, allowed once the Research Complex is finished
func test_caps(t)                      # 60 army including queued; 12 workers, counted separately
func test_queue_limit_and_refund(t)    # sixth refused; cancel returns full cost
func test_walled_in_barracks_waits(t)  # no free cell: unit held, appears when one opens
func test_research(t)                  # one at a time; weapons II needs I; costs 150 and 250
func test_flags(t)                     # 50 minerals, max 5; infantry within 10 m +15% speed; mechs none; two flags don't stack; radius 15 m after upgrade
```

- [ ] Run and see them fail. Implement. Run `TEST`; `0 failed`.
- [ ] Commit: `feat(sim): add training, upgrades and rally flags`

### Task 6: Combat and speed check

**Files:** Create `src/sim/combat.gd`, `tests/test_combat.gd`, `tests/bench.gd`; modify `sim.gd`

**Interfaces — Produces:** `Combat.damage(sim, attacker: Entity, victim: Entity) -> float`; `Combat.hit(sim, attacker, victim)`; `Entity.slow_left: float`, `Entity.since_hit: float`

- [ ] Write failing tests:

```gdscript
func test_damage_formula(t)            # Vanguard on Juggernaut = 8.0; with weapons I, flag, armor I = 10 * 1.1 * 1.1 * 0.9 * 0.8
func test_effects(t)                   # anti_armor x1.5 on heavy and mech only; siege x2 on buildings only;
                                       # splash hits within 2 m; slow is 30% for 2 s and doesn't stack
func test_shield(t)                    # Breacher: 42 shield absorbs first; regrows 4.2/s after 5 s
func test_attack_move_engages_and_resumes(t)
func test_move_ignores_enemies(t)
func test_workers_do_not_auto_attack(t)
func test_no_friendly_fire(t)          # allied units inside splash are unharmed
func test_towers(t)                    # ground tower 25 per 1.5 s at 11 m; air tower never fires on ground units
func test_death_frees_ground(t)        # destroyed building's cells become walkable
```

- [ ] Run and see them fail. Implement. Each unit looks for a new target 4 times a second, staggered by id. Run `TEST`; `0 failed`.
- [ ] Write `tests/bench.gd`: 8 sides, 60 army units each, all attack-moving to the centre for 60 simulated seconds, deaths replaced to hold 480. It prints average and 95th percentile step time.
- [ ] Run `& $env:GODOT --headless --path D:\dev\rts -s tests/bench.gd`. Target: 95th percentile under 25 ms, half the 50 ms budget, leaving room for networking and drawing. If missed, profile and fix the worst loop. If still missed, stop and tell the owner before moving anything to native code.
- [ ] Commit: `feat(sim): add combat and benchmark`

### Task 7: Fog and victory

**Files:** Create `src/sim/vision.gd`, `victory.gd`, `tests/test_vision.gd`, `tests/test_victory.gd`; modify `sim.gd`, `construction.gd`

**Interfaces — Produces:** `Sim.is_visible(side_id, pos) -> bool` (real version), `Sim.is_explored(side_id, pos) -> bool`, `Sim.can_see(side_id, entity) -> bool`, `Vision.team_grid(team: int) -> PackedByteArray` (0 unexplored, 1 explored, 2 visible; 2 m cells, refreshed 5 times a second); `Sim.winner_team: int` (-1 while running)

- [ ] Write failing tests:

```gdscript
func test_visible_then_explored(t)     # a unit walks away: cell goes 2 to 1
func test_allies_share_sight(t)
func test_cannot_build_unseen(t)
func test_attack_unseen_target_rejected(t)
func test_defeat_when_buildings_gone(t) # sites and flags don't save a side; its units are removed
func test_last_team_wins(t)            # allies win together, including a defeated ally
func test_surrender(t)
func test_reveal_after_three_minutes(t) # no town hall for 180 s: can_see is true for its buildings; ends if rebuilt
func test_single_team_never_ends(t)
```

- [ ] Run and see them fail. Implement. Run `TEST`; `0 failed`.
- [ ] Commit: `feat(sim): add fog of war and victory rules`

### Task 8: State packing and client view

**Files:** Create `src/net/snapshot.gd`, `client_state.gd`, `match_host.gd`, `tests/test_snapshot.gd`

**Interfaces — Produces:**
- `Snapshot.encode(tick: int, entities: Array[Entity], map_size: int) -> Array[PackedByteArray]`; `decode(bytes, map_size) -> Dictionary`. Entry is 12 bytes: id u32, x u16, y u16, health u8, shield u8, facing u8, flags u8. Positions scale to map size. At most 95 entries per packet.
- `MatchHost.new(sim: Sim)`; `advance(delta: float)`; `submit(side_id, order) -> String`; signal `outgoing(side_id: int, channel: StringName, payload: Variant)` with channels `positions`, `event`, `own`, `fog`
- Events: `show {id, def, side, pos, finished}`, `hide {id}`, `died {id}`, `finished {id}`, `defeated {side}`, `ended {team}`, `rejected {reason}`
- `own`, 5 per second: minerals, population, upgrades, queues, construction progress, rally points. Sent only to that side.
- `ClientState`: `apply(channel, payload)`, `entities: Dictionary` of `{def, side, pos, prev_pos, hp, shield, facing, remembered}`, `own`, `fog`, `position_at(id, now: float) -> Vector2`

- [ ] Write failing tests:

```gdscript
func test_round_trip(t)                # position within 2 cm on a 240 m map, health within 1/255
func test_packet_size(t)               # 500 entities: every packet under 1200 bytes, none missing
func test_hidden_units_never_sent(t)   # two sides apart: no channel's payload to side 0 contains an enemy id
func test_show_hide(t)                 # unit enters and leaves sight; hidden buildings stay as remembered, units vanish
func test_remembered_building_destroyed_unseen(t) # stays until that ground is seen again, then hides
func test_unknown_and_late_ids_ignored(t)
func test_old_packets_ignored(t)       # lower tick after higher changes nothing
func test_own_state_private(t)
```

- [ ] Run and see them fail. Implement. `MatchHost.advance` runs at most 5 steps per call so a stall can't snowball. Run `TEST`; `0 failed`.
- [ ] Commit: `feat(net): add state packing and client view`

### Task 9: Hosting, joining and lobby

**Files:** Create `src/net/session.gd` (autoload `Session`), `src/ui/menu.tscn/.gd`, `lobby.tscn/.gd`, `tests/net_check.gd`

**Interfaces — Produces:** `Session.host(name: String) -> String`, `join(ip: String, name: String) -> String`, `leave()`, `set_choice(race: StringName, team: int)`, `start_match()`, `send_order(order: Dictionary)`; signals `lobby_changed(players: Array)`, `match_started(info: Dictionary)`, `failed(message: String)`, `session_ended(message: String)`; `state: ClientState`

- [ ] Implement `Session`. Orders, events and lobby use reliable calls; positions use unreliable. The side is always taken from the sender's network id, never from the message. The host's own orders and state go through the same functions locally. ENet gets its maximum client count.
- [ ] Handle each case with these messages:
  - Port taken: `Could not host: port 7777 is already in use.`
  - No answer within 8 s: `Could not reach that address.`
  - Version differs: `Version mismatch: host has X, you have Y.`
  - Match already running: `That match has already started.`
  - Host gone: `The host left, so the match has ended.`
- [ ] Build the menu (name, Host, IP, Join) and lobby (players, race, team, host-only Start). Only Humans can be chosen for now. The join area says: `To play over the internet, the host must forward UDP port 7777 or everyone must use a virtual network such as ZeroTier.`
- [ ] Write `tests/net_check.gd`. It hosts, launches a second headless Godot with `OS.create_process` that joins, and plays a scripted match: both train a Vanguard, then the client surrenders. It checks that both report the same winner, a wrong version is refused, a second host on 7777 fails with the message, a bad address fails within 10 s, and killing the client mid-match ends its side.
- [ ] Run `& $env:GODOT --headless --path D:\dev\rts -s tests/net_check.gd`; expect `0 failed`. Run `TEST` again.
- [ ] Commit: `feat(net): add hosting, joining and lobby`

### Task 10: The match on screen

**Files:** Create `src/ui/match.tscn/.gd`, `camera_rig.gd`, `entity_view.gd`, `fog_view.gd`, `selection.gd`, `hud.gd`, `minimap.gd`, `tests/test_selection.gd`

**Interfaces — Consumes:** `Session.state`, `Session.send_order`. **Produces:** `Selection.order_for_click(state: ClientState, selected: Array[int], target_id: int, pos: Vector2) -> Dictionary`

- [ ] Write failing tests for the "obvious order":

```gdscript
func test_right_click(t):
    # enemy -> attack; own unfinished site with workers selected -> join; ground -> move;
    # only a barracks selected -> rally; own flag with a barracks selected -> rally to flag
func test_box_prefers_units(t)         # box over units and buildings selects units only, own side only
func test_dead_units_leave_selection(t) # and leave control groups
```

- [ ] Run and see them fail; implement `selection.gd`; run `TEST`, `0 failed`.
- [ ] Build the camera and views: perspective camera at a fixed downward angle; arrows and screen edge pan, wheel zooms, both kept inside the map. Views draw 150 ms behind the newest state for smooth motion. Shape shows role, size shows tier, color shows side. Sites rise from the ground inside a scaffold as they progress. Fog darkens explored ground and blacks out unexplored ground.
- [ ] Build the controls and HUD: drag select, A, S, Ctrl+number and number, Escape cancels placement. HUD shows minerals, population, selected names and health, buttons for build, train, research, flag and surrender with cost and reason when unavailable, a training queue with cancel, a clickable minimap, rejection messages, and a win/lose panel that allows watching on or leaving.
- [ ] Play it: run a host and a client window side by side, and check each control and button above, plus building every human building, training every human unit, fog on both sides, and a match to victory. Save screenshots and fix what fails.
- [ ] Commit: `feat(ui): add playable match screen`

### Task 11: Stage check

**Files:** Modify `README.md`

- [ ] Run `TEST`, `net_check.gd` and `bench.gd`; write the real results in the hand-off message.
- [ ] README covers: install, run, host, join, test.
- [ ] Commit: `docs: add run and test instructions`
- [ ] Hand to the owner to play before planning stage 2.
