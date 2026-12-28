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
