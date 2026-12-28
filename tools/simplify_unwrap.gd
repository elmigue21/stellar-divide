## Two mesh jobs that tools/models/sculpt.py borrows from Godot's built-in libraries:
## godot --headless -s tools/simplify_unwrap.gd -- simplify|unwrap <in> <out> [texel size]
extends SceneTree


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var from := FileAccess.open(args[1], FileAccess.READ)
	var to := FileAccess.open(args[2], FileAccess.WRITE)
	var count := from.get_32()
	var mesh := ArrayMesh.new()
	for i in count:
		var goal := from.get_32()
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = from.get_buffer(from.get_32() * 12).to_vector3_array()
		arrays[Mesh.ARRAY_NORMAL] = from.get_buffer(from.get_32() * 12).to_vector3_array()
		arrays[Mesh.ARRAY_INDEX] = from.get_buffer(from.get_32() * 4).to_int32_array()
		if args[0] == "simplify":
			var tool := SurfaceTool.new()
			tool.create_from_arrays(arrays)
			_store(to, tool.generate_lod(1e10, goal * 3).to_byte_array(), 4)
		else:
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	if args[0] == "unwrap":
		mesh.lightmap_unwrap(Transform3D.IDENTITY, float(args[3]))
		to.store_32(mesh.lightmap_size_hint.x)
		to.store_32(mesh.lightmap_size_hint.y)
		for i in count:
			var arrays := mesh.surface_get_arrays(i)
			_store(to, (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).to_byte_array(), 12)
			_store(to, (arrays[Mesh.ARRAY_TEX_UV2] as PackedVector2Array).to_byte_array(), 8)
			_store(to, (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).to_byte_array(), 4)
	to.close()
	quit()


func _store(to: FileAccess, bytes: PackedByteArray, size: int) -> void:
	to.store_32(bytes.size() / size)
	to.store_buffer(bytes)
