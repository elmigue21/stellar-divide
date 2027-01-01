# Stellar Divide

A multiplayer RTS made with Godot 4.8 (standard edition).

Two resources pay for everything. **Ore**, the blue one, and **Corepower**, the violet one, which stronger units, aircraft and upgrades need. A deposit of each lies next to every start, and richer ground further out is guarded by aliens. In the middle of the map is the Worldcore, the richest source of all, with the strongest aliens on top of it.

- **Supply**: soldiers take up room, war machines more. Halls and supply buildings make room, up to 80 for an army; workers have their own limit of 16.
- **Workers** come in three kinds each: one that mines and builds, and two that do one thing better, such as carrying more, building faster, repairing, scouting or, for the elves, planting a seed where no root has grown. Damaged machines and buildings can be repaired (**R**, or right-click them).
- **Aircraft** fly over rock, woods and rivers. Only some units and towers can shoot at them.
- **Ancient beacons** belong to whoever stands at them alone for eight seconds, until someone else does. They pay a little of both resources and show the land around.
- **Woods and rivers** block the way like rock does; rivers have fords.

| Race | Builds by | Special |
|---|---|---|
| Humans | Workers raise it; more workers are faster | Rally flags strengthen infantry nearby |
| Elves | A worker plants it, then it grows; only on their roots, which creep out from every building | Lifebloom sprouts heal and spread the roots |
| Dwarves | One worker stays while it is pulled up in half the time | Towers detach, walk and anchor; so does the Iron Golem |
| Orcs | No workers: with nothing selected, call it down from the sky near any orc | Death from Above drops infantry on any explored spot |

## Play

Open the project in Godot 4.8 and press F5, or run `godot --path .` with the Godot 4.8 executable.
After getting new models, open it in the editor once (or run `godot --headless --import`) so they show up.

- **Host a match** opens a lobby. Friends on the same Wi-Fi or virtual network see it in the list on the first screen and click it (UDP port 7778 finds the games, 7777 plays them).
- Over the internet, press **Invite over the internet** in the lobby: the game asks your router to open UDP port 7777 (UPnP) until you leave, and shows the address to send. If the router refuses, forward that port yourself. If your provider shares one address between customers, use a virtual network such as ZeroTier or Tailscale. The opening lasts five minutes at a time and is renewed while you host, so it closes by itself if the game crashes; on routers without time limits, the next start of the game closes it.
- To see games from the internet in the list too, someone has to run the small [list server](server/README.md) and put its address in `project.godot`.
- Hosts you have joined before stay on the first screen, so you type an address only once.
- **Add computer** in the lobby gives you computer opponents or allies; the host picks their race, team and level. **Easy** thinks slower, keeps a small army, sends its first raid after three and a half minutes and attacks in strength from 5; **Normal** raids from two and a half and attacks from three and a half; **Hard** has no limits, raids from 2 and attacks as soon as its army is big enough. Raids go for workers and refineries. All of them put towers at their other bases, move on when the Ore at home runs out, and play by your rules.
- Playing without other people, **Esc**, then **Place an attack dummy**, gives you something to attack that never falls. **Start sandbox** in the lobby gives you a base of every race, each in its own colour, with one of each building, unlimited Ore and Corepower, instant building and instant training. Click anything of a race, or its button at the top, to play that race; right-click another race to attack it. The same menu switches each shortcut on or off, and **Respawn the aliens** fills their camps again.
- A computer takes over for a player who disconnects.
- Starting alone gives you a match with no opponent that never ends, handy for trying things out.

| Control | Does |
|---|---|
| Left-click, drag | Select |
| Hold and drag after choosing a wall | Lay a line of wall |
| Shift + left-click | Add to or remove from the selection |
| Double-click, or Ctrl + left-click | Select everything of that kind on the screen |
| Right-click | Move (green marker), attack (red), mine, help build or repair (gold), or set a rally point |
| M, A, D, Z, then left-click | Move, attack-move, defend a place, patrol to it and back |
| G, then left-click a friend | Guard that unit or building |
| S, X | Stop, hold position |
| R, then left-click | Repair a building or machine, with workers selected |
| Q W E R T | Skills of the selected units |
| Q W E R T, A S D F G, Z X C V B | The buttons of the selected building, as they lie on the keyboard |
| Shift or Ctrl + a training button | Fill the queue |
| B | Open the page of buildings, with workers selected |
| Shift + left-click while placing | Place several buildings; the workers put them up one after another |
| Ctrl + Q | Use your race's skill: rally flag, healing sprout, walking towers or drop from the sky |
| ~ | Select all your troops |
| Tab | Let the next kind in the selection lead, for its skills and its queue |
| I | Go to the next worker with nothing to do |
| Ctrl + number, Ctrl + Shift + number | Save a group, add to it |
| Number | Select a group and go there |
| Ctrl + F1 to F8, F1 to F8 | Save the view, go back to it |
| Space, Backspace, N | Go to the selection, the next base, the latest alert |
| Arrow keys, screen edge, minimap, dragging with the middle mouse button | Move the camera |
| F9, F11, F12 | Objectives, scoreboard, list of shortcuts |
| Alt+Enter | Full screen on or off, also in the menus; the game remembers it. The mouse can't leave the game during a match, except while it is paused |
| Click a unit icon in the group | Pick just that one (Ctrl: all of its kind, Shift: drop it) |
| Mouse wheel | Zoom |
| Esc | Cancel placing or leave the page of buildings; otherwise open or close the menu, with surrender (F10 always does). Without other people the match is paused while the menu is open |

## Tests

Set `GODOT` to the Godot console executable (`godot_console`), then:

| Command | Checks |
|---|---|
| `sh tests/run.sh` | The rules, state updates and selection |
| `"$GODOT" --headless --path . -s tests/net_check.gd` | Real matches between separate processes; needs port 7777 free, or add `-- host <port>` |
| `"$GODOT" --path . res://tests/ui_check.tscn -- <folder> [race]` | A whole match through the real window, with screenshots; `elf`, `dwarf` or `orc` tries that race, `menus` joining and computers, `dummy` the attack dummy and a crowd |
| `"$GODOT" --path . -s tests/motion_sheet.gd -- <picture.png> <unit> ...` | Draws a unit walking, attacking, stopping and dying, frame by frame |
| `"$GODOT" --path . -s tests/weapon_sheet.gd -- <picture.png> <unit> ...` | Draws units attacking, moment by moment |
| `sh tests/matches.sh` | Computers play every pairing of races until one wins |
| `python tools/ui_art.py` | Repaints the interface art and ground textures (needs numpy and Pillow) |
| `python tools/console_art.py [race]` | Repaints the console at the bottom of the HUD (needs numpy, scipy and Pillow) |
| `python tools/sounds/make.py [name ...]` | Makes the sounds again, all of them or those whose names begin so (needs numpy, scipy and ffmpeg) |
| `python tools/sounds/check.py` | Measures the sounds: loudness, clipping, clicks, joins, and versions that are too alike |
| `python tools/sounds/preview.py` | Puts every sound on one page to listen to and judge, `tools/out/sounds.html` |
| `"$GODOT" --headless --path . -s tests/bench.gd` | Speed with 480 units |

## Layout

- `data/`: every number and name, as JSON
- `src/sim/`: the rules, with no drawing or networking; runs only on the host
- `src/net/`: connection, and what each player is told
- `src/ui/`: everything on screen
- `data/weapons.json`: how each unit attacks, drawn by `src/ui/shots.gd`
- `data/sounds.json`: every sound, how loud and important it is, and what the units and buildings are made of
- `data/voices.json`: what every unit and announcer says, and how each voice sounds; recordings are still to come
- `src/ui/sound.gd`: plays every sound; `src/ui/match_sound.gd` decides what is heard in a match
- `docs/animation-standard.md`: the rules every animation follows
