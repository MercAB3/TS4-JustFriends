# Just Friends Means Just Friends

A script mod for The Sims 4 that stops ex-partners from becoming partners again after you reload or travel.

> **AI disclosure:** Claude, Anthropic's AI, found the cause of this bug and wrote all of the code in this repository, including this README. I directed the work and tested the mod in my own game. Anthropic hasn't reviewed or endorsed this mod.

## The bug

The game records a partnership in two places: the Romantic Partners status you can see, and a hidden saved list on each Sim (`steady_sim_ids`). "Ask to Just Be Friends" removes the status but leaves the list alone. On the next load, the game reads the list and can make the two Sims partners again.

A normal breakup leaves the same entry behind, but the Broken Up status hides it.

## What the mod does

- Clears the saved entry for both Sims when a Partner, Engaged or Promised status is removed.
- Does the same when you delete a whole relationship involving a Sim from a household you play.
- Leaves the game's own housekeeping alone, such as trimming old relationships between unplayed Sims.
- Doesn't change romance scores or decay.

## Install

1. Put `MercAB3_Partner Fix.ts4script` in your `Mods` folder, no more than one subfolder deep.
2. Turn on **Script Mods Allowed** in Game Options and restart the game.
3. Back up your save, then run the cleanup below once. Leftovers saved before you installed the mod can still bring old partners back.

## Commands

Open the cheat console with Ctrl+Shift+C.

| Command | What it does |
| --- | --- |
| `mercab3.partners` | Lists the active Sim's saved spouse, fiancé and partners, and flags stale entries |
| `mercab3.partners_cleanup` | Lists stale partner entries for every Sim. Changes nothing. |
| `mercab3.partners_cleanup true` | Removes those entries. Save the game afterwards. |

## Compatibility

- Made for game version 1.130.87. Designed for the base game, with no packs required.
- [Romance Fix](https://www.curseforge.com/sims4/mods/romance-fix-romance-drops-after-loading-a-save) by LetMeFixSims_aparateq also covers this bug, along with a separate Lovestruck romance fix, and its author described the same cause first. Use one or the other, not both.

## Build

You need Python 3.7, because the game can't load bytecode from other versions.

```
py -3.7 build.py
```

The mod and the release zip are written to `dist`. The game's own scripts aren't needed to build and aren't included here.

## How it works

The mod wraps two functions in the game's scripts, always calling the original first:

- `BidirectionalRelationshipData.remove_bit`, which every single status removal goes through.
- `RelationshipService.destroy_relationship`, because deleting a whole relationship skips the function above.

It then calls the game's own `SimInfo.update_steady_sim_ids(other_id, False)`, which also removes the family tree link.

## License

[GNU Affero General Public License v3.0](LICENSE). You can use, change and share this code, but if you distribute a modified version you must share its source under the same license.

---

This mod is not affiliated with or endorsed by EA or Maxis.
