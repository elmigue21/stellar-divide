# Animation standard

Everything that moves in Stellar Divide follows the 12 principles of animation: units, buildings, effects and interface. Check new or changed motion against this list before calling it done.

| Principle | What it means here |
|---|---|
| Squash and stretch | Bodies give on landings, footfalls and hits, and keep their volume. Metal gives less than flesh. |
| Anticipation | Every attack, jump or launch has a wind-up. Steady attacks wind up ahead, so the blow lands on time. |
| Staging | The action reads from the game camera: clear silhouettes, facing the target, nothing hidden by effects. |
| Straight ahead and pose to pose | Attacks go between key poses. Loose things, such as recoil and sway, run on springs. |
| Follow-through and overlapping action | Parts don't all stop at once. Arms trail legs, and bodies overshoot and settle. |
| Slow in and slow out | Movement eases. Only impacts snap. |
| Arcs | Limbs, weapons and falls swing in curves. |
| Secondary action | Breathing, glances and shifting weight support the main action without stealing from it. |
| Timing | Weight sets speed: heavy units wind up longer, step slower and settle later. |
| Exaggeration | Poses go further than real life so they read from far away. |
| Solid drawing | Weight sits over the planted foot. Planted feet don't slide, and nothing sinks into the ground. |
| Appeal | Each race and class moves in character. |

Every unit attacks in its own way, to suit its weapon: what leaves it, how that flies, what it does where it lands, and how the body moves. `data/weapons.json` describes them. No two may look the same.

Attacks must still match the rules of the match: the blow shows when the damage is dealt, and motion never delays a player's order.

## Workers that drive or hover

A worker whose model has `Wheel_*`, `Track*` or `Fin_*` nodes moves by `src/ui/machine_motion.gd` instead of walking. Every part's origin is its joint, and parts sit directly under the model unless a parent is named.

| Part | What it does |
|---|---|
| `Body` | Squats, dives and rolls on its springs, or hovers |
| `Wheel_*` | Rolls by the ground it covers; `Wheel_F*` also steer. The origin's height is the wheel's radius |
| `TrackL`, `TrackR` | The belt's picture runs along V, 1 a metre, growing towards the front along the bottom |
| `Arm`, `Fore` in it, `Tool` in that | Shoulder, elbow and wrist |
| `ClawL`, `ClawR` in `Tool` | Open sideways, modelled closed |
| `Drill` in `Tool` | Spins around x |
| `Winch` | The drum that hauling ropes wind onto, turning around z |
| `Fin_*` | Beat in a wave from front to back |
| `Siphon` | Empty; the harvesting beam starts there |
| `Bed` | Empty; the carried crystals sit there |

`tests/machines.gd` has plain stand-ins with these parts for the tests.

## Loose parts

Capes, beards and the like are `Loose_<Kind>_<n>` nodes, hung on `Body` or another rigid node with their origin where they are attached. Their second UV runs along y from 0 there to 1 at the free end. `src/ui/loose_parts.gd` swings them as a two-link pendulum: they trail, overshoot and settle, stay out of the body, get pushed by knees, and lie on the ground when their wearer falls. `KINDS` there says how stiff and how light each kind is.

## Legs and blades

- `src/ui/leg_joints.gd` finds a leg's knee and ankle from its shape: the knee is where the leg stands out furthest in front, and the ankle is the slimmest place above the foot. The foot lies flat in the model.
- A unit whose right arm reaches much further than its left holds its weapon there, and strikes with that arm only. Others use both.
- A blade's flat faces ±z in the model. The wrist turns further the lower the blade points, so the edge always leads.

## Checking

- Unit motion lives in `src/ui/unit_motion.gd` and `src/ui/machine_motion.gd`, with tests in `tests/test_unit_motion.gd`, `test_machine_motion.gd`, `test_loose_parts.gd`, `test_legs.gd` and `test_blades.gd`.
- `tests/motion_sheet.gd` draws a unit walking, attacking, stopping and dying, frame by frame. Look at a sheet for at least one light and one heavy unit after changing motion.
- Watch it in the game too, on an attack dummy.
