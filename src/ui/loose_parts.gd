class_name LooseParts
extends RefCounted
## Swings capes, beards, tabards, leaves and aerials: every Loose_<Kind>_<n> node of a model.
## Each is two links of a pendulum hung on whatever carries it, pulled by its weight, by the air and
## by being dragged along, so it trails, overshoots and settles.

const GRAVITY := 9.8
## Springs back, metres a second squared of drag for each metre a second of wind, damping.
const KINDS := {
	"Cape": [0.0, 2.6, 2.2],
	"Tabard": [0.0, 1.6, 2.6],
	"Loincloth": [0.0, 1.6, 2.6],
	"Beard": [32.0, 0.9, 5.0],
	"Hair": [8.0, 1.2, 3.0],
	"Leaf": [16.0, 1.4, 2.6],
	"Antenna": [330.0, 1.0, 2.4],
	"Banner": [4.0, 2.4, 2.0],
	"Chain": [0.0, 0.3, 1.0],
	"Plume": [20.0, 2.0, 2.8],
}
const COMMON := [6.0, 1.5, 2.5]
const JOLT := 30.0
## The most it may turn, in radians, and how far cloth lifts off a body before its weight brings it back.
const FURTHEST := 2.2
const LIFTED := 1.35


class Part:
	var node: Node3D
	var rest := Transform3D.IDENTITY
	## From where it is attached to its free end, at rest.
	var hang := Vector3.DOWN
	## Away from the body, or nothing for things that stand clear of it.
	var outwards := Vector3.ZERO
	var long := 0.4
	var stiff := 0.0
	var drag := 1.0
	var damp := 2.0
	## How far something shoves it outwards, in radians.
	var pushed := 0.0
	## The furthest it lifts off the body.
	var lifted := LIFTED
	## How far each half has turned, and how fast it is turning.
	var turn: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var pace: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var was_at := Vector3.INF
	var speed := Vector3.ZERO
	var jerk := Vector3.ZERO

	func turned(link: int) -> Vector3:
		return turn[link]

	func tip(link: int) -> Vector3:
		return _swung(turn[link])

	func _swung(by: Vector3) -> Vector3:
		return hang if by.length() < 0.0001 else hang.rotated(by.normalized(), by.length())

	## `pull` is everything that acts on it for each kilo, as seen by the part itself.
	func step(pull: Vector3, dt: float) -> void:
		for link in 2:
			# At rest its weight is already in the shape it was made in.
			var twist := (_swung(turn[link]).cross(pull) - hang.cross(Vector3.DOWN * GRAVITY)) * 1.5 / long
			if link == 0:
				twist -= turn[0] * stiff
			else:
				# The lower half hangs on the upper one and follows it late.
				twist = twist * 0.35 + (turn[0] - turn[1]) * (stiff + 12.0) - turn[1] * stiff * 0.2
			pace[link] = (pace[link] + twist * dt) / (1.0 + damp * dt)
			# It swings but never spins around its own length.
			pace[link] = pace[link].slide(hang)
			turn[link] = (turn[link] + pace[link] * dt).slide(hang)
			if turn[link].length() > FURTHEST:
				turn[link] = turn[link].limit_length(FURTHEST)
				pace[link] *= 0.5
		if outwards != Vector3.ZERO:
			_keep_out()

	func _keep_out() -> void:
		var out := hang.cross(outwards).normalized()
		for link in 2:
			var least := maxf(-0.05, pushed)
			var short := least - turn[link].dot(out)
			if short > 0.0:
				turn[link] += out * short
				var inwards := pace[link].dot(out)
				if inwards < 0.0:
					# Cloth slaps against the body and hardly bounces.
					pace[link] -= out * inwards * 1.15
			var over := turn[link].dot(out) - lifted
			if over > 0.0:
				turn[link] -= out * over
				pace[link] -= out * maxf(0.0, pace[link].dot(out))

	## Lies on the ground instead of hanging through it. `ground` is how high that is.
	func land(place: Transform3D, ground: float) -> void:
		var basis := place.basis.orthonormalized()
		for link in 2:
			var length := long * (0.5 if link == 0 else 1.0)
			var least := minf(0.0, (ground - place.origin.y) / length)
			var way := basis * tip(link)
			if way.y >= least:
				continue
			var level := (way * Vector3(1, 0, 1)).normalized()
			if level == Vector3.ZERO:
				level = basis.x
			var to := basis.inverse() * (level * sqrt(1.0 - least * least) + Vector3.UP * least)
			var axis := hang.cross(to)
			if axis.length() > 0.001:
				turn[link] = axis.normalized() * hang.angle_to(to)
				pace[link] *= 0.5


var parts: Array[Part] = []


func _init(model: Node3D) -> void:
	for node: MeshInstance3D in model.find_children("Loose_*", "MeshInstance3D", true, false):
		var part := Part.new()
		part.node = node
		part.rest = node.transform
		var kind := String(node.name).get_slice("_", 1)
		var nature: Array = KINDS.get(kind, COMMON)
		part.stiff = nature[0]
		part.drag = nature[1]
		part.damp = nature[2]
		var end := _free_end(node.mesh)
		part.long = maxf(0.08, end.length())
		part.hang = end / part.long
		if kind != "Antenna" and kind != "Plume" and kind != "Banner":
			var out := node.position * Vector3(1, 0, 1)
			part.outwards = Vector3(signf(out.x), 0, 0) if absf(out.x) >= absf(out.z) and out.x != 0.0 else out.normalized()
		node.extra_cull_margin = part.long
		parts.append(part)
		_show(part)


static func _free_end(mesh: Mesh) -> Vector3:
	var sum := Vector3.ZERO
	var count := 0
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		if arrays[Mesh.ARRAY_TEX_UV2] == null:
			continue
		var along: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2]
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for j in points.size():
			if along[j].y > 0.85:
				sum += points[j]
				count += 1
	return sum / count if count > 0 else Vector3.DOWN * mesh.get_aabb().size.y


## `ground` is how high the ground is under whoever wears them. High up on a mast the wind is stronger than 1.
func update(delta: float, age: float, ground := 0.0, wind_force := 1.0) -> void:
	if delta <= 0.0:
		return
	for part in parts:
		var place := place_of(part.node)
		if part.was_at == Vector3.INF or part.was_at.distance_to(place.origin) > 25.0 * delta + 0.5:
			part.was_at = place.origin  # New, or it has jumped.
			part.speed = Vector3.ZERO
		var speed := (place.origin - part.was_at) / delta
		part.was_at = place.origin
		# Positions come in small uneven steps, so what they say about jolts is smoothed.
		var jerk := ((speed - part.speed) / delta).limit_length(JOLT)
		part.speed = speed
		part.jerk = part.jerk.lerp(jerk, 1.0 - exp(-delta * 25.0))
		var wind := Vector3(sin(age * 0.8) + 0.5 * sin(age * 2.3), 0, cos(age * 0.63)) * 0.12 * wind_force
		var pull := Vector3.DOWN * GRAVITY - part.jerk + (wind - speed) * part.drag
		var seen := place.basis.orthonormalized().inverse() * pull
		# On someone lying face up it would balance on its hinge, so there it flops over sooner.
		part.lifted = lerpf(LIFTED, 0.7, clampf((place.basis * part.outwards).y, 0.0, 1.0))
		var left := minf(delta, 0.1)
		while left > 0.0:
			var dt := minf(left, 0.008)
			part.step(seen, dt)
			left -= dt
		part.land(place, ground)
		_show(part)


static func _show(part: Part) -> void:
	var node := part.node as MeshInstance3D
	var flutter := minf(0.02, part.speed.length() * 0.004) * minf(1.0, part.drag * 0.4) * part.long if part.stiff < 5.0 else 0.0
	node.set_instance_shader_parameter("bend", Vector4(part.turn[0].x, part.turn[0].y, part.turn[0].z, 3.0))
	node.set_instance_shader_parameter("build", Vector4(part.turn[1].x, part.turn[1].y, part.turn[1].z, flutter))


## Where something is, also before it is in the scene.
static func place_of(node: Node3D) -> Transform3D:
	var place := node.transform
	var above := node.get_parent() as Node3D
	while above != null:
		place = above.transform * place
		above = above.get_parent() as Node3D
	return place
