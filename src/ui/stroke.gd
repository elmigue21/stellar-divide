class_name Stroke
extends RefCounted
## How an arm with a blade or a hammer moves. Every blow is an arc in one flat plane in front of the body, with the edge
## leading along it: from a guard, back over the shoulder, through the target, a little past it and back to the guard.
## The elbow opens as the weapon comes round. Ways are seen from the turned chest: x ahead, z to the side of the arm.

## Each has where the weapon points when drawn back and as it lands, how far it goes on after that, and how far the
## elbow is bent when drawn back, as it lands and after.
const CUTS := {
	"chop": [Vector3(-0.3, 0.92, 0.3), Vector3(0.93, -0.3, -0.05), 0.35, [1.5, 0.15, 0.5]],
	"slash": [Vector3(-0.25, 0.35, 0.9), Vector3(0.98, -0.05, -0.05), 0.45, [1.2, 0.1, 0.5]],
	"thrust": [Vector3(0.96, 0.14, 0.05), Vector3(0.99, -0.03, -0.08), 0.0, [1.75, 0.0, 0.7]],
}
## The same with something heavy: further back, further down and further round.
const HEAVES := {
	"chop": [Vector3(-0.62, 0.78, 0.12), Vector3(0.75, -0.66, 0.0), 0.12, [1.2, 0.05, 0.1]],
	"slash": [Vector3(-0.62, 0.12, 0.8), Vector3(0.9, -0.12, -0.35), 0.4, [0.7, 0.05, 0.3]],
	"thrust": [Vector3(0.96, 0.14, 0.05), Vector3(0.99, -0.03, -0.08), 0.0, [1.75, 0.0, 0.7]],
}
## Between blows the weapon stays up between its owner and the enemy.
const GUARD := Vector3(0.8, 0.55, -0.12)
const GUARD_BEND := 1.1

## Where the elbow is, measured from the shoulder, and which way is out along the arm there.
var elbow := Vector3.ZERO
var way := Vector3.DOWN
var soft := 0.05
## From the weapon's own shape: from the elbow to its tip, and the side its flat faces.
var _rest: Basis

static var _known := {}


## The right arm of a unit this high. tip is the business end of the weapon, for those whose other end is further away.
static func of(mesh: Mesh, height: float, tip := Vector3.ZERO) -> Stroke:
	if not _known.has(mesh):
		_known[mesh] = Stroke.new(mesh, height, tip)
	return _known[mesh]


func _init(mesh: Mesh, height: float, tip: Vector3) -> void:
	var points := PackedVector3Array()
	var known := tip != Vector3.ZERO
	for i in mesh.get_surface_count():
		points.append_array(mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX])
	for p in points:
		if not known and p.length_squared() > tip.length_squared():
			tip = p
	# An upper arm is about as long as this, and hangs down more than anything else does.
	var upper := height * 0.165
	var count := 0
	for p in points:
		if absf(p.length() - upper) < height * 0.025 and p.y < -upper * 0.6:
			elbow += p
			count += 1
	elbow = elbow / count if count > 0 else Vector3(0, -upper, 0)
	way = (elbow.normalized() + (tip - elbow).normalized() * 0.6).normalized()
	soft = height * 0.035
	var out := (tip - elbow).normalized()
	_rest = _frame(out, _flat(points, tip))


## The side a blade is thinnest across, the one that faces the body.
static func _flat(points: PackedVector3Array, tip: Vector3) -> Vector3:
	var end := PackedVector3Array()
	var middle := Vector3.ZERO
	for p in points:
		if p.distance_to(tip) < tip.length() * 0.3:
			end.append(p)
			middle += p
	middle /= end.size()
	var along := (tip - middle).normalized()
	var side := along.cross(Vector3.UP).normalized()
	var flat := side
	var least := INF
	for i in 24:
		var across := side.rotated(along, i * PI / 24.0)
		var thick := 0.0
		for p in end:
			thick += pow((p - middle).dot(across), 2)
		if thick < least:
			least = thick
			flat = across
	return -flat if flat.z > 0.0 else flat


static func _frame(out: Vector3, flat: Vector3) -> Basis:
	var side := flat.slide(out).normalized()
	return Basis(out, side, out.cross(side))


## Where the arm and its elbow are at a moment of a blow, as [Basis, bend]. at < 0 is between blows.
func pose(move: String, at: float, spans: Vector3, heavy: bool, both := false) -> Array:
	var cut: Array = (HEAVES if heavy else CUTS)[move]
	var from: Vector3 = cut[0].normalized()
	var to: Vector3 = cut[1].normalized()
	if both and move == "slash":
		from = from.slerp(to, 0.3)  # Two hands don't reach as far behind; the hips do the rest.
	var plane := from.cross(to).normalized() if move != "thrust" else Vector3.FORWARD
	var angle := from.angle_to(to)
	var guard := _frame(GUARD.normalized(), Vector3.FORWARD)
	var ready := _frame(from, plane)
	var bends: Array = cut[3]
	var turn := guard
	var bend := GUARD_BEND
	if at >= 0.0 and at < spans.x:
		var u := at / spans.x
		# Up quickly, then it hangs there and sinks back a little further.
		var up := (1.0 - pow(1.0 - minf(u / 0.75, 1.0), 2.0))
		turn = _between(guard, Basis(plane, -0.12 * smoothstep(0.6, 1.0, u)) * ready, up)
		bend = lerpf(GUARD_BEND, bends[0], up)
	elif at >= 0.0 and at < spans.x + spans.y:
		var u := (at - spans.x) / spans.y
		# The body leads and the weapon comes after, faster and faster.
		var through := pow(u, 2.4 if heavy else 1.8)
		turn = Basis(plane, lerpf(-0.12, angle, through)) * ready
		bend = lerpf(bends[0], bends[1], u)
	elif at >= 0.0 and at < spans.x + spans.y + spans.z:
		var u := (at - spans.x - spans.y) / spans.z
		# It goes on by its own weight, and a heavy one takes longer to lift again.
		var past := 1.0 - pow(1.0 - minf(u / 0.35, 1.0), 2.0)
		var back := smoothstep(0.45 if heavy else 0.25, 1.0, u)
		turn = _between(Basis(plane, angle + float(cut[2]) * past) * ready, guard, back)
		bend = lerpf(lerpf(bends[1], bends[2], past), GUARD_BEND, back)
	var fore := turn * _rest.transposed()
	return [fore * Basis(Vector3.BACK, -bend), bend]


static func _between(a: Basis, b: Basis, share: float) -> Basis:
	return Basis(a.get_rotation_quaternion().slerp(b.get_rotation_quaternion(), share))


## Where a spot beyond the elbow is once it is bent.
func bent(spot: Vector3, bend: float) -> Vector3:
	return elbow + Basis(Vector3.BACK, bend) * (spot - elbow)


## Bends the arm's mesh.
func show(arm: MeshInstance3D, bend: float) -> void:
	arm.set_instance_shader_parameter("bend", Vector4(bend, way.x, way.y, 5.0))
	arm.set_instance_shader_parameter("build", Vector4(elbow.x, elbow.y, elbow.z, soft))
