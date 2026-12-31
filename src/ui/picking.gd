class_name Picking
extends RefCounted
## What a click is meant for. Things are given as they look on the screen: {id, feet, head, half, unit}, where half is
## half their width. A click may land anywhere on a figure, or a little beside it when nothing else is there.
## Buildings have a `hit` too: how far off the click really meets them, or INF.

## How far beside a unit a click still counts, and the least it counts from the middle of one, in pixels.
const NEAR := 14.0
const LEAST := 22.0
## Where the scores of buildings start, and of units the mouse is only near.
const BUILDING := 10.0
const BESIDE := 10000.0


## The id of what was clicked, or -1. A unit under the mouse goes before a building, and both before anyone merely near.
static func at(mouse: Vector2, things: Array) -> int:
	var best := -1
	var best_score := INF
	for thing: Dictionary in things:
		if thing.has("hit"):
			if thing.hit < INF and BUILDING + thing.hit < best_score:
				best = thing.id
				best_score = BUILDING + thing.hit
			continue
		var off := Geometry2D.get_closest_point_to_segment(mouse, thing.feet, thing.head).distance_to(mouse)
		var score := off / maxf(thing.half, 1.0)
		if off > thing.half:
			if not thing.unit or off > maxf(thing.half + NEAR, LEAST):
				continue
			score = BESIDE + off
		elif not thing.unit:
			score += BUILDING
		if score < best_score:
			best = thing.id
			best_score = score
	return best


## Whether a box drawn on the screen reaches any part of it.
static func touches(box: Rect2, thing: Dictionary) -> bool:
	var figure := Rect2(thing.feet, Vector2.ZERO).expand(thing.head).grow_individual(thing.half * 0.7, 0, thing.half * 0.7, 0)
	return box.intersects(figure, true)
