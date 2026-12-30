class_name Snapshot
extends RefCounted
## Packs positions and health into small packets.
## Packet: tick u32, then 13 bytes each: id u32, x u16, y u16, health u8, shield u8, facing u8, flags u8,
## roots u8.

const ENTRY := 13
const HEADER := 4
const MOST_ENTRIES := 90
const FINISHED := 1
const FIRED := 2
const CONNECTED := 4
const ANCHORED := 8
const AIRBORNE := 16
const CHANGING := 32
const CARRYING := 64
const WORKING := 128


static func encode(tick: int, entities: Array[Entity], map_size: int) -> Array[PackedByteArray]:
	var packed: Array[PackedByteArray] = []
	for e in entities:
		packed.append(pack(e, map_size))
	return bundle(tick, packed)


static func pack(e: Entity, map_size: int) -> PackedByteArray:
	var bytes := PackedByteArray()
	bytes.resize(ENTRY)
	var spot := (e.pos / map_size).clampf(0.0, 1.0) * 65535.0
	bytes.encode_u32(0, e.id)
	bytes.encode_u16(4, roundi(spot.x))
	bytes.encode_u16(6, roundi(spot.y))
	bytes[8] = ceili(clampf(e.hp / e.max_hp, 0.0, 1.0) * 255.0)
	bytes[9] = ceili(e.shield / e.max_shield * 255.0) if e.max_shield > 0.0 else 0
	bytes[10] = roundi(fposmod(e.facing, TAU) / TAU * 255.0)
	bytes[11] = (FINISHED if e.finished else 0) | (FIRED if e.fired else 0) | (CONNECTED if e.connected else 0) \
			| (ANCHORED if e.anchored else 0) | (AIRBORNE if e.airborne else 0) | (CHANGING if e.change_left > 0.0 else 0) \
			| (CARRYING if e.carrying > 0.0 else 0) | (WORKING if e.working else 0)
	bytes[12] = e.roots
	return bytes


static func bundle(tick: int, packed: Array[PackedByteArray]) -> Array[PackedByteArray]:
	var packets: Array[PackedByteArray] = []
	for i in packed.size():
		if i % MOST_ENTRIES == 0:
			var header := PackedByteArray()
			header.resize(HEADER)
			header.encode_u32(0, tick)
			packets.append(header)
		packets[-1].append_array(packed[i])
	return packets


static func decode(bytes: PackedByteArray, map_size: int) -> Dictionary:
	var entries: Array[Dictionary] = []
	if bytes.size() < HEADER or (bytes.size() - HEADER) % ENTRY != 0:
		return {tick = -1, entries = entries}
	for at in range(HEADER, bytes.size(), ENTRY):
		entries.append({
			id = bytes.decode_u32(at),
			pos = Vector2(bytes.decode_u16(at + 4), bytes.decode_u16(at + 6)) / 65535.0 * map_size,
			hp = bytes[at + 8] / 255.0,
			shield = bytes[at + 9] / 255.0,
			facing = bytes[at + 10] / 255.0 * TAU,
			finished = bytes[at + 11] & FINISHED != 0,
			fired = bytes[at + 11] & FIRED != 0,
			connected = bytes[at + 11] & CONNECTED != 0,
			anchored = bytes[at + 11] & ANCHORED != 0,
			airborne = bytes[at + 11] & AIRBORNE != 0,
			changing = bytes[at + 11] & CHANGING != 0,
			carrying = bytes[at + 11] & CARRYING != 0,
			working = bytes[at + 11] & WORKING != 0,
			roots = bytes[at + 12],
		})
	return {tick = bytes.decode_u32(0), entries = entries}
