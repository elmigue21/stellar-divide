extends RefCounted
## Clicking on things: the whole figure counts and near is good enough, but what is right under the mouse comes first.

## A soldier: feet, head, half its width, all on the screen.
const SOLDIER := {id = 1, feet = Vector2(400, 330), head = Vector2(400, 270), half = 12.0, unit = true}
const HALL := {id = 2, feet = Vector2(500, 330), head = Vector2(500, 230), half = 80.0, unit = false, hit = 30.0}
## The way the game's camera looks.
var _way := Vector3.FORWARD.rotated(Vector3.RIGHT, deg_to_rad(CameraRig.PITCH))


func test_the_whole_figure_counts(t: T) -> void:
	for y in [268.0, 300.0, 332.0]:
		t.eq(Picking.at(Vector2(400, y), [SOLDIER]), 1, "head, chest and feet, at %d" % y)


func test_near_is_good_enough(t: T) -> void:
	t.eq(Picking.at(Vector2(425, 300), [SOLDIER]), 1, "a little beside it")
	t.eq(Picking.at(Vector2(400, 255), [SOLDIER]), 1, "a little over its head")
	t.eq(Picking.at(Vector2(450, 300), [SOLDIER]), -1, "but not far off")


func test_small_ones_far_away_are_still_easy(t: T) -> void:
	var tiny := {id = 3, feet = Vector2(100, 104), head = Vector2(100, 96), half = 3.0, unit = true}
	t.eq(Picking.at(Vector2(117, 100), [tiny]), 3, "zoomed out")


func test_what_is_under_the_mouse_comes_first(t: T) -> void:
	var other := SOLDIER.duplicate()
	other.merge({id = 4, feet = Vector2(430, 330), head = Vector2(430, 270)}, true)
	t.eq(Picking.at(Vector2(410, 300), [other, SOLDIER]), 1, "the nearer of two")
	t.eq(Picking.at(Vector2(421, 300), [SOLDIER, other]), 4, "whichever way round")


func test_soldiers_before_the_building_behind_them(t: T) -> void:
	var guard := SOLDIER.duplicate()
	guard.merge({id = 5, feet = Vector2(500, 330), head = Vector2(500, 270)}, true)
	t.eq(Picking.at(Vector2(505, 290), [HALL, guard]), 5, "it stands in front")
	t.eq(Picking.at(Vector2(530, 280), [HALL, guard]), 2, "the wall beside it is the building")
	var missed := HALL.duplicate()
	missed.hit = INF
	t.eq(Picking.at(Vector2(505, 290), [missed]), -1, "a building counts where it is, not near it")


func test_a_box_takes_whoever_it_touches(t: T) -> void:
	t.ok(Picking.touches(Rect2(380, 260, 40, 15), SOLDIER), "only the head")
	t.ok(Picking.touches(Rect2(390, 290, 5, 5), SOLDIER), "a box inside it")
	t.ok(not Picking.touches(Rect2(420, 260, 40, 80), SOLDIER), "beside it")


func test_the_building_in_front_comes_first(t: T) -> void:
	var behind := HALL.duplicate()
	behind.merge({id = 6, hit = 34.0}, true)
	t.eq(Picking.at(Vector2(500, 280), [behind, HALL]), 2, "of two that overlap")
	t.eq(Picking.at(Vector2(500, 280), [HALL, behind]), 2, "whichever way round")


## A line from the camera to a spot.
func _seen(view: EntityView, spot: Vector3) -> float:
	return view.struck(spot - _way * 34.0, _way)


func test_buildings_are_hit_where_they_stand(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in defs.buildings:
		var view := EntityView.make(id, defs, 0)
		view.position = Vector3(20, 0, 10)
		var half: float = defs.building(id).size / 2.0
		for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
			var spot := view.position + Vector3(corner.x, 0.0, corner.y) * half * 0.95
			t.ok(_seen(view, spot) < INF, "%s: the corner %s of its ground" % [id, corner])
		t.ok(_seen(view, view.position + _summit(view)) < 40.0, "%s: its very top" % id)
		for beside: Vector3 in [Vector3(-1, 0, 0), Vector3(1, 0, 0), Vector3(0, 0, 1)]:
			t.ok(_seen(view, view.position + beside * (half + 1.0)) == INF, "%s: the ground beside it, %s" % [id, beside])
		view.free()


## The middle of its highest face.
func _summit(view: EntityView) -> Vector3:
	var top := Vector3.DOWN
	for part: MeshInstance3D in view._model.find_children("*", "MeshInstance3D", true, false):
		var place := view.transform.affine_inverse() * LooseParts.place_of(part)
		var points := part.mesh.get_faces()
		for i in range(0, points.size(), 3):
			var at := place * ((points[i] + points[i + 1] + points[i + 2]) / 3.0)
			if at.y > top.y:
				top = at
	return top


func test_deposits_and_beacons_are_hit_too(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in [&"deposit", &"core_deposit", &"worldcore", Beacons.ID]:
		var view := EntityView.make(id, defs, -1)
		t.ok(_seen(view, Vector3(0.6, 0, 0.6)) < INF, "%s" % id)
		t.ok(_seen(view, Vector3(3.5, 0, 0)) == INF, "not beside %s" % id)
		view.free()
