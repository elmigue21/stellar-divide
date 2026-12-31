class_name PortOpener
extends RefCounted
## Has the router let friends in from the internet, but only while this game hosts. The opening lasts a few minutes and
## is renewed as long as the game runs, so it closes by itself after a crash. Routers that don't know time limits are
## noted in a file, and the next start closes what was left open.
## Routers are slow to answer, so they are asked on a thread.

## `address` is what a friend types, or "" with the `problem` in words.
signal finished(address: String, problem: String)

const NOTE := "user://port.cfg"
const LEASE_SECONDS := 300
const RENEW_SECONDS := 100.0

var _find_router: Callable
var _note: String
var _thread: Thread
var _router: RefCounted
var _port := 0
var _lease := LEASE_SECONDS
var _until_renewal := INF
## What the thread found out, to be told from poll().
var _news: Array = []


func _init(find_router: Callable = Router.find, note := NOTE) -> void:
	_find_router = find_router
	_note = note


func busy() -> bool:
	return _thread != null and _thread.is_alive()


func open(port: int) -> void:
	if busy():
		return
	close()
	_port = port
	_run(_open)


## Call every frame.
func poll(delta: float) -> void:
	if busy():
		return
	if not _news.is_empty():
		var news := _news
		_news = []
		finished.emit(news[0], news[1])
	_until_renewal -= delta
	if _until_renewal <= 0.0:
		_until_renewal = RENEW_SECONDS
		_run(_renew)


func close() -> void:
	_wait()
	_news = []
	_until_renewal = INF
	if _router != null:
		_shut()


## Closes what an earlier game left open, unless another copy is hosting on that port right now.
func clean_up() -> void:
	var file := ConfigFile.new()
	if busy() or _router != null or file.load(_note) != OK:
		return
	var port: Variant = file.get_value("port", "open", 0)
	var probe := PacketPeerUDP.new()
	if not port is int or port < 1 or port > 65535:
		DirAccess.remove_absolute(_note)
	elif probe.bind(port) == OK:
		probe.close()
		_run(_clean.bind(port))


func _run(work: Callable) -> void:
	_wait()
	_thread = Thread.new()
	_thread.start(work)


func _wait() -> void:
	if _thread != null:
		_thread.wait_to_finish()
		_thread = null


func _open() -> void:
	var router: RefCounted = _find_router.call()
	if router == null:
		_news = ["", "Your router doesn't let games open a port. Turn on UPnP in its settings, or forward UDP port %d to this PC." % _port]
		return
	# Noted first, so that not even a crash in between leaves it open for good.
	var file := ConfigFile.new()
	file.set_value("port", "open", _port)
	file.save(_note)
	_router = router
	_lease = LEASE_SECONDS
	if not router.add(_port, _lease):
		_lease = 0
		if not router.add(_port, 0):
			_router = null
			DirAccess.remove_absolute(_note)
			_news = ["", "Your router refused to open the port. Forward UDP port %d to this PC in its settings." % _port]
			return
	var address: String = router.address()
	if not is_public(address):
		_shut()
		_news = ["", "Your internet provider shares one address between customers, so friends can't reach you directly. "
				+ "A virtual network such as ZeroTier or Tailscale still works."]
		return
	_until_renewal = RENEW_SECONDS if _lease > 0 else INF
	_news = [address, ""]


func _renew() -> void:
	if not _router.add(_port, _lease):
		_until_renewal = 15.0  # Try again well before it runs out.


func _shut() -> void:
	# Without an answer the note stays, for the next start.
	if _router.remove(_port):
		DirAccess.remove_absolute(_note)
	_router = null


func _clean(port: int) -> void:
	var router: RefCounted = _find_router.call()
	if router != null:
		router.remove(port)  # It may have closed by itself already.
		DirAccess.remove_absolute(_note)


## Whether an address can be reached from anywhere on the internet.
static func is_public(ip: String) -> bool:
	if not ip.is_valid_ip_address() or ip.contains(":"):
		return false
	var parts := ip.split(".")
	var first := int(parts[0])
	var second := int(parts[1])
	return not (first in [0, 10, 127] or first >= 224 or (first == 192 and second == 168) or (first == 169 and second == 254)
			or (first == 172 and second >= 16 and second <= 31) or (first == 100 and second >= 64 and second <= 127))
