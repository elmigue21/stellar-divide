# Stellar Divide --- Keyboard Shortcuts

A reference for the default keyboard controls in **Stellar Divide**,
combining familiar RTS conventions with a custom command layout.

> **Design principle:** Single keys handle common battlefield commands;
> QWERT handles contextual actions and unit abilities; Ctrl + QWERT is
> reserved for civilization-wide special abilities; other Ctrl combinations
> manage saved groups and camera locations.

## 1. Building Action Panel

When a building is selected, its available actions appear in a 3-row,
5-column grid. Each action is assigned to the corresponding key.

  Q   W   E   R   T
  --- --- --- --- ---
  A   S   D   F   G
  Z   X   C   V   B

The 15 slots can be used for building-specific actions, such as
producing units, researching technologies, activating abilities, and
managing building functions.

## 2. Unit Skills and Abilities

  Key   Action
  ----- -----------------------------
  Q     Skill 1
  W     Skill 2
  E     Skill 3
  R     Skill 4 or ultimate ability
  T     Skill 5 or special ability

Not every unit needs all five slots. Unavailable abilities may be hidden
or shown as disabled.


## 3. Civilization Special Abilities

Each civilization has dedicated special-ability shortcuts using
**Ctrl + Q, W, E, R, and T**. These shortcuts are separate from the
unit skill keys and the building action panel. The first ability for
each civilization is assigned as follows:

  Shortcut    Novaris (Humans)    Verdant Collective (Elves)    Ironhold Clans (Dwarves)    Ravager Horde (Orcs)
  ----------  ------------------  ----------------------------  -------------------------  ---------------------
  Ctrl + Q    Rally Beacon        Lifebloom                     Fortress Protocol          Death from Above
  Ctrl + W    Available           Available                     Available                  Available
  Ctrl + E    Available           Available                     Available                  Available
  Ctrl + R    Available           Available                     Available                  Available
  Ctrl + T    Available           Available                     Available                  Available

### Ability Descriptions

- **Novaris - Rally Beacon:** Deploys beacons to coordinate troops
  and rally reinforcements at designated locations.
- **Verdant Collective - Lifebloom:** Activates healing sprouts that
  restore nearby friendly units.
- **Ironhold Clans - Fortress Protocol:** Allows selected defensive
  structures to detach, move, and redeploy at another location.
- **Ravager Horde - Death from Above:** Deploys infantry into enemy
  territory using orbital drop pods.

The remaining four slots per civilization are reserved for possible
future faction abilities. Special abilities may have individual
cooldowns, resource costs, research requirements, or activation
conditions, which can be defined when each ability is implemented.

## 4. Basic Unit Commands

  -----------------------------------------------------------------------
  Key                     Command                 Function
  ----------------------- ----------------------- -----------------------
  M                       Move                    Orders units to move to
                                                  a designated location.

  A                       Attack                  Orders units to attack
                                                  a target or attack-move
                                                  toward a location.

  S                       Stop                    Immediately stops
                                                  current movement and
                                                  actions.

  D                       Defend                  Orders units to defend
                                                  a designated location
                                                  or position.

  X                       Hold                    Keeps units in position
                                                  and prevents them from
                                                  chasing enemies.

  Z                       Patrol                  Orders units to patrol
                                                  between designated
                                                  locations.
  -----------------------------------------------------------------------

**Defend vs. Hold** - **Defend (D):** Units protect a designated area
and can engage nearby enemies. - **Hold (X):** Units remain in position
and engage enemies within their allowed range without pursuing them.

## 5. Army Selection and Management

  -----------------------------------------------------------------------
  Key                     Action                  Function
  ----------------------- ----------------------- -----------------------
  `~`                     Select All Battlefield  Selects all living
                          Troops                  military units
                                                  currently on the
                                                  battlefield.

  Tab                     Cycle Unit Types        Cycles between
                                                  different unit types in
                                                  a mixed selection.

  G                       Guard                   Orders a unit to
                                                  protect another unit or
                                                  building.
  -----------------------------------------------------------------------

### Select All Battlefield Troops (`~`)

Selects all eligible military units owned by the player that are
currently active on the battlefield.

Included: infantry, heavy units, mechs, and aircraft.

Excluded: workers, buildings, units inside transports, garrisoned units,
and units currently being produced.

## 6. Control Groups

  -----------------------------------------------------------------------
  Shortcut                            Action
  ----------------------------------- -----------------------------------
  Ctrl + 1--9                         Assign selected units/buildings to
                                      the corresponding group.

  1--9                                Select the corresponding control
                                      group.

  Ctrl + Shift + 1--9                 Add selected units/buildings to the
                                      corresponding existing group.
  -----------------------------------------------------------------------

### Group Behavior

-   A group can contain military units, buildings, or a combination of
    both.
-   **Ctrl + Number** assigns the current selection to that group,
    replacing its previous contents.
-   **Ctrl + Shift + Number** adds the current selection to the existing
    group.
-   Pressing a group number selects its current members and moves the
    camera to them.
-   If a group contains both units and buildings, all members are
    selected.

## 7. Camera Location Shortcuts

Players can save up to eight camera locations.

  -----------------------------------------------------------------------
  Shortcut                            Action
  ----------------------------------- -----------------------------------
  Ctrl + F1--F8                       Save the current camera location to
                                      the corresponding slot.

  F1--F8                              Jump to the corresponding saved
                                      camera location.
  -----------------------------------------------------------------------

Players can save locations for their main base, expansions, defensive
positions, resource sites, and contested objectives.

## 8. Camera and Map Controls

  -----------------------------------------------------------------------
  Key                     Action                  Function
  ----------------------- ----------------------- -----------------------
  Space                   Center Camera           Centers the camera on
                                                  the currently selected
                                                  unit or group.

  Backspace               Cycle Bases             Cycles through owned
                                                  headquarters and
                                                  expansion bases.

  N                       Next Alert              Moves the camera to the
                                                  location of the latest
                                                  battlefield
                                                  notification.
  -----------------------------------------------------------------------

The minimap can also be used with the mouse to view locations and issue
commands. Its detailed interaction rules can be defined separately.

## 9. Production and Building Management

  -----------------------------------------------------------------------
  Shortcut                Action                  Function
  ----------------------- ----------------------- -----------------------
  B                       Building Menu           Opens the construction
                                                  menu when an eligible
                                                  worker is selected.

  Esc                     Cancel                  Cancels the current
                                                  placement, command, or
                                                  selection mode.

  Shift + Action          Queue Actions           Queues multiple
                                                  production or
                                                  construction commands.

  Ctrl + Action           Repeat Production       Queues multiple copies
                                                  of a unit or research
                                                  action, where
                                                  supported.
  -----------------------------------------------------------------------

## 10. Interface Shortcuts

  Key   Action       Function
  ----- ------------ ---------------------------------------------------
  F9    Objectives   Opens mission objectives and victory conditions.
  F10   Game Menu    Opens the game menu.
  F11   Scoreboard   Displays player statistics and match performance.
  F12   Help         Opens the shortcut and command reference.

## 11. Quick Reference

-   **Building actions:** Q W E R T / A S D F G / Z X C V B
-   **Unit skills:** Q W E R T
-   **Civilization special abilities:** Ctrl + Q W E R T
-   **Basic commands:** M Move, A Attack, S Stop, D Defend, X Hold, Z
    Patrol
-   **Army management:** `~` Select all battlefield troops, Tab Cycle
    unit types, G Guard
-   **Control groups:** Ctrl + 1--9 assign, Ctrl + Shift + 1--9 add,
    1--9 select
-   **Camera locations:** Ctrl + F1--F8 save, F1--F8 recall
-   **Camera/map:** Space Center camera, Backspace Cycle bases, N Next
    alert
-   **Production:** B Building menu, Shift + Action Queue, Ctrl + Action
    Repeat where supported, Esc Cancel
-   **Interface:** F9 Objectives, F10 Game menu, F11 Scoreboard, F12
    Help

## 12. Control Design Notes

-   The building action panel uses a consistent 3 × 5 keyboard grid
    across all civilizations.
-   Unit abilities use QWERT, with available abilities determined by the
    selected unit.
-   Civilization-wide special abilities use Ctrl + QWERT and are kept
    separate from unit skills and building actions.
-   The same contextual key may perform different actions depending on
    the current selection. For example, `D` is Defend for units and may
    be a building action when a building is selected.
-   Control groups can contain units, buildings, or both.
-   The `~` selection command includes only eligible military units
    currently on the battlefield.
-   Some proposed shortcuts may need reassignment during implementation
    to avoid conflicts with operating-system shortcuts, keyboard
    layouts, or other game commands.
-   All controls should eventually be remappable in the game's settings.

## 13. Future Considerations

The following details can be refined during implementation and
playtesting:

-   Exact behavior when a control group contains destroyed or
    unavailable units/buildings.
-   Whether camera locations are saved per player, per match, or persist
    between sessions.
-   Whether queued commands use Shift for all command types or only
    supported actions.
-   Detailed minimap interactions.
-   Final key assignments for commands that conflict in particular
    selection contexts.
