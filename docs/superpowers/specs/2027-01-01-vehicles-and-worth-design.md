# Siege vehicles and what units are worth

**The vehicles and their factories are out of the game for now.** Their numbers are kept in `data/shelved.json`, which only tests and tools load; models, sounds and motions stay where they are. To bring them back, move the entries to `data/units.json` and `data/buildings.json`.

Asked for by the owner on 1 January 2027. This is what the game does now; the numbers are in `data/units.json` and `data/buildings.json`.

## Why

A crowd of the cheapest unit won every fight, ranged units cost more for less, and nothing was better at any one job. Now:

- Every weapon is good against something and weak against something else.
- Spending the same on later units beats spending it on a crowd of the first one.
- Ranged units have less health than the close fighters of their step, and do more damage.

## Kinds of attack

Each unit has an `attack`. A hit does its damage times this (`Combat.VERSUS`), and the unit's card says it in words.

| Attack | Light | Heavy | Machines | Aircraft | Buildings | Walls |
|---|---|---|---|---|---|---|
| plain | 1 | 0.85 | 0.7 | 1 | 0.8 | 0.5 |
| crowd | 1.3 | 0.9 | 0.6 | 1 | 0.6 | 0.35 |
| piercing | 0.75 | 1.4 | 1.6 | 1 | 0.8 | 0.5 |
| siege | 0.7 | 0.9 | 1 | 0.7 | 2.25 | 3 |
| flak | 0.8 | 0.7 | 0.7 | 2 | 0.5 | 0.3 |

Whoever stands beside the target of a splash takes 0.6 of it.

## Vehicles

One more building per race, after the upgrade building, builds three vehicles. Each has one job. Those of humans, dwarves and orcs drive; those of the elves are six-legged insects with spore growths on their backs.

| Race | Building | Against troops | Against buildings | Against aircraft |
|---|---|---|---|---|
| Humans | Motor Pool | Hailstorm | Howitzer | Skyguard |
| Elves | Brood Hollow | Thornsower | Bloatback | Skystalk |
| Dwarves | Siegewright Yard | Grapeshot Wagon | Earthshaker | Stormcaller |
| Orcs | Wreck Garage | Fire Hog | Skull Hurler | Sky Basher |

- The siege gun shoots further than any tower, drives slowly and can't hit aircraft.
- The anti-aircraft vehicle can't shoot at the ground at all.

## Walls

Every race has one, from the start and for little Ore: Barrier Wall, Thorn Hedge, Runestone Wall, Scrap Barricade. Asked for on the same day.

- A piece is one metre. Hold the mouse button and drag to lay up to 40 in a line; it goes around what is in the way and ends when the Ore does. One worker builds them one after another.
- Nobody on foot gets through, their owner included, so leave an opening. Aircraft pass and ranged units shoot over.
- Attackers use an opening if there is one. Only when there is none do they break the piece that is least out of their way. Siege weapons are by far the best at it.
- The owner can take a finished piece down, for nothing back.
- Walls alone don't keep a side in the match, elven ones spread no roots, and orcs can't call buildings down beside them.
- Computer opponents break through them but don't build any.

## Computer opponents

They count what they see of each kind, forget it slowly, and train what does most damage to it. They build vehicles that only shoot upwards once they have seen something fly.
