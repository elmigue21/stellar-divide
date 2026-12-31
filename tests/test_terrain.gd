extends RefCounted
## Rock, woods and rivers each look like what they are.


func _map() -> MapData:
	return MapGen.generate(3, 2)


func _pixel(paint: ShaderMaterial, which: String, cell: Vector2i) -> float:
	return (paint.get_shader_parameter(which) as ImageTexture).get_image().get_pixelv(cell).r


func test_the_ground_rises_only_where_there_is_rock(t: T) -> void:
	var map := _map()
	t.ok(map.woods.size() > 20 and map.water.size() > 20, "a map with woods and a river")
	var paint: ShaderMaterial = Terrain.new(map).material_override
	t.near(_pixel(paint, "blocked", map.woods[0]), 0.0, 0.01, "woods stand on flat ground")
	t.near(_pixel(paint, "blocked", map.water[0]), 0.0, 0.01, "water lies low")
	t.ok(_pixel(paint, "water", map.water[0] * 4 + Vector2i(2, 2)) > 0.5, "and is wet")
	var rock: Vector2i = map.blocked.filter(func(cell: Vector2i) -> bool: return not map.woods.has(cell) and not map.water.has(cell))[0]
	t.near(_pixel(paint, "blocked", rock), 1.0, 0.01, "rock rises")


func test_trees_stand_on_every_wooded_cell(t: T) -> void:
	var map := _map()
	var grove := Terrain.trees(map)
	for part: MultiMeshInstance3D in grove.get_children():
		t.eq(part.multimesh.instance_count, map.woods.size(), "one tree a cell")
	grove.free()
	var spots := Terrain.tree_spots(map)
	for i in map.woods.size():
		var at := spots[i].origin
		if Vector2i(floori(at.x), floori(at.z)) != map.woods[i]:
			t.ok(false, "tree %d stands on its own cell" % i)


func test_the_minimap_tells_them_apart(t: T) -> void:
	var map := _map()
	var chart := Terrain.chart(map).get_image()
	var at := func(cell: Vector2i) -> Color: return chart.get_pixelv(cell * 4 + Vector2i(2, 2))
	var wet := map.water.filter(func(cell: Vector2i) -> bool:
		return range(-1, 2).all(func(k: int) -> bool: return map.water.has(cell + Vector2i(k, 0)) and map.water.has(cell + Vector2i(0, k))))
	t.ok(at.call(wet[0]).b > at.call(wet[0]).r + 0.15, "rivers are blue")
