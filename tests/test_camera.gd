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
