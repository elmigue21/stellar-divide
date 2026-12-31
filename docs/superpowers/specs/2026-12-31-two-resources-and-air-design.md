# Everything from the game documents that was still missing

Date: 2026-12-31. The owner asked for it on that day: "implement them all", "all those not implemented in md files".
The sources are `Game Mechanics/Stellar_Divide_README.md` and `Stellar_Divide_Shortcuts.md`. Where the pictures name an
orc building or aircraft differently, the picture wins, as the owner decided for the other orc names.

Numbers are **(call)**: chosen here and checked in computer matches. Existing Ore prices stay as they were.

## Two resources

- **Ore** is the new name of minerals. Nothing else about it changes, except that orcs no longer get 3 a second for
  free: they have workers now.
- **Corepower** comes only out of an extractor on a Corepower deposit: 2.5 a second, dwarves 25% more, humans' Conquer
  bonus included. Workers can't dig it by hand. Everyone starts with 100.
- Corepower prices are added to the Ore prices: nothing for workers, first-tier infantry, town halls, extractors and
  supply; little for barracks and towers; most for research, war machines and aircraft. So nobody without Corepower is ever stuck.
- Refunds, pillage and what elves absorb count both resources.
- Aliens pay Ore, and the two that are made of energy pay Corepower too.

## Map

- One Corepower deposit (2,500) near every start, besides the Ore one.
- Every place between two starts has two guarded deposits. The seed decides what kind of planet it is: Ore and Ore,
  or Ore and Corepower. All of a map's places are alike, so it stays fair.
- The middle is the **Worldcore**: 8,000 Corepower at twice the speed, guarded by the largest camp.
- An **Ancient Beacon** stands between each start and the middle. A side that has units within 6 m, with no enemy
  there, for 8 seconds takes it. It gives 1 Ore and 0.5 Corepower a second and sight, until someone else takes it.
- Woods, rivers and mountains instead of one kind of obstacle.

## Supply

A side's army limit is the sum of what its finished, connected buildings supply, up to 80: town hall 20, supply
building 10, Forgeheart Reactor 15. Losing one kills nobody, but nothing more can be trained. At most 16 workers.

The Verdant Spreader's roots reach 18 m instead of 12. The Forgeheart Reactor also speeds up all of a side's training
and research by 25%, once.

## Aircraft

Two per race from a building that needs the heavy barracks: a fast fighter that does double damage to flyers, and a
slow one that hits only the ground. Flyers go straight over everything, only push each other aside, and are hit only
by what can shoot upwards. Hurt aircraft near a building that maintains them (air building or Skyforge Hangar) mend 10
health a second. Two upgrades, Air Weapons and Air Armor (15% each), are researched there.

| | Humans | Elves | Dwarves | Orcs |
|---|---|---|---|---|
| Building | Aerospace Command | Skybloom | Aeroforge, Skyforge Hangar | Flight Pit |
| Fighter | Interceptor | Skyreaver | Stormwing | Skyrippa |
| Heavy | Thunderhawk | Sporewing | Iron Leviathan | Dreadzepplin |

## Workers

| Race | Everyday | Second | Third |
|---|---|---|---|
| Humans | Utility Rover | Engineer Drone: builds as two, repairs fast, doesn't dig | Survey Scout: fast, sees 18 m, builds, doesn't dig |
| Elves | Wisp Harvester | Grove Tender: stays to double growth, repairs fast | Seed Carrier: turns into a Bio-seed |
| Dwarves | Forge Crawler | Ore Mule: carries 15, doesn't build | Build Rig: builds as two, repairs fast, doesn't dig |
| Orcs | Scrap Runner | Grot Hauler: carries 15, doesn't build | Boma Rig: hurries what is falling, repairs fast |

- Orcs start with four Scrap Runners like everyone else. Their buildings still fall from the sky without a worker;
  a worker waiting at the mark brings them down faster.
- **Repair:** right-click a damaged building or machine, or press the button. 12 health a second for a fifth of its price.
- **Bio-seed:** may be planted on any visible ground without roots. It spreads roots 8 m by itself, without an
  Elderheart, and gives 1 Ore a second.

## Worldforge

Everything dwarven extractors and beacons bring in also feeds the Clan Stronghold. At 1,500, 4,000 and 8,000 it grows
a level: all dwarven units and buildings take 5% less damage for each.

## Aliens

| | What it does | Where |
|---|---|---|
| Voidlurker | Fast. Half as much damage again to someone with no friend within 5 m | Packs, and the middle |
| Thornbeast | Tough | With a pack, and the middle |
| Nexus Wraith | Shoots 8 m and slows | Wraith camps |
| Hive Swarm | Weak, many; its nest hatches another every 15 s, up to 6 | Nests |
| Aether Ray | Flies, hits flyers and ground around the target | The middle |

Dwarven buildings take the names in the document.

## Left out, with the reason

- Changing keys in the settings: the document lists it for "eventually".
- Travel between planets: the document leaves open how it works.
- Tech Laboratory and Logistics Hub: only in the human picture, not in the documents.

## Balance
Judged by 48 computer matches: every pairing of different races on eight maps (seeds 3 to 10), all ending with a winner.
Wins of 24 each: human 13, elf 13, dwarf 13, orc 9. What it took:

- Dwarven extractors work 25% faster, not 50%, and dwarven units have about 10% more health, not 15%.
- Elves have no health penalty: living off roots is handicap enough. A Seed Carrier costs 25 Ore and 8 s, a Bio-seed has 400
  health, and its roots grow as fast as an Elderheart's.
- Heavies and mechs that fight hand to hand are tougher; the Incinerator reaches 5 m, not 7.
- Computers send no second party after a lost one for 150 s, settle for smaller waves the longer they wait, and look for new Ore
  before the old runs dry.
