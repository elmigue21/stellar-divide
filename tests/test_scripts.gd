extends RefCounted


func _scripts(folder: String) -> Array[String]:
	var found: Array[String] = []
	for file in DirAccess.get_files_at(folder):
		if file.ends_with(".gd"):
			found.append(folder.path_join(file))
	for inner in DirAccess.get_directories_at(folder):
		found.append_array(_scripts(folder.path_join(inner)))
	return found


func test_every_script_compiles(t: T) -> void:
	var all := _scripts("res://src")
	t.ok(all.size() > 20, "found them")
	for path in all:
		var script := load(path) as GDScript
		t.ok(script != null and script.can_instantiate(), "%s compiles" % path)
