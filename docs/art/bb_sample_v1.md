# Baseball art style sample v1 (Phase 3)

For the owner to approve before the game's player sheets are made. Nothing in the game uses it yet.

- **Look:** the Road Trip Hoops player style (owner-approved there), from the same generator: `tools/art/pixel3d.py`,
  `make_players.py`, `make_anim_sample.py` and `crews.json` are copied unchanged from Road Trip Hoops. Original art,
  no downloaded or source art.
- **New in `tools/art/make_bb_sample.py`:** the Cornfield Kings' road uniform (blue button tee with gold trim, blue
  cap with a navy brim, white pants to the calf, blue socks, black cleats), and props attached to the hands as extra
  3D parts (bat, glove, baseball).
- **Moves:** batting (stance, load, stride, swing, contact, follow-through; seen from behind the plate), pitching
  (set, leg lift, stride, over the top, release, follow-through; facing you), fielding (ready, scoop, crow hop,
  throw), and the Hoops run cycle in the new uniform. Key poses with smooth in-betweens.
- **Size:** frames 88 x 104 art px (Hoops: 64 x 96), drawn at 1.25 art px per model unit as in Hoops.
  `bb_sample_v1_crew.png` also shows Deuce, Jojo and Tank at the size the game would draw them at the plate.

Files: `bb_sample_v1.gif` (the four moves at 2x), `bb_sample_v1_sheet.png` (every frame), `bb_sample_v1_crew.png`.
Regenerate: `python3 tools/art/make_bb_sample.py` (Pillow and numpy).
