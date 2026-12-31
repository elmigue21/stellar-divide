class_name ArmJoint
extends RefCounted
## Where an arm's elbow and hand are, read from its shape, measured from the shoulder.

const SLICES := 16

var elbow := Vector3.ZERO
var hand := Vector3.ZERO
## How far above and below the elbow the sleeve bends.
var soft := 0.05

static var _known := {}


static func of(mesh: Mesh) -> ArmJoint:
	if not _known.has(mesh):
		_known[mesh] = ArmJoint.new(mesh)
	return _known[mesh]


func _init(mesh: Mesh) -> void:
	var points := PackedVector3Array()
	var tip := Vector3.ZERO
	for i in mesh.get_surface_count():
		points.append_array(mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX])
	for p in points:
		if p.length_squared() > tip.length_squared():
			tip = p
	hand = tip * 0.88
	# The middle of the arm at each step from the shoulder to the hand.
	var way := tip.normalized()
	var sums := PackedVector3Array()
	var counts := PackedFloat32Array()
	sums.resize(SLICES)
	counts.resize(SLICES)
	for p in points:
		var k := floori(p.dot(way) / tip.length() * SLICES)
		if k >= 0 and k < SLICES:
			sums[k] += p
			counts[k] += 1.0
	# The elbow stands out furthest from the straight line, near the middle.
	elbow = tip * 0.48
	var out := -INF
	for k in range(int(SLICES * 0.32), int(SLICES * 0.66)):
		if counts[k] == 0.0:
			continue
		var middle := sums[k] / counts[k]
		var aside := (middle - way * middle.dot(way)).length() - 0.3 * absf(middle.dot(way) - tip.length() * 0.48)
		if aside > out:
			out = aside
			elbow = middle
	soft = tip.length() * 0.11


## The hand's place with the elbow bent.
func hand_at(bend: float) -> Vector3:
	return elbow + Basis(Vector3.BACK, bend) * (hand - elbow)


## How far to bend for the hand to be this far from the shoulder.
func bend_for(far: float) -> float:
	# Straightest first, then further and further.
	var fore := hand - elbow
	var straight := wrapf(atan2(elbow.y, elbow.x) - atan2(fore.y, fore.x), -PI, PI)
	var least := straight
	var most := straight + 2.6
	for i in 14:
		var middle := (least + most) * 0.5
		if hand_at(middle).length() > far:
			least = middle
		else:
			most = middle
	return (least + most) * 0.5
