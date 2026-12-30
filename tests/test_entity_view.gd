extends RefCounted


func _team(picture: Texture2D) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.resource_name = "Team"
	paint.albedo_texture = picture
	return paint


func test_team_colour_keeps_each_models_texture(t: T) -> void:
	var cloth := GradientTexture2D.new()
	var steel := GradientTexture2D.new()
	var first := EntityView.team_paint(_team(cloth), &"test_a", 0)
	var second := EntityView.team_paint(_team(steel), &"test_b", 0)
	t.ok(first.albedo_texture == cloth, "the first model wears its own texture")
	t.ok(second.albedo_texture == steel, "and so does the second")
	t.eq(first.albedo_color, EntityView.color_of(0), "in the side's colour")
	var other := EntityView.team_paint(_team(cloth), &"test_a", 1)
	t.eq(other.albedo_color, EntityView.color_of(1), "another side gets its own colour")
	t.ok(EntityView.team_paint(_team(cloth), &"test_a", 0) == first, "units of one kind share a material")
