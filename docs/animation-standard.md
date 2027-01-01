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

A worker whose model has `Wheel_*`, `Track*`, `Fin_*` or `Rotor_*` nodes moves by `src/ui/machine_motion.gd` instead of walking. Every part's origin is its joint, and parts sit directly under the model unless a parent is named.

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
| `Rotor_*` | Spin around y, neighbours against each other: fans that carry a drone |
| `Siphon` | Empty; the harvesting beam starts there |
| `Bed` | Empty; the carried crystals sit there |

`tests/machines.gd` has plain stand-ins with these parts for the tests.

## Siege vehicles

A vehicle has the wheels or tracks above, or six legs, and a weapon on top, and moves by `src/ui/vehicle_motion.gd`. The `pose` in `data/weapons.json` says how it fires.

| Part | What it does |
|---|---|
| `Turret` | Turns to the target whichever way the hull drives, and rides on the hull's springs |
| `Barrel` in `Turret` | A gun slides back along its length and creeps home; a throwing arm is modelled lying back and whips over by 100 degrees. The origin is the trunnion or the axle |
| `Muzzle_*` in `Barrel` | Empties where shots leave, taken in turn |
| `Leg_L1` to `Leg_L3`, `Leg_R1` to `Leg_R3` | An insect's legs, from the hip, directly under the model. Three step while three stand, and a foot on the ground stays where it is. They curl up when it dies |
| `Shin_*` in `Leg_*`, `Foot_*` in `Shin_*` | From the knee down, and an empty at the tip. `src/ui/insect_legs.gd` bends the knees |

| Pose | How it fires |
|---|---|
| `volley` | Many small kicks |
| `howitzer` | It sinks on its springs, then one kick throws the nose up; the barrel comes home slowly |
| `catapult` | The arm strains lower, whips over, slams into its stop, shudders, and is wound down click by click |
| `spew` | The sac (`Barrel`) swells, squeezes its load out with the whole body pushed down, and hangs slack before it fills again |

## What flies

Aircraft and winged creatures move by `src/ui/flyer_motion.gd`. The game puts them up in the air, so a model stands with its lowest point at about y = 0, nose towards +X. Every part's origin is its joint, and parts sit directly under the model.

| Part | What it does |
|---|---|
| `Body` | Banks into turns, noses down to speed up and up to brake, bobs, kicks back with every shot, spins down when it dies |
| `WingL`, `WingR` | Beat around x from the shoulder on creatures, only flex on machines. The origin is where the wing meets the body. -Z is left |
| `Rotor_1` to `Rotor_4` | Spin around y: lift fans |
| `Prop_1`, `Prop_2` | Spin around x: propellers and jet fans that show |
| `Turret` | Turns towards the target |
| `Jet_1` to `Jet_4` | Empty, at the middle of an exhaust; the flame points along -X and is as wide as the scale of the empty in metres |
| `Muzzle_1` to `Muzzle_4` | Empty, where shots or bombs leave |
| `Loose_*` | Tails, ribbons, ropes and flags, as on the ground |

The Engineer Drone has `Rotor_*` too, but moves as a worker that hovers.

## Loose parts

Capes, beards and the like are `Loose_<Kind>_<n>` nodes, hung on `Body` or another rigid node with their origin where they are attached. Their second UV runs along y from 0 there to 1 at the free end. `src/ui/loose_parts.gd` swings them as a two-link pendulum: they trail, overshoot and settle, stay out of the body, get pushed by knees, and lie on the ground when their wearer falls. `KINDS` there says how stiff and how light each kind is.

## Legs and blades

- `src/ui/leg_joints.gd` finds a leg's knee and ankle from its shape: the knee is where the leg stands out furthest in front, and the ankle is the slimmest place above the foot. The foot lies flat in the model.
- A unit whose right arm reaches much further than its left holds its weapon there, and strikes with that arm only. Others use both.
- Insects with several legs in `LegL` and `LegR` have `"many_legs": true` in `data/weapons.json`: the front and the back leg of a side step by turns.
- A blade's flat faces ±z in the model. The wrist turns further the lower the blade points, so the edge always leads.

## Towers that get up

`src/ui/uprooting.gd` shows a dwarven tower turning into its walker and back. The walker kneels inside the tower's stones and heaves itself out in three goes, tipping from leg to leg, while the stones sink. It needs a `Turret` on both models, and the walker's `Body` and folded legs must fit inside the tower's `Body`. The Iron Golem, which stays the same thing, only sinks its feet in.

## Fire that burns on someone

`src/ui/blaze.gd` lists who burns and where. Its flames burst out from time to time, each in its own time, never without a pause. They climb by themselves, trail behind whoever wears them, roar with every blow and go out when they die. Every orc with exhaust pipes has a flame in each of them, as wide as its mouth and pointing the way it points, so add new ones there. Never model fire or lightning as a solid shape on a unit.

## Taking aim

- Whoever holds a gun carries it low and brings it up level at the target to shoot. The shoulder behind it goes back, the gun stays up between shots, and it sinks again after the fight. `"barrel"` in `data/weapons.json` is which way the gun points in the model at rest: the muzzle minus the stock, times the scale. Set it again when the gun moves.
- Whoever has a gun for an arm (`"gun_arm": true` in `data/weapons.json`) thrusts it straight out from the shoulder while the free arm swings back behind it. Model that arm straight, hanging forwards and down.
- `"two_hands": true` keeps the left arm on the gun when it is a part of its own, and `"elevation"` tips up guns that lob.
- No shot leaves before the gun is on the target.

### Bows

An archer never carries a drawn bow. `src/ui/bow.gd` strings it and lays the arrow on, so model neither. The bow is part of `ArmL`, and `"bow"` in `data/weapons.json` says where its grip, the end of its upper limb and the cheek are, seen from that shoulder. The archer carries it low, turns side on and pushes it out while pulling the string to the cheek, holds, and lets go: the hand flies back, the limbs spring forwards and the string twangs. Between shots it is already nocking the next arrow.

### Where shots start

Shots leave from the end of the weapon: the furthest point of the part that holds it, the way its `"barrel"` points. `test_shots.gd` measures it for every gun. Launchers on a `Turret` stay level however the body bends.

## Winding up

The owner calls it "bwelo": weight gathers before every blow and shot. The body twists, leans, shifts and crouches further back than the arms (`UnitMotion.COIL`), more on heavy units, and keeps sinking a little deeper until it lets go in a snap. A gun comes to bear while the body is still coiled.

## Keeping its balance

Whoever fights stands braced: feet apart, one ahead, knees bent. The weight stays over the feet (`UnitMotion.centre()` between plus and minus `stance()`): it goes to the back foot in the wind-up and to the front foot in the blow, and the hips move against whatever the upper body leans. A gun's kick is soaked up by the knees and the back, and never slides the whole body.

## The other arm

- An arm that strikes is answered by the other one. `"free"` in `data/weapons.json` says how, and it varies between units:
  - `"swing"`: the free arm goes the opposite way with a bent elbow, forwards in the wind-up and back as the blow lands.
  - `"both"`: the free hand takes hold of the weapon for the fight, and lets go to walk. `"grip"` is where, in metres from the shoulder of the arm with the weapon; measure it again when that weapon's model changes.
  - Nothing for shields and bare fists, which take turns.
- `ArmJoint` finds the elbow from the model. Keep a bend in the free arm of a new model so that it can.

## Checking

- Unit motion lives in `src/ui/unit_motion.gd` and `src/ui/machine_motion.gd`, with tests in `tests/test_unit_motion.gd`, `test_machine_motion.gd`, `test_loose_parts.gd`, `test_legs.gd`, `test_blades.gd` and `test_uprooting.gd`.
- `tests/motion_sheet.gd` draws a unit walking, attacking, stopping and dying, frame by frame. Look at a sheet for at least one light and one heavy unit after changing motion.
- Watch it in the game too, on an attack dummy.

## Swords and hammers

`src/ui/stroke.gd` moves the arm of everyone with `"wields": true` in `data/weapons.json`. A blow is an arc in one flat plane in front of the body with the edge leading: guard, back over the shoulder, through the target, a little past it, guard again. The elbow opens as the weapon comes round. A blade never goes through its owner (`tests/test_blades.gd`).

- Model a sword rising out of the fist at an angle, never in line with the forearm.
- `"heavy": true` is for hammers and mauls. They are heaved over the head and dropped with the whole body behind them, or swung wide. The body goes first, the weapon follows, and its weight has to be stopped before it is lifted again.
- `"tip"` names the business end when the other end of the weapon is further from the shoulder, as on a staff.
- No arm stays stiff: one beside a gun for an arm, a thrower or a launcher bends its elbow (`"free": "bent"`), and bare fists are cocked (`"free": "fists"`).

Only war machines are bigger than the rest of their race. Heavy troops are as tall as ordinary ones.

## Great hammers

A hammer for two hands is a part of its own, `Hammer`, standing upright in the model with the right hand at its origin and its face to the front. `"two_handed"` in `data/weapons.json` is how far apart the hands are, and `src/ui/two_hands.gd` moves it; both arms follow. It rests over the right shoulder, clear of the face and outside the armour; `"carry"` gives a unit its own hold (where the hands are, then which way the handle points). A slam starts behind the head, a swing starts out on the right side, never in front. The hands lead, the head trails and whips round, and the flat face lands first (`tests/test_hammers.gd`).

## Heads

Nobody stares ahead like a statue. `src/ui/gaze.gd` turns the head on its neck: the idle glance about and rest their eyes in between, a fighter's face stays on its enemy however the body twists, a walker's head stays steady and looks into its turns, and the dead go limp. The head is part of the body's mesh, so `data/heads.json` says where the neck is, how far it leans forwards and how far the head with its hat or horns reaches. Measure it again when a model changes. What rides on a turret looks around with all of it. A beard turns with the head but stays on the chest when the chin drops.

## Buildings at work

A building that trains shows it (`src/ui/workshop.gd`): lamps pulse, and each race works in its own way. Humans press and let off steam, elven buildings breathe and give off spores, dwarves hammer and smoke, orcs rattle and belch fire. It is quiet again when the queue ends.
