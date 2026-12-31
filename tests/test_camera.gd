extends RefCounted


func test_edges_push_the_camera(t: T) -> void:
	var area := Vector2(1280, 720)
	t.eq(CameraRig.edge_push(Vector2(640, 360), area), Vector2.ZERO, "not from the middle")
	t.eq(CameraRig.edge_push(Vector2(0, 360), area), Vector2.LEFT, "left")
	t.eq(CameraRig.edge_push(Vector2(1279, 360), area), Vector2.RIGHT, "right")
	t.eq(CameraRig.edge_push(Vector2(640, 0), area), Vector2.UP, "up")
	t.eq(CameraRig.edge_push(Vector2(640, 719), area), Vector2.DOWN, "down, over the console too")
	t.eq(CameraRig.edge_push(Vector2(1280, 720), area), Vector2.ONE, "corners go both ways")
	t.eq(CameraRig.edge_push(Vector2(-50, 360), area), Vector2.ZERO, "not from outside the window")


func test_saved_places(t: T) -> void:
	var rig := CameraRig.new()
	rig.look_at_spot(Vector2(20, 30))
	rig.recall_spot(2)
	t.eq(rig.position, Vector3(20, 0, 30), "nothing saved: stays")
	rig.save_spot(2)
	rig.look_at_spot(Vector2(70, 70))
	rig.save_spot(3)
	rig.recall_spot(2)
	t.eq(rig.position, Vector3(20, 0, 30), "goes back")
	rig.recall_spot(3)
	t.eq(rig.position, Vector3(70, 0, 70), "each has its own")
	rig.camera.free()
	rig.free()


## Sees 0.05 m of ground to a pixel, as it can't look through a camera outside a scene.
class PlainRig extends CameraRig:
	func ground_at(screen: Vector2) -> Vector2:
		return Vector2(position.x, position.z) + screen * 0.05


func test_the_middle_button_drags_the_map(t: T) -> void:
	var rig := PlainRig.new()
	rig.look_at_spot(Vector2(48, 48))
	var from := Vector2(700, 400)
	var held := rig.ground_at(from)
	rig.drag_to(from + Vector2(50, 0))
	t.eq(rig.position, Vector3(48, 0, 48), "nothing happens before it is held")
	rig.grab(from)
	for step in 5:
		rig.drag_to(from + Vector2(-30, -20) * (step + 1))
	t.ok(rig.ground_at(from + Vector2(-150, -100)).distance_to(held) < 0.01, "the ground stays under the mouse")
	t.ok(rig.position.x > 48.5 and rig.position.z > 48.5, "so the camera goes the other way")
	rig.let_go()
	var at := rig.position
	rig.drag_to(from)
	t.eq(rig.position, at, "and stops when let go")
	rig.camera.free()
	rig.free()
