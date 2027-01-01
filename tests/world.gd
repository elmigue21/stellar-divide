class_name World
extends RefCounted
## Test helper: a small empty map with sides at known places.


static func make(sides := 2, teams: Array[int] = [], races: Array[StringName] = [], with_shelved := false) -> Sim:
	var map := MapData.new()
	map.size = 96
	var list: Array[Side] = []
	for i in sides:
		map.starts.append(Vector2(16 + 64 * (i % 2), 16 + 64 * (i / 2)))
		list.append(Side.make(i, teams[i] if i < teams.size() else i,
				races[i] if i < races.size() else &"human", "P%d" % i))
	return Sim.new(Defs.load_all(with_shelved), map, list)


static func run(sim: Sim, seconds: float) -> void:
	for i in roundi(seconds / Sim.DT):
		sim.step()


static func run_host(host: MatchHost, seconds: float) -> void:
	for i in roundi(seconds / Sim.DT):
		host.advance(Sim.DT)


static func of(sim: Sim, side: int, def_id: StringName) -> Array[Entity]:
	var found: Array[Entity] = []
	for e: Entity in sim.entities.values():
		if e.side == side and e.def_id == def_id:
			found.append(e)
	return found


static func ids(list: Array[Entity]) -> Array[int]:
	var out: Array[int] = []
	for e in list:
		out.append(e.id)
	return out
