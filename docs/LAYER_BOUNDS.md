# Layer bounds (the avatar is layers)

Jon (Dec 2): *"Remember to try and create bounds for the limbs and attire since it's essentially layers. We should think about these boundaries so we limit the overlapping."*

The puppet is a stack of painted pieces. Every place two pieces meet is a **seam**: one piece is on top and takes over, the one underneath must stay inside its bound there. When a piece crosses its bound we get the flaws Jon has spotted: the point on the outer knee, the wrist separating, the shoulders above the jersey, arms slipping under the jersey. This map lists every layer and every seam, and `tools/qa/bounds.py` checks all of them on every drill (playbook #27).

![Layers and seams](img/layer_bounds.png)

*Each colour is one layer, as it owns pixels on screen (made by the check itself: every layer drawn as a flat colour). White lines are the seams, numbered as in the table. Two-hand drills shown; one-hand drills have 22 layers (no front copies or elbow caps).*

## Layer order (back to front)

head (+neck) · hair · armholes (pitL/R) · elbow caps and discs · upper arms (+stretch parts) · thighs (shorts legs) · shins (socks) · feet (shoes) · hips (shorts waist) · torso (jersey) · upper-arm front copies (two-hand drills, so a reaching arm is in front of the jersey) · wrist caps · forearms · hands (+thumb)

Caps and discs sit **under** the pieces they join and only show where those pieces are see-through, so they never cover the painting.

## Seams

"Reach" = how far past the seam the lower layer still shows on screen, in rig units (about 1 unit = 1.5 in on the player). Negative = it stops short of the seam. Limit = the furthest any approved drill reaches (Dec 2) + 0.5 units.

| # | Seam | On top (takes over) | Bound kept by | Normal reach today | Reach (all 8 drills) | Limit |
|---|---|---|---|---|---|---|
| 1 | knee: thigh (shorts leg) stays inside the shin | shin (13/14) over thigh (11/12) | `KNEE_TUCK` in `tools/avatar/cut.py` pulls the thigh's edge inside the leg outline below the knee; the shin is solid from just below the knee | the shorts hem corners hang a little past the knee pivot | 3.09 to 3.67 | 4.2 |
| 2 | ankle: shin (sock) stays inside the shoe | foot / shoe (15/16) over shin (13/14) | the shoe is drawn over the sock; the sock shows only in the shoe's opening | the sock in the shoe opening | 3.83 to 3.83 | 4.3 |
| 3 | hip: thigh top stays under the shorts (outside) | shorts waist (17) and jersey (18) over thigh (11/12) | thighs are drawn under the waist piece; the outer side of the thigh top never shows above the hip line | never reaches the hip line (stays 2.5-3 units below) | -3.09 to -2.55 | -2.0 |
| 4 | elbow: upper arm stays inside the forearm | forearm (24/27) over upper arm (9/10) | the forearm's top is feathered over the upper arm; `elbowDisc` (and `elbowCap` on reaching drills) underneath | the upper arm's end shows a little past the elbow on deep bends (In-and-Outs most) | 0.19 to 2.54 | 3.0 |
| 5 | wrist: forearm ends inside the hand | hand (25/28) over forearm (24/27) | the forearm ends at the wrist (`cut.py`), `wristCap` underneath fills the bend | under half a unit | 0.31 to 0.4 | 0.9 |
| 6 | armpit: armhole stays inside the jersey | upper arm (9/10) and jersey (18) over the armhole (3/4) | the dark armhole piece only fills the inside of the jersey's arm opening | touches the edge on the crossover catch | -2.71 to 0.13 | 0.6 |
| 7 | neck: neck stays inside the collar | jersey collar (18) over head + neck (1) | the head is drawn first; the collar covers the neck base | never reaches the shoulder line (9 units above) | -9.51 to -9.0 | -8.5 |
| 8 | waist: shorts top stays under the jersey | jersey (18) over shorts waist (17) | the jersey hangs over the waistband; the shorts show only below the hem | closest on Ankle-Low's deep lean (0.2 below the line) | -2.78 to -0.24 | 0.3 |

## Bounds kept by other checks

| Bound | Check |
|---|---|
| The top of the upper arm stays below the jersey strap (shoulder slopes away) | `shoulders` (#26); the shoulder pivot sinks on deep leans (`CAP_TOP`, `APPROVED_LEAN` in `avatar.js`) |
| Working arms stay in front of the jersey and shorts | `arm_hidden` (#24); front copies of the upper arm on two-hand drills |
| No point, see-through wedge or seam line at knees, elbows, wrists | `spurs` (#25) |
| Nothing that was hidden behind another piece in the painting shows | `fake` / filler (`check.py`) |
| Pieces stay near the angle they were painted at | rig limits (`check.py`) |

## The head is a swappable slot

Jon (Dec 2): *"We have to be aware though that the head will change given our future installments of features such as a generated image to illustration."*

So no body bound depends on today's head. The neck seam (#7) is set by the jersey collar, not the head, and a new head is held to this contract instead (`head_slot` in `tools/qa/bounds.py`, run in every review):

| Contract | Why | Today's head | Limit |
|---|---|---|---|
| The neck reaches under the collar | A short neck leaves a gap above the collar when the head nods and leans | 12-13 units under | at least 2 units at its shallowest |
| No background between the neck and the collar opening | A narrow neck leaves see-through slivers at the sides of the collar | 1-8 px (soft edges) | at most 20 px |
| Head size matches the body | Keeps the body's proportions (and every bound measured with them) true | 61.2 units, hair top to neck base | within ±10% |

What a new head needs (photo → illustration feature, avatar locker):
1. A transparent head image facing front, lit like the body (top left), in the same painted style.
2. The neck extended straight down under the collar, as wide as the neck itself (what `cut.py` does today for the painted head: `neck_ext`).
3. The hair as its own piece on top, cross-faded with the head through the bangs (so the small hair bounce never shows a seam).
4. Aligned on the neck pivot (the point where the neck meets the collar) and scaled to today's head height.
5. Run the review: `head_slot` and `bounds` must PASS on every drill before it ships.

## Adding a new piece (attire from the locker, a new move)

1. Decide its **slot** in the layer order (which piece is under it and which is over it) and its **parent joint** (it moves with that limb).
2. Decide its **seams**: where it may show, and which piece takes over at each edge. Write them in the table above.
3. Add a line to `RULES` in `tools/qa/bounds.py` for each seam (layer, seam pivot, the direction it must not cross, limit).
4. Build the art and rig so it stays inside: cut it short of the seam or tuck its edge inside the piece on top (like `KNEE_TUCK`), and put a cap underneath where two pieces bend against each other.
5. Run the review (`tools/qa/review.py`); `bounds` must PASS. If a limit has to grow, look at the debug picture first (`python3 tools/qa/bounds.py <drill> --debug <phase> --out x.png` paints out-of-bounds pixels white) and only raise it if what shows is meant to show.

Examples ahead: a **headband** sits over the hair and head, under nothing; it must stay inside the hair/head outline. A **wristband** sits over the forearm and under the hand; it must end inside the hand at the wrist seam. **Arm sleeves** follow the upper arm and forearm with their own elbow seam. **New shoes** replace the feet layer and keep the ankle seam (the sock only in the opening).


## Gear slots (Dec 3: front and back share one slot map)

Jon (Dec 3): everything must stay compatible with future add-ons: shoe styles, socks, leg sleeves, undershirts, headbands, ball styles, court and hoop changes, and more. So the body never has gear painted in; every add-on drops into a named slot.

- **Same slot names on both views** (`GEAR_SLOTS` in `js/components/avatar.js` and `js/components/avatarBack.js`). An add-on ships as a **front + back pair** and works in the drills and the shot game.
- **Each slot lives inside the piece it moves with**, so gear poses for free. Gear art is painted on that piece's own canvas (same size and frame as the piece's webp; `gearImage(href, piece)`), then cut with the piece's own seam ramps so its edges fade exactly where the limb's do.
- **Depth:** `under` draws before the piece, `over` after, in the listed order; `replace` swaps the piece itself (shoes).

| Slot | Piece (moves with) | Depth | Rule |
|---|---|---|---|
| headband | hair (front) / head (back) | over | stays above the ears; never past the hair's outline |
| undershirt | torso | under | shows only at the collar and armholes |
| undershirtSleeveL/R | upper arm | over arm sleeve | the jersey strap covers its top |
| armSleeveUpperL/R, armSleeveForeL/R | upper arm, forearm | over | ends inside the elbow and wrist seams (bounds #elbow, #wrist) |
| wristbandL/R | forearm | over | ends at the wrist seam; never on the hand piece |
| legSleeveThighL/R | thigh | over | **starts below the shorts hem** (the thigh piece carries shorts fabric) |
| legSleeveShinL/R | shin | over | ends at the knee seam on top, the sock line below |
| socksL/R | shin | over sleeve | covers the painted sock fully; bottom hidden under the shoe |
| shoesL/R | foot | replace | same pivot and sole line as the default foot (floor contact) |
| jerseyPatch | torso | over | inside the jersey, clear of the number and name |
| ball | whole figure | behind body (back view) / ball slot (front) | any style must match the default's size and centre |

Scene-level swaps (court, hoop) are not body slots: the court is one backdrop image per view, the hoop is drawn in the court's perspective, so a new court keeps the camera (floor line, hoop position) of the one it replaces.

**Before any gear ships:** render it on every drill and every shot pose, run `bounds`, `spurs` and the seam checks with the gear on, and look at it zoomed on the joints. Known gap: on the blended-arm drills (high catches) the dribbling upper arm is drawn by `upperArmMarkup`, which has no slots yet. Add them there before the first arm sleeve or undershirt sleeve ships.
