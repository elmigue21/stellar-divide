extends RefCounted
## Clicking on things: the whole figure counts and near is good enough, but what is right under the mouse comes first.

## A soldier: feet, head, half its width, all on the screen.
const SOLDIER := {id = 1, feet = Vector2(400, 330), head = Vector2(400, 270), half = 12.0, unit = true}
const HALL := {id = 2, feet = Vector2(500, 330), head = Vector2(500, 230), half = 80.0, unit = false}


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
	t.eq(Picking.at(Vector2(610, 280), [HALL]), -1, "buildings are big enough as they are")


func test_a_box_takes_whoever_it_touches(t: T) -> void:
	t.ok(Picking.touches(Rect2(380, 260, 40, 15), SOLDIER), "only the head")
	t.ok(Picking.touches(Rect2(390, 290, 5, 5), SOLDIER), "a box inside it")
	t.ok(not Picking.touches(Rect2(420, 260, 40, 80), SOLDIER), "beside it")
