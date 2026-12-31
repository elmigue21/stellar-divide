class_name Router
extends RefCounted
## The router this PC is connected through, asked over UPnP. Every call waits for an answer, so call it from a thread.

var _upnp: UPNP


## Returns null if there is none that takes requests.
static func find() -> Router:
	var upnp := UPNP.new()
	if upnp.discover(2500, 2, "InternetGatewayDevice") != UPNP.UPNP_RESULT_SUCCESS or upnp.get_gateway() == null \
			or not upnp.get_gateway().is_valid_gateway():
		return null
	var router := Router.new()
	router._upnp = upnp
	return router


## Lets UDP from the internet through to this PC, for so many seconds, or until removed if 0.
func add(port: int, seconds: int) -> bool:
	return _upnp.add_port_mapping(port, port, "Stellar Divide", "UDP", seconds) == UPNP.UPNP_RESULT_SUCCESS


func remove(port: int) -> bool:
	return _upnp.delete_port_mapping(port, "UDP") == UPNP.UPNP_RESULT_SUCCESS


## This network's address on the internet.
func address() -> String:
	return _upnp.query_external_address()
