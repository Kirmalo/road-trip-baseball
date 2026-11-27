extends RefCounted
# The player sheets (made by tools/art/make_bb_players.py; assets/players/format.json is the truth). Static only:
#   const Sheets = preload("res://scripts/sheets.gd")
# Each look has indexed pages (8-bit gray: a palette index per pixel, 0 = transparent) and a 256 x 1 palette, drawn by
# scripts/shaders/palette.gdshader. Frames: frame_w x frame_h, feet on row feet_y; rows = drawn directions, columns =
# animations, cols_per_page columns per page.

const FORMAT := "res://assets/players/format.json"
const SHADER := preload("res://scripts/shaders/palette.gdshader")

static var fmt := {}
static var loaded := false
static var pages := {}       # look -> [Texture2D]
static var materials := {}   # look -> ShaderMaterial

static func ready() -> bool:
	if not loaded:
		loaded = true
		if FileAccess.file_exists(FORMAT):
			var d = JSON.parse_string(FileAccess.get_file_as_string(FORMAT))
			if d is Dictionary:
				fmt = d
	return not fmt.is_empty()

static func has_look(look: String) -> bool:
	return ready() and fmt["looks"].has(look)

static func _load_look(look: String) -> void:
	if pages.has(look):
		return
	var info: Dictionary = fmt["looks"][look]
	var list := []
	for pg in info["pages"]:
		list.append(load("res://assets/players/" + pg))
	pages[look] = list
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("palette", load("res://assets/players/" + info["palette"]))
	materials[look] = m

static func anim(name: String) -> Dictionary:
	return fmt["anims"].get(name, fmt["anims"]["idle"])

static func frame_count(name: String) -> int:
	return int(anim(name)["frames"])

# the drawn direction row (0 S .. 4 N) and whether to mirror it, for a facing angle in the simulation
# (0 = +x = right on screen; +y = toward the camera)
static func dir_for(facing: float) -> Array:
	var f := Vector2.from_angle(facing)
	var ang := rad_to_deg(atan2(f.x, f.y))   # 0 = facing the camera, 90 = facing right, 180 = away
	var a := absf(ang)
	var best := 0
	var bd := 999.0
	var dirs: Array = fmt["dirs"]
	for i in dirs.size():
		var dd := absf(a - float(dirs[i]["yaw"]))
		if dd < bd:
			bd = dd
			best = i
	return [best, ang < -1.0]

# set a Sprite2D to show frame k of an animation, in the direction row
static func apply(spr: Sprite2D, look: String, anim_name: String, k: int, row: int) -> void:
	_load_look(look)
	var an := anim(anim_name)
	var col := int(an["start"]) + clampi(k, 0, int(an["frames"]) - 1)
	var cp := int(fmt["cols_per_page"])
	var fw := int(fmt["frame_w"])
	var fh := int(fmt["frame_h"])
	var list: Array = pages[look]
	spr.texture = list[mini(col / cp, list.size() - 1)]
	spr.material = materials[look]
	spr.region_enabled = true
	spr.region_rect = Rect2((col % cp) * fw, row * fh, fw, fh)
	spr.centered = false
	spr.offset = Vector2(-fw / 2.0, -float(fmt["feet_y"]))
