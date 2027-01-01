class_name EntityView
extends Node3D
## What one thing looks like. Uses its model from assets/models if there is one, else simple shapes:
## shape shows its role, size its tier, colour its side.

const MODELS := "res://assets/models/%s.glb"
## A stand-in colour, unlike the crystals, until the aliens have models.
const ALIEN := Color(0.75, 0.3, 0.75)
const FALL_HEIGHT := 25.0
const DROP_HEIGHT := 60.0
const SPROUT_SECONDS := 0.8
## How much harder the wind blows on a flag than on what people wear.
const MAST_WIND := 11.0
## Metres a building jerks up when it is hauled on.
const HEAVE := 0.09
## Metres an Iron Golem sinks its feet in when it anchors.
const DUG_IN := 0.45
## The end of an arm from its shoulder, as shares of the height.
const HAND := Vector3(0.1, -0.24, 0.0)
## Metres an elven worker's beam reaches past its own edge.
const BEAM := 0.9
## How much further off a building's ground counts than the building itself, to whoever clicks.
const ON_GROUND := 1000.0

var height := 1.0
## How high above its place it flies.
var lift := 0.0
var radius := 0.5
var _body := Node3D.new()
var _race := ""
## What stands around a building site: scaffold, roots or landing mark.
var _site: Node3D
var _heave := 0.0
var _model: Node3D
## What it turns into and back: {tower, walker, def, weapon, size}, or empty.
var _pair := {}
var _uprooting: Uprooting
## Digs in where it stands, without turning into anything else.
var _anchors := false
var _sunk := 0.0
var _change := 0.0
## The roots that raise an elven building.
var _feeders: Array[MeshInstance3D] = []
static var _tube: CylinderMesh
static var _light: StandardMaterial3D
var _pod: Node3D
var _turret: Node3D
## Moves units that have a model. Everything else only turns and rocks.
var motion: UnitMotion
var _turret_rest := Vector3.ZERO
var _last_at := Vector2.INF
var _speed := 0.0
var _heading := 0.0
var _aim := 0.0
var _kick := 0.0
var _rock := Vector2.ZERO
var _felt := 0.0
var _death := -1.0
static var _ring_paints: Dictionary[Color, Material] = {}
static var _team_paints: Dictionary[String, StandardMaterial3D] = {}
var _ring: MeshInstance3D
var side := -1
## What it attacks with, from data/weapons.json.
var weapon := {}
## Where its neck is, from data/heads.json.
var head := []
## An attack that has been ordered but has not left the weapon yet.
var _pending := false
## Where the weapon ends: [part, spot on that part], and more for more barrels.
var _muzzles: Array[Array] = []
var _selected := false
var _hovered := false
var _ring_color := Color.WHITE
var _blink_left := 0.0
## The crystal a worker carries.
var _load: Node3D
var _winch: Node3D
## What an elven worker drinks crystals through: where it starts, and the light itself.
var _siphon: Node3D
## Cloth on something that stands, such as a flag.
var cloth: LooseParts
var _breeze := 0.0
var blazes: Array[Blaze] = []
var crackle: Crackle
## For buildings that train.
var workshop: Workshop
var _beam: MeshInstance3D


func _init() -> void:
	add_child(_body)


static func color_of(side: int) -> Color:
	return Color.from_hsv(fmod(0.6 + side * 0.381966, 1.0), 0.75, 0.9) if side >= 0 else Color(0.35, 0.8, 0.85)


static func make(def_id: StringName, defs: Defs, side: int, left := Defs.FULL) -> EntityView:
	var view := EntityView.new()
	var paint := material(color_of(side))
	var gray := material(Color(0.45, 0.47, 0.5))
	var def := defs.unit(def_id)
	if def.is_empty():
		def = defs.building(def_id)
	view._race = def.get("race", "")
	view.side = side
	view.weapon = defs.weapon(def_id)
	view.head = defs.head(def_id)
	var has_model := view._use_model(Defs.deposit_look(def_id, left), side, def)
	if has_model and (def.has("mobile") or def.has("tower")):
		var tower: StringName = def.get("tower", def_id)
		var walker: StringName = def.get("mobile", def_id)
		view._pair = {tower = tower, walker = walker, def = defs.unit(walker), weapon = defs.weapon(walker), size = int(defs.building(tower).size)}
	if has_model:
		view.workshop = Workshop.of(def_id, def, view._model)
		view.blazes.append_array(Blaze.on(def_id))
		if view.weapon.get("shot", "") == "flames":
			view.blazes.append(Blaze.pilot())
		if view.weapon.has("arcs"):
			view.crackle = Crackle.new()
			view._body.add_child(view.crackle)
	for blaze in view.blazes:
		view._body.add_child(blaze)
	view._anchors = view._pair.is_empty() and def.get("anchors", false)
	if def.has("class"):
		view.radius = Entity.radius_of(def)
		if not has_model and def.get("flies", false):
			view.wear(FlyerMotion.stand_in(def, paint, gray), def)
		elif not has_model:
			view._make_unit(def, paint, gray)
	elif def.has("size"):
		view.radius = def.size / 2.0
		if not has_model:
			view._make_building(def, paint, gray)
	elif def_id == &"human_rally_flag":
		view.radius = 0.3
		if not has_model:
			view.height = 3.0
			view._part(_cylinder(0.06, 0.06, 3.0), gray, Vector3(0, 1.5, 0))
			view._part(_box(Vector3(1.1, 0.7, 0.05)), paint, Vector3(0.6, 2.6, 0))
	elif def_id == Practice.DUMMY:
		view.radius = 0.5
		if not has_model:
			view._make_dummy()
	elif def_id == &"elf_lifebloom":
		view._race = "elf"
		view.radius = 0.3
		if not has_model:
			view.height = 1.0
			view._part(_cylinder(0.05, 0.12, 0.7), material(Color(0.2, 0.6, 0.25)), Vector3(0, 0.35, 0))
			view._part(_sphere(0.25), paint, Vector3(0, 0.8, 0))
	else:
		view.radius = 1.5
		if not has_model:
			view.height = 0.8
			if Defs.DEPOSITS.get(def_id, {}).get("holds") == "core":
				paint = material(Color("b06bff"))
			for i in 7:
				var spot := Vector2.from_angle(i * 2.4) * sqrt(i) * 0.5
				view._part(_cylinder(0.0, 0.35, 0.9), paint, Vector3(spot.x, 0.45, spot.y))
	view._ring = view._extra(_ring_mesh(view.radius + 0.15), material(Color.WHITE, true), Vector3(0, 0.06, 0))
	return view


static func material(color: Color, bright := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	if color.a < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if bright:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m


func set_selected(selected: bool) -> void:
	_selected = selected
	_show_ring()


## Own things get green rings, enemies red, everything else gold.
func set_ring_color(color: Color) -> void:
	_ring_color = color
	_show_ring()


func set_hovered(hovered: bool) -> void:
	_hovered = hovered
	_show_ring()


## Flashes the ring a few times to show an order was aimed at this.
func blink() -> void:
	_blink_left = 0.75


func _show_ring() -> void:
	var on := _selected or _hovered
	if _blink_left > 0.0:
		on = fmod(_blink_left, 0.25) > 0.1
	_ring.visible = on
	if on:
		var faint := _hovered and not _selected and _blink_left <= 0.0
		_ring.material_override = _ring_paint(Color(_ring_color, 0.55) if faint else _ring_color)


static func _ring_paint(color: Color) -> Material:
	if not _ring_paints.has(color):
		_ring_paints[color] = material(color, true)
	return _ring_paints[color]


## Puts a crystal on a worker's back, or takes it off.
func set_carrying(carrying: bool) -> void:
	if carrying and _load == null:
		_load = Node3D.new()
		var bed: Node3D = _body.find_child("Bed", true, false)
		(bed if bed != null else _body).add_child(_load)
		var glow := material(Color(0.45, 0.9, 1.0))
		glow.emission_enabled = true
		glow.emission = Color(0.2, 0.7, 1.0)
		for i in 3:
			var shard := _part(_cylinder(0.0, 0.13, 0.5 - i * 0.08), glow, Vector3(-0.12 * i, 0, 0.16 * (i - 1)), false, _load)
			shard.rotation.x = 0.35 * (i - 1)
		if bed == null:
			_load.position = Vector3(-radius * 0.9, height * 0.75, 0)
	if _load != null:
		_load.visible = carrying


## Shows how far along a building is. Each race puts them up its own way.
func set_progress(progress: float) -> void:
	if lift > 0.0 or motion is FlyerMotion:
		_body.position.y = lift
		_ring.position.y = maxf(0.06, lift)
		return
	var done := progress >= 1.0
	if _site != null:
		_site.visible = not done
	match _race:
		"elf":
			_body.scale = Vector3.ONE * lerpf(0.1, 1.0, progress)
			for i in _feeders.size():
				# They creep in one after another, feed the building, then sink back.
				_feeders[i].set_instance_shader_parameter("grown", smoothstep(0.02 * i, 0.12 + 0.02 * i, progress) * (1.0 - smoothstep(0.93, 1.0, progress)))
		"orc":
			_body.position.y = DROP_HEIGHT * (1.0 - progress)
		_:
			_body.position.y = -_sunk if done else -height * (1.0 - progress) + _heave * HEAVE
			_heave = 0.0


## Shows it getting up or digging in, for as long as that lasts. Gives how hard the ground shakes right now.
func set_change(changing: bool, anchored: bool, delta: float) -> float:
	if _anchors:
		var before := _change
		_change = minf(1.0, _change + delta / Fortress.CHANGE_SECONDS) if changing else 0.0
		_sunk = DUG_IN * (1.0 - Uprooting.lift(_change, anchored) if changing else float(anchored))
		return Uprooting.shock(before, _change, anchored)
	if _pair.is_empty():
		return 0.0
	if not changing:
		if _uprooting != null:
			_uprooting.queue_free()
			_uprooting = null
			_model.visible = true
		return 0.0
	if _uprooting == null:
		var slide := Vector3.ZERO
		if motion != null:
			# It digs in on the grid, so it steps there on the way.
			var here := Vector2(position.x, position.z)
			var spot := NavGrid.snapped_center(here, _pair.size) - here
			slide = Vector3(spot.x, 0, spot.y)
		_uprooting = Uprooting.new(_load_model(_pair.tower, side), _load_model(_pair.walker, side), _pair.def, _pair.weapon, motion == null, slide)
		add_child(_uprooting)
		_model.visible = false
	return _uprooting.step(delta, _heading)


## A new aircraft climbs from where it was built, `age` seconds ago.
func climb(age: float) -> void:
	lift = FlyerMotion.HEIGHT * smoothstep(0.0, FlyerMotion.CLIMB_SECONDS, age)
	motion.lift = lift


## How far along a line this building, deposit or beacon is hit, or INF. Its ground counts too, but only where nothing
## really stands in the way: that is as if it were ON_GROUND further off.
func struck(from: Vector3, way: Vector3) -> float:
	var middle := position + Vector3.UP * height / 2.0
	if Geometry3D.get_closest_point_to_segment_uncapped(middle, from, from + way).distance_to(middle) > radius * 1.6 + height / 2.0:
		return INF
	var nearest := INF
	for part: MeshInstance3D in (_model if _model != null else _body).find_children("*", "MeshInstance3D", true, false):
		var place := LooseParts.place_of(part)
		var back := place.affine_inverse()
		var hit := part.mesh.generate_triangle_mesh().intersect_ray(back * from, (back.basis * way).normalized())
		if not hit.is_empty():
			var at: Vector3 = place * hit.position
			if at.y > -0.1:  # What is still in the ground can't be seen.
				nearest = minf(nearest, from.distance_to(at))
	if nearest < INF:
		return nearest
	var wide := radius + 0.1
	var ground := AABB(position - Vector3(wide, 0.1, wide), Vector3(wide * 2.0, 0.1 + height * (0.6 if _site != null else 0.15), wide * 2.0))
	var edge: Variant = ground.intersects_ray(from, way)
	return from.distance_to(edge) + ON_GROUND if edge != null else INF


## Goes on from what stood here before it turned into this, facing the same way.
func take_over(from: EntityView) -> void:
	_heading = from._heading
	_aim = from._heading
	_felt = from._felt
	set_hovered(from._hovered)


## Its crew pulls: it comes up a little further with every heave and settles in between.
func heave(tension: float) -> void:
	_heave = maxf(_heave, tension)


## Where a rope from someone standing there is tied: high up on this building, or where it still
## goes down into the ground.
func knot(from: Vector3) -> Vector3:
	var side_on := (from - position).normalized() * radius * 0.6
	return position + Vector3(side_on.x, maxf(0.1, _body.position.y + height * 0.8), side_on.z)


## Where a spot on its model is in the world.
func on_model(spot: Vector3) -> Vector3:
	return transform * (_body.transform * (_model.transform * spot))


## Whether it hauls with a drum instead of its hands.
func has_winch() -> bool:
	return _winch != null


## Where its right hand is, or the drum its rope winds onto.
func hand() -> Vector3:
	if _winch != null:
		return _spot_on(_winch, Vector3.ZERO)
	var arm: Node3D = _body.find_child("ArmR", true, false)
	return chest() if arm == null else _spot_on(arm, HAND * height)


## Where a spot on one of its parts is in the world.
func _spot_on(part: Node3D, spot: Vector3) -> Vector3:
	while part != null and part != self:
		spot = part.transform * spot
		part = part.get_parent() as Node3D
	return transform * spot


## Where a spot on the weapon in its right hand is now, in the body's space. at is measured from the shoulder.
func _on_weapon(at: Array) -> Vector3:
	var spot := motion.in_hand(Vector3(at[0], at[1], at[2]))
	return _body.transform.affine_inverse() * (transform.affine_inverse() * _spot_on(find_child("ArmR", true, false), spot))


## Shows new troops arriving: orcs fall in pods, elves sprout.
func set_arrival(e: ClientState.Seen, now: float) -> void:
	var age := now - e.shown_at
	if e.airborne:
		if _pod == null:
			_pod = _make_pod(e.side)
		_pod.position.y = FALL_HEIGHT * maxf(0.0, 1.0 - age / Drops.FALL_SECONDS)
	elif _pod != null:
		_pod.queue_free()
		_pod = null
	_body.visible = _pod == null
	if motion is FlyerMotion:
		if e.fresh and lift < FlyerMotion.HEIGHT:
			climb(age)
	elif _race == "elf" and e.fresh and e.finished:
		_body.scale = Vector3.ONE * clampf(age / SPROUT_SECONDS, 0.1, 1.0)


## Moves everything along by one frame: turning, walking, fighting, working, being hit and dying.
func animate(delta: float, facing: float, working := false) -> void:
	var at := Vector2(position.x, position.z)
	var moved := at - _last_at if _last_at != Vector2.INF else Vector2.ZERO
	_last_at = at
	var speed := moved.length() / maxf(delta, 0.001)
	if speed > 25.0:
		speed = 0.0  # It has jumped, not walked.
	_speed = lerpf(_speed, speed, 1.0 - exp(-delta * 14.0))
	var before := _heading
	if motion != null:
		# With something on top that aims by itself, the rest of it faces where it is going.
		var to := moved.angle() if _turret != null and speed > 0.6 else facing
		_heading = lerp_angle(_heading, to, 1.0 - exp(-delta * lerpf(13.0, 5.0, motion.weight)))
		_aim = lerp_angle(_aim, facing, 1.0 - exp(-delta * 12.0))
		if not motion.dead:
			_body.rotation.y = -_heading
		motion.update(delta, _speed, wrapf(_heading - before, -PI, PI) / maxf(delta, 0.001), working, _heading - _aim)
		if _siphon != null:
			_drink()
		for blaze in blazes:
			if blaze.steady:
				blaze.sit(_body.transform.affine_inverse() * (transform.affine_inverse() * muzzle()), motion.gun_way())
			blaze.follow(delta, motion, position, motion.is_swinging())
		if crackle != null:
			crackle.follow(delta, _on_weapon(weapon.arcs[0]), _on_weapon(weapon.arcs[1]), motion.is_swinging(), motion.dead)
	else:
		_heading = lerp_angle(_heading, facing, 1.0 - exp(-delta * 12.0))
		_stand(delta)
		if workshop != null:
			workshop.update(delta, working and _death < 0.0)
		if cloth != null:
			_breeze += delta
			cloth.update(delta, _breeze, position.y, MAST_WIND)
	if _blink_left > 0.0:
		_blink_left -= delta
		_show_ring()


func beam_shows() -> bool:
	return _beam != null and _beam.visible


## Stretches its beam from its nose to the foot of whatever is in front of it.
func _drink() -> void:
	var strength := (motion as MachineMotion).draught()
	if _beam == null:
		_beam = _extra(tube(), _beam_paint(), Vector3.ZERO)
	_beam.visible = strength > 0.03
	if _beam.visible:
		var from := transform.affine_inverse() * _spot_on(_siphon, Vector3.ZERO)
		var to := Vector3(radius + BEAM, 0.3, 0).rotated(Vector3.UP, -_heading)
		_beam.transform = tube_between(from, from.lerp(to, minf(1.0, strength * 1.5)), 0.045 * strength)


static func _beam_paint() -> Material:
	if _light == null:
		_light = material(Color(0.35, 1.0, 0.5, 0.75), true)
		_light.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	return _light


## Things without legs: turrets turn and kick back, and anything struck rocks and settles.
func _stand(delta: float) -> void:
	if _death >= 0.0:
		_collapse(delta)
		return
	_kick = lerpf(_kick, 0.0, 1.0 - exp(-delta * 7.0))
	if _turret != null:
		_turret.rotation.y = -_heading
		_turret.position = _turret_rest + Vector3(-_kick, 0, 0).rotated(Vector3.UP, -_heading)
	if _rock != Vector2.ZERO:
		var left := minf(delta, 0.1)
		while left > 0.0:
			var dt := minf(left, 0.016)
			_rock.y += (-_rock.x * 130.0 - _rock.y * 5.0) * dt
			_rock.x += _rock.y * dt
			left -= dt
		if _rock.length() < 0.004:
			_rock = Vector2.ZERO
		_body.rotation.z = _rock.x
		_body.rotation.x = _rock.x * 0.4


## Buildings shudder, sag and go down in a rush.
func _collapse(delta: float) -> void:
	_death += delta
	var u := clampf((_death - 0.35) / 1.3, 0.0, 1.0)
	_body.position = Vector3(sin(_death * 55.0) * 0.07 * (1.0 - u), -height * 1.1 * u * u, cos(_death * 47.0) * 0.05 * (1.0 - u))
	_body.rotation.z = 0.16 * u * u
	_body.scale = Vector3(1.0 + 0.08 * u, 1.0 - 0.25 * u, 1.0 + 0.08 * u)


func attacked() -> void:
	if motion != null:
		motion.strike()
	else:
		_kick = 0.3
	_pending = true


## Whether its attack leaves the weapon right now. Something nobody sees moving doesn't wait for it.
func loose(moving: bool) -> bool:
	if not _pending or (moving and motion != null and not motion.lets_fly()):
		return false
	_pending = false
	return true


## A creature, not a machine.
func is_alive() -> bool:
	return _race in ["elf", "alien"]


func is_dying() -> bool:
	return _death >= 0.0


## Where its weapon ends, for one round after another: barrels take turns.
func muzzle(turn := 0) -> Vector3:
	if _muzzles.is_empty():
		_find_muzzles()
	if _muzzles.is_empty():
		return position + Vector3(radius + 0.4, height * 0.6 + lift, 0).rotated(Vector3.UP, -_heading)
	var end := _muzzles[turn % _muzzles.size()]
	return _spot_on(end[0], end[1])


## The middle of it, where shots should go.
func chest() -> Vector3:
	return position + Vector3.UP * (height * 0.55 + lift + (_pod.position.y if _pod != null else 0.0))


## Finds the foremost points of whatever holds the weapon: what is on top, else the arms, else the body.
## Weapons held another way say where in data/weapons.json: a part, or "back" for what grows on it.
func _find_muzzles() -> void:
	for spot: Node3D in find_children("Muzzle_*", "Node3D", true, false):
		_muzzles.append([spot, Vector3.ZERO] if not motion is FlyerMotion else [motion._body, _in_body(spot)])
	if not _muzzles.is_empty():
		return
	var from: String = weapon.get("from", "")
	if from == "back":
		var body := find_child("Body", true, false) as MeshInstance3D
		for spot in _tops(body):
			_muzzles.append([body, spot])
		return
	var holders: Array[Node] = [_turret]
	if from != "":
		holders = [find_child(from, true, false)]
	elif _turret == null:
		holders = [find_child("ArmR", true, false)]
		if weapon.get("both", false):
			holders.append(find_child("ArmL", true, false))
		if holders[0] == null:
			holders = [find_child("Body", true, false)]
	for part in holders:
		if part is MeshInstance3D:
			var barrel: Array = weapon.get("barrel", [1.0, 0.0, 0.0])
			for spot in _foremost(part, Vector3(barrel[0], barrel[1], barrel[2]).normalized()):
				_muzzles.append([part, spot])


## Where an empty of the model sits, as its body sees it at rest, so that it goes wherever the body goes.
func _in_body(spot: Node3D) -> Vector3:
	return motion._rest[motion._body].affine_inverse() * (spot.transform if spot.get_parent() == _model else spot.get_parent().transform * spot.transform).origin


## The highest points of a part: in the middle, on the left and on the right.
static func _tops(part: MeshInstance3D) -> Array[Vector3]:
	var box := part.mesh.get_aabb()
	var tops: Array[Vector3] = [Vector3.DOWN * INF, Vector3.DOWN * INF, Vector3.DOWN * INF]
	for i in part.mesh.get_surface_count():
		for p: Vector3 in part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
			var third := clampi(int((p.z - box.position.z) / box.size.z * 3.0), 0, 2)
			if p.y > tops[third].y:
				tops[third] = p
	return [tops[1], tops[0], tops[2]]


## The end of a part the way its barrel points, or both ends when there is one on each side.
static func _foremost(part: MeshInstance3D, way: Vector3) -> Array[Vector3]:
	var points := PackedVector3Array()
	for i in part.mesh.get_surface_count():
		points.append_array(part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX])
	# Big models have more points than it takes to find this out.
	var skip := maxi(1, points.size() / 5000)
	var front := -INF
	for i in range(0, points.size(), skip):
		front = maxf(front, points[i].dot(way))
	var slack := part.mesh.get_aabb().size.x * 0.06
	var sums: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var counts := [0, 0]
	for i in range(0, points.size(), skip):
		if points[i].dot(way) > front - slack:
			var right := int(points[i].z > 0.0)
			sums[right] += points[i]
			counts[right] += 1
	if counts[0] > 0 and counts[1] > 0:
		var left: Vector3 = sums[0] / counts[0]
		var right: Vector3 = sums[1] / counts[1]
		if right.z - left.z > 0.35 and mini(counts[0], counts[1]) * 4 > maxi(counts[0], counts[1]):
			return [left, right]
	return [(sums[0] + sums[1]) / maxi(1, counts[0] + counts[1])]


## Tells it how much of its health and shield is left, so that it can react to losing some.
func feel(left: float) -> void:
	if left < _felt - 0.002:
		hurt(clampf((_felt - left) * 4.0, 0.2, 1.0))
	_felt = left


func hurt(strength: float) -> void:
	if motion != null:
		motion.flinch(strength)
	elif radius < 1.0:
		_rock.y += 2.6 * maxf(0.5, strength)


func die() -> void:
	_ring.visible = false
	set_change(false, _sunk > 0.0, 0.0)
	if _load != null:
		_load.visible = false
	if motion != null:
		motion.die()
	_death = 0.0


func is_gone() -> bool:
	return motion.is_gone() if motion != null else _death > 1.7


## Front is +X, matching a facing of 0.
func _make_unit(def: Dictionary, paint: Material, gray: Material) -> void:
	var tier := maxi(1, int(String(def.role).get_slice("_", 1)))
	var size := 0.85 + 0.15 * tier
	match String(def.role).get_slice("_", 0):
		"worker":
			height = 0.8
			_part(_sphere(0.35), paint, Vector3(0, 0.4, 0))
			_part(_box(Vector3(0.3, 0.12, 0.12)), gray, Vector3(0.4, 0.4, 0))
		"melee":
			height = 1.3 * size
			_part(_box(Vector3(0.45, 1.2, 0.6) * size), paint, Vector3(0, 0.6 * size, 0))
			_part(_box(Vector3(0.7, 0.08, 0.1) * size), gray, Vector3(0.45, 0.7, 0.3) * size)
		"ranged":
			height = 1.3 * size
			_part(_cylinder(0.15 * size, 0.35 * size, 1.2 * size), paint, Vector3(0, 0.6 * size, 0))
			_part(_box(Vector3(0.9, 0.1, 0.1) * size), gray, Vector3(0.45, 0.8, 0) * size)
		"heavy":
			height = 1.6 * size
			_part(_box(Vector3(0.8, 1.2, 1.1) * size), paint, Vector3(0, 0.6 * size, 0))
			_part(_sphere(0.3 * size), gray, Vector3(0, 1.35 * size, 0))
			_part(_box(Vector3(0.8, 0.25, 0.25) * size), gray, Vector3(0.6, 0.7, 0) * size)
		"alien":
			height = 0.9 * tier
			_part(_sphere(0.42 * tier), material(ALIEN), Vector3(0, 0.45 * tier, 0))
			for z: float in [-0.25, 0.25]:
				_part(_cylinder(0.0, 0.1 * tier, 0.6 * tier), gray, Vector3(0.45, 0.6, z) * tier, true)
		"mech", "mobile":
			height = 3.0 * size
			for z: float in [-0.5, 0.5]:
				_part(_box(Vector3(0.45, 1.5, 0.4) * size), gray, Vector3(0, 0.75, z) * size)
				_part(_cylinder(0.14 * size, 0.14 * size, 1.5 * size), gray, Vector3(0.8, 2.1, z * 1.5) * size, true)
			_part(_box(Vector3(1.2, 1.1, 1.6) * size), paint, Vector3(0, 2.05, 0) * size)


## A straw man on a post, with a painted target.
func _make_dummy() -> void:
	height = 1.9
	var stand := Node3D.new()
	stand.rotation.y = -PI / 2  # The target faces the camera.
	_body.add_child(stand)
	var straw := _grain(Color("b98f45"), Color("4d3614"), Vector3(5.0, 1.2, 1.0))
	var wood := _grain(Color("8a5f3a"), Color("4a2f1c"), Vector3(1.0, 0.5, 1.0))
	var rope := _grain(Color("e0cfa0"), Color("8c7a4c"), Vector3(1.0, 12.0, 1.0))
	_part(_cylinder(0.07, 0.09, 1.7), wood, Vector3(0, 0.85, 0), false, stand)
	_part(_cylinder(0.42, 0.5, 0.12), wood, Vector3(0, 0.06, 0), false, stand)
	var chest := CapsuleMesh.new()
	chest.radius = 0.27
	chest.height = 0.85
	_part(chest, straw, Vector3(0, 1.05, 0), false, stand)
	var arm := CapsuleMesh.new()
	arm.radius = 0.1
	arm.height = 1.25
	_part(arm, straw, Vector3(0, 1.25, 0), false, stand).rotation.x = PI / 2
	_part(_sphere(0.2), straw, Vector3(0, 1.66, 0), false, stand)
	for y: float in [0.82, 1.42]:
		_part(_cylinder(0.24, 0.24, 0.07), rope, Vector3(0, y, 0), false, stand)
	for z: float in [-0.5, 0.5]:
		_part(_cylinder(0.115, 0.115, 0.06), rope, Vector3(0, 1.25, z), false, stand).rotation.x = PI / 2
	for side: float in [-1.0, 1.0]:
		for i in 3:
			var paint := _grain(Color("c8352c") if i % 2 == 0 else Color("efe6cf"), Color("6e1d18") if i % 2 == 0 else Color("b5a888"), Vector3.ONE)
			_part(_cylinder(0.2 - i * 0.065, 0.2 - i * 0.065, 0.03), paint, Vector3((0.27 + i * 0.012) * side, 1.08, 0), true, stand)


## A rough painted surface between two colours.
static func _grain(light: Color, dark: Color, stretch: Vector3) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	var picture := NoiseTexture2D.new()
	picture.seamless = true
	picture.width = 256
	picture.height = 256
	picture.noise = FastNoiseLite.new()
	picture.noise.frequency = 0.05
	picture.noise.fractal_octaves = 5
	picture.color_ramp = Gradient.new()
	picture.color_ramp.set_color(0, dark)
	picture.color_ramp.set_color(1, light)
	paint.albedo_texture = picture
	paint.uv1_scale = stretch
	paint.roughness = 0.95
	paint.normal_enabled = true
	var bumps := NoiseTexture2D.new()
	bumps.seamless = true
	bumps.width = 256
	bumps.height = 256
	bumps.noise = picture.noise
	bumps.as_normal_map = true
	bumps.bump_strength = 14.0
	paint.normal_texture = bumps
	return paint


func _make_building(def: Dictionary, paint: Material, gray: Material) -> void:
	var size := float(def.size)
	var base := 0.5 if String(def.role).ends_with("tower") else 1.4
	_part(_box(Vector3(size - 0.2, base, size - 0.2)), gray, Vector3(0, base / 2, 0))
	var top := Vector3(0, base, 0)
	height = base + 1.6
	match def.role:
		"town_hall":
			height = base + 4.0
			_part(_cylinder(0.9, 1.5, 4.0), paint, top + Vector3(0, 2.0, 0))
		"resource":
			_part(_cylinder(0.8, 0.8, 1.6), paint, top + Vector3(0, 0.8, 0))
			_part(_cylinder(0.2, 0.2, 2.6), gray, top + Vector3(1.0, 1.3, 1.0))
		"melee":
			_part(_box(Vector3(1.6, 1.6, 1.6)), paint, top + Vector3(0, 0.8, 0))
		"ranged":
			_part(_cylinder(0.0, 1.2, 1.8), paint, top + Vector3(0, 0.9, 0))
		"upgrade":
			_part(_sphere(1.1), paint, top + Vector3(0, 0.6, 0))
		"heavy":
			_part(_box(Vector3(2.4, 1.2, 1.4)), paint, top + Vector3(0, 0.6, 0))
			_part(_box(Vector3(1.2, 0.8, 1.0)), gray, top + Vector3(0, 1.6, 0))
		"mech":
			var roof := PrismMesh.new()
			roof.size = Vector3(3.4, 1.8, 3.4)
			_part(roof, paint, top + Vector3(0, 0.9, 0))
		"ground_tower":
			_part(_cylinder(0.6, 0.7, 1.4), paint, top + Vector3(0, 0.7, 0))
			_part(_cylinder(0.18, 0.18, 1.6), gray, top + Vector3(0.9, 1.0, 0), true)
		"air_tower":
			_part(_cylinder(0.6, 0.7, 1.0), paint, top + Vector3(0, 0.5, 0))
			for z: float in [-0.3, 0.3]:
				_part(_cylinder(0.12, 0.12, 1.5), gray, top + Vector3(0, 1.6, z))


## Adds what is seen around a building on its way up.
func add_site() -> void:
	_site = Node3D.new()
	add_child(_site)
	match _race:
		"elf":
			_add_feeders()
		"dwarf":
			pass  # Its workers bring the ropes.
		"orc":
			_part(_ring_mesh(radius), material(Color(1.0, 0.3, 0.1), true), Vector3(0, 0.06, 0), false, _site)
		_:
			_add_scaffold()


## Roots that come up out of the ground all around a site and climb into it.
func _add_feeders() -> void:
	for i in 9:
		var along := Vector3.RIGHT.rotated(Vector3.UP, (i + 0.35 * sin(i * 5.0)) * TAU / 9.0)
		var root := _part(tube(), root_paint(), Vector3.ZERO, false, _site)
		root.transform = tube_between(along * (radius + 2.2 + 0.7 * sin(i * 3.0)) + Vector3.DOWN * 0.15,
				along * radius * 0.45 + Vector3.UP * (0.5 + 0.3 * sin(i * 7.0)), 0.13 + 0.05 * sin(i * 2.0))
		root.extra_cull_margin = 2.0
		root.set_instance_shader_parameter("grown", 0.0)
		_feeders.append(root)


## A tube one unit long, with enough rings to bend.
static func tube() -> CylinderMesh:
	if _tube == null:
		_tube = CylinderMesh.new()
		_tube.top_radius = 1.0
		_tube.bottom_radius = 1.0
		_tube.height = 1.0
		_tube.radial_segments = 10
		_tube.rings = 90
	return _tube


## Stretches that tube from one point to another.
static func tube_between(from: Vector3, to: Vector3, thick: float) -> Transform3D:
	var ahead := from.direction_to(to)
	var side := ahead.cross(Vector3.UP).normalized()
	return Transform3D(Basis(side * thick, to - from, side.cross(ahead) * thick), (from + to) / 2.0)


static func root_paint() -> Material:
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://src/ui/root.gdshader")
	return paint


func _add_scaffold() -> void:
	var size := radius * 2.0
	var wood := material(Color(0.75, 0.6, 0.3))
	for x: float in [-radius, radius]:
		for z: float in [-radius, radius]:
			_part(_box(Vector3(0.12, height, 0.12)), wood, Vector3(x, height / 2, z), false, _site)
	for level: float in [0.5, 1.0]:
		for side: float in [-radius, radius]:
			_part(_box(Vector3(size, 0.1, 0.1)), wood, Vector3(0, height * level, side), false, _site)
			_part(_box(Vector3(0.1, 0.1, size)), wood, Vector3(side, height * level, 0), false, _site)


func _make_pod(side: int) -> Node3D:
	var pod := _load_model(&"orc_drop_pod", side)
	if pod != null:
		add_child(pod)
		return pod
	return _part(_cylinder(0.3, 0.6, 2.0), material(color_of(side)), Vector3.ZERO, false, self)


func _use_model(def_id: StringName, side: int, def: Dictionary) -> bool:
	var model := _load_model(def_id, side)
	if model == null:
		return false
	wear(model, def)
	return true


## Shows only these parts of a piece of wall.
func join(parts: Array[String]) -> void:
	if _model == null:
		return
	for part in _model.find_children("*", "Node3D", true, false):
		if part.name == &"Post" or String(part.name).begins_with("Side_"):
			part.visible = parts.has(String(part.name))


## Puts a model on and finds the parts that move.
func wear(model: Node3D, def: Dictionary) -> void:
	_body.add_child(model)
	_model = model
	height = 0.5
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var place := part.transform
		var above := part.get_parent()
		while above != model and above is Node3D:
			place = above.transform * place
			above = above.get_parent()
		height = maxf(height, (place * part.get_aabb()).end.y)
	_turret = model.find_child("Turret", true, false)
	if _turret != null:
		_turret_rest = _turret.position
	if def.has("class"):
		var kind: GDScript = FlyerMotion if def.get("flies", false) else VehicleMotion if VehicleMotion.suits(model) else MachineMotion if MachineMotion.suits(model) else UnitMotion
		motion = kind.new(model, def, height, get_instance_id(), weapon)
		motion.give_head(head)
		if motion is FlyerMotion:
			lift = FlyerMotion.HEIGHT
			_body.position.y = lift
			blazes.append_array(Blaze.jets(model, _race))
	elif model.find_child("Loose_*", true, false) != null:
		for part: MeshInstance3D in model.find_children("Loose_*", "MeshInstance3D", true, false):
			for i in part.mesh.get_surface_count():
				part.set_surface_override_material(i, UnitMotion._figure_paint(part.get_active_material(i)))
		cloth = LooseParts.new(model)
		_breeze = fmod(get_instance_id() * 1.618, 10.0)
	_winch = model.find_child("Winch", true, false)
	_siphon = model.find_child("Siphon", true, false)


## A model in its side's colour, or null if there is none yet.
static func _load_model(def_id: StringName, side: int) -> Node3D:
	var path := MODELS % def_id
	if not ResourceLoader.exists(path):
		return null
	var scene := load(path) as PackedScene
	if scene == null:
		return null
	var model: Node3D = scene.instantiate()
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var paint := part.mesh.surface_get_material(i)
			if paint != null and paint.resource_name == "Team":
				part.set_surface_override_material(i, team_paint(paint, def_id, side))
	return model


## A model's team material in its side's colour, shared by every unit of that kind.
static func team_paint(paint: StandardMaterial3D, def_id: StringName, side: int) -> StandardMaterial3D:
	# Plain ones look alike on every model, so those are shared to draw faster.
	var key := "%d %s" % [side, def_id if paint.albedo_texture != null else &""]
	if not _team_paints.has(key):
		_team_paints[key] = paint.duplicate()
		_team_paints[key].albedo_color = color_of(side)
	return _team_paints[key]


func _part(mesh: Mesh, paint: Material, at: Vector3, lying := false, parent: Node3D = null) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = paint
	node.position = at
	if lying:
		node.rotation.z = PI / 2
	(parent if parent != null else _body).add_child(node)
	return node


func _extra(mesh: Mesh, paint: Material, at: Vector3) -> MeshInstance3D:
	var node := _part(mesh, paint, at, false, self)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	return node


static func _box(size: Vector3) -> BoxMesh:
	var mesh := BoxMesh.new()
	mesh.size = size
	return mesh


static func _cylinder(top: float, bottom: float, tall: float) -> CylinderMesh:
	var mesh := CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = tall
	mesh.radial_segments = 16
	return mesh


static func _sphere(size: float) -> SphereMesh:
	var mesh := SphereMesh.new()
	mesh.radius = size
	mesh.height = size * 2
	mesh.radial_segments = 16
	mesh.rings = 8
	return mesh


static func _ring_mesh(size: float) -> TorusMesh:
	var mesh := TorusMesh.new()
	mesh.inner_radius = size
	mesh.outer_radius = size + 0.12
	return mesh
