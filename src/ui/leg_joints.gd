class_name LegJoints
extends RefCounted
## Where a leg's knee and ankle are, read from its shape, measured from the hip.

const SLICES := 24

var knee := Vector2.ZERO
var ankle := Vector2.ZERO
## From the ankle to the ball of the foot and to the heel, both positive.
var ball := 0.1
var heel := 0.05
var thigh := 0.25
var shin := 0.25
## How far above and below the knee the skin bends: thick legs need more room.
var soft := 0.05

static var _known := {}


static func of(mesh: Mesh) -> LegJoints:
	if not _known.has(mesh):
		_known[mesh] = LegJoints.new(mesh)
	return _known[mesh]


func _init(mesh: Mesh) -> void:
	var box := mesh.get_aabb()
	var low := box.position.y
	# Middle and depth of the leg at each height, from the hip down.
	var sums := PackedFloat32Array()
	var weights := PackedFloat32Array()
	var least := PackedFloat32Array()
	var most := PackedFloat32Array()
	for list: PackedFloat32Array in [sums, weights, least, most]:
		list.resize(SLICES)
	least.fill(INF)
	most.fill(-INF)
	for i in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(i)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		for j in corners.size():
			var a := points[corners[j]]
			var b := points[corners[j + 1 if j % 3 < 2 else j - 2]]
			var top := maxf(a.y, b.y) / low * SLICES - 0.5
			var bottom := minf(a.y, b.y) / low * SLICES - 0.5
			for k in range(maxi(0, ceili(top)), mini(SLICES - 1, floori(bottom)) + 1):
				var x := lerpf(a.x, b.x, inverse_lerp(a.y, b.y, (k + 0.5) / SLICES * low))
				# Long edges stand for more of the skin than the many short ones of a buckle.
				var share := a.distance_to(b)
				sums[k] += x * share
				weights[k] += share
				least[k] = minf(least[k], x)
				most[k] = maxf(most[k], x)
	var middles := PackedVector2Array()
	for k in SLICES:
		middles.append(Vector2(sums[k] / weights[k] if weights[k] > 0.0 else 0.0, (k + 0.5) / SLICES * low))
	# The ankle is the slimmest place above the foot.
	var slim := INF
	for k in range(int(SLICES * 0.74), int(SLICES * 0.9)):
		if weights[k] > 0.0 and most[k] - least[k] < slim:
			slim = most[k] - least[k]
			ankle = middles[k]
	if slim == INF:
		ankle = Vector2(0, low * 0.86)
	# The knee is where the leg stands out furthest in front of the line from hip to ankle.
	var out := -INF
	for k in range(int(SLICES * 0.3), int(SLICES * 0.6)):
		if weights[k] <= 0.0:
			continue
		var ahead := middles[k].x - ankle.x * middles[k].y / ankle.y - 0.15 * absf(middles[k].y - ankle.y * 0.52)
		if ahead > out:
			out = ahead
			knee = middles[k]
			soft = clampf((most[k] - least[k]) * 0.38, -low * 0.1, -low * 0.24)
	if out == -INF:
		knee = Vector2(0, low * 0.5)
	thigh = knee.length()
	shin = knee.distance_to(ankle)
	ball = maxf(-low * 0.08, (box.end.x - ankle.x) * 0.7 if most[SLICES - 1] == -INF else (most[SLICES - 1] - ankle.x) * 0.7)
	heel = maxf(-low * 0.04, 0.0 if least[SLICES - 1] == INF else ankle.x - least[SLICES - 1])
