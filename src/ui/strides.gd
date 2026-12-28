class_name Strides
extends RefCounted
## Tells when a walking mech has really set off and when it has come to rest. Shuffling or hesitating is neither.

## A mech has set off at this share of its full speed, and has come to rest after standing this many seconds.
const SETS_OFF := 0.3
const RESTS := 0.2

## Seconds each mech on the move has been standing.
var _still: Dictionary[int, float] = {}


## Takes how fast a mech goes, as a share of its full speed. Gives 1 when it sets off, -1 when it comes to rest, or 0.
func tell(id: int, share: float, delta: float) -> int:
	if not _still.has(id):
		if share <= SETS_OFF:
			return 0
		_still[id] = 0.0
		return 1
	_still[id] = _still[id] + delta if share < 0.08 else 0.0
	if _still[id] <= RESTS:
		return 0
	_still.erase(id)
	return -1


## The mech is gone, and makes no more sound.
func forget(id: int) -> void:
	_still.erase(id)
