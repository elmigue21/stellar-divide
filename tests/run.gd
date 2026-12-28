extends SceneTree
## Runs every test_* method in tests/test_*.gd.
## Name files after `--` to run only those, e.g. `-- test_map.gd`.


class ErrorCounter extends Logger:
	var count := 0

	func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String,
			_editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		if error_type != ERROR_TYPE_WARNING:
			count += 1


func _initialize() -> void:
	var t := T.new()
	var errors := ErrorCounter.new()
	OS.add_logger(errors)
	var only := OS.get_cmdline_user_args()
	for file in DirAccess.get_files_at("res://tests"):
		if not (file.begins_with("test_") and file.ends_with(".gd")):
			continue
		if not only.is_empty() and not only.has(file):
			continue
		var script: GDScript = load("res://tests/" + file)
		t.current = file
		if script == null or not script.can_instantiate():
			t.ok(false, "script does not compile")
			continue
		for method in script.get_script_method_list():
			if not method.name.begins_with("test_"):
				continue
			t.current = "%s %s" % [file, method.name]
			var before := t.passed + t.failed
			errors.count = 0
			script.new().call(method.name, t)
			if t.passed + t.failed == before:
				t.ok(false, "made no assertions")
			if errors.count > 0:
				t.ok(false, "raised %d errors" % errors.count)
	print("%d passed, %d failed" % [t.passed, t.failed])
	quit(1 if t.failed > 0 else 0)
