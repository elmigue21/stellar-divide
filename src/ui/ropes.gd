class_name Ropes
extends Node3D
## The ropes dwarves haul their buildings out of the ground with: tight when they heave, slack
## while they reach for the next pull.

const THICK := 0.045

var _paint := ShaderMaterial.new()
## Worker -> [rope, loose end].
var _ropes: Dictionary[EntityView, Array] = {}
var _used: Dictionary[EntityView, bool] = {}


func _init() -> void:
	_paint.shader = preload("res://src/ui/rope.gdshader")


## Draws one worker's rope for this frame.
func pull(worker: EntityView, site: EntityView) -> void:
	if not _ropes.has(worker):
		_ropes[worker] = [_strand(), _strand()]
	_used[worker] = true
	var tension := worker.motion.tension()
	var hand := worker.hand()
	var knot := site.knot(worker.position)
	var rope: MeshInstance3D = _ropes[worker][0]
	rope.transform = EntityView.tube_between(knot, hand, THICK)
	rope.set_instance_shader_parameter("sag", lerpf(0.4, 0.015, tension))
	# What has been hauled in lies on the ground behind.
	var back := (worker.position - site.position).normalized()
	var end := worker.position + back * lerpf(0.9, 1.3, tension) + back.cross(Vector3.UP) * 0.35 + Vector3.UP * 0.04
	var tail: MeshInstance3D = _ropes[worker][1]
	tail.visible = not worker.has_winch()  # A winch winds it up instead.
	tail.transform = EntityView.tube_between(hand, end, THICK)
	tail.set_instance_shader_parameter("sag", 0.18)
	site.heave(tension)


## Takes away the ropes nobody pulled on since the last call.
func tidy() -> void:
	for worker: EntityView in _ropes.keys():
		if not _used.has(worker):
			for strand: Node in _ropes[worker]:
				strand.queue_free()
			_ropes.erase(worker)
	_used.clear()


func _strand() -> MeshInstance3D:
	var strand := MeshInstance3D.new()
	strand.mesh = EntityView.tube()
	strand.material_override = _paint
	strand.extra_cull_margin = 1.0
	add_child(strand)
	return strand
