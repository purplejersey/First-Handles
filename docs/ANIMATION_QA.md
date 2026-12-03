# Animation QA: the eye test (started Dec 1)

Every chat that touches the drill animation follows this playbook **before Jon sees anything**. Jon should not be the one finding animation problems. An automatic PASS is only half the review; the other half is scoring the eye-test items below by looking.

## How to run it
1. `python3 tools/qa/review.py <drill>` for every drill the change could touch (a rig or art change touches all of them: `one-hand-dribble float pound-float in-out`). Takes about 3 minutes per drill.
2. Read `/tmp/review_<drill>/report.txt`. The art checker's VERDICT must be PASS. FEEL lines: FAIL blocks; WARN needs a written reason.
3. Open the pack and score `/tmp/review_<drill>/eye_test.md` item by item, PASS or FAIL, from:
   - `keys.png` (12 frames, both hands)
   - `joints.png` (3× zooms of shoulder, elbow, wrist, hip and knee, worst frames first)
   - `realsize.png` (the real app at phone, laptop and TV sizes, 1:1 pixels: what Jon sees)
   - `colors.png` (three team colour schemes)
   - `clip.mp4` (real speed wide, then **half speed** close, both hands; watch the half-speed part twice)
4. Fix what fails, following "Animation rules learned" in `BRIEF.md`. **Stopping rule:** after about three failed variants of one idea, revert to the last accepted state, log the problem with what was tried and the next real idea in the Fixes & tweaks queue, and move on.
5. Show Jon only work that passes. Tell him in a few lines: what you found and fixed yourself, what's left and why, plus the clip. Ask for a thumbs up or down.

## Closing the loop (the most important rule)
When Jon points out a problem this playbook missed: **before fixing it**, add it below as a new check (automated in `tools/qa/` if it can be measured, otherwise an eye-test item with exactly where and how to look). Then fix it. The same kind of problem must never reach him twice. Log the new check with a date.

## What a great result looks like (judge against this, not just "no errors")
A smooth, painted 2D character who is clearly Jon's son, moving like a real kid dribbling with an NBA Street feel: confident, a little stylized, punchy.
- **Feels like one body, not a paper puppet.** No piece ever separates, slides, bends like rubber or shows what was behind it. Clothes hang and move with the limb they're on.
- **Painted look is kept at every size.** Edges are clean and soft like the painting: no jaggies, fringes or shimmer on a phone, a tablet, a laptop or a TV through the PC.
- **The ball has weight.** It accelerates into the floor, squashes, pops off quickly, and slows into a hand that rides it, so it never "sticks" to the hand.
- **The body plays along.** Knees and hips bob on every dribble, the head stays steadier than the torso, the free arm balances, and nothing moves at a constant robotic speed.
- **It teaches the move correctly.** Hand position, wrist turn and ball path match how coaches teach the drill, so a kid copying it learns the right thing.

## Jon's complaints so far, as checks
Auto = measured by `tools/qa/` (name in report.txt). Eye = scored in eye_test.md.

| # | Jon saw (date) | Check | How |
|---|---|---|---|
| 1 | Puppet pieces sliding apart (Nov 28) | Joints stay closed, no gap or overlap jump at any phase | Auto: art `holes`; Eye item "joints closed" |
| 2 | Shorts slide, leg shows like a loincloth (Nov 28) | Shorts hem and legs stay attached; no skin above the hem | Auto: `holes`, `fake`; Eye item "clothes follow the limb" |
| 3 | Warping, lumps, bubbles (Spine attempt, Nov 28) | Pieces only move rigidly or foreshorten a little; no bulges | Auto: rig `upperStretch`, `forearmStretch`, `thighSquash`; Eye item "no rubber or lumps" |
| 4 | Jagged edges on socks, legs, knees, shoulders (Nov 28) | Outlines smooth at real size | Auto: `rough`; Eye item "clean edges at real size" (realsize.png) |
| 5 | See-through forehead (Nov 28) | No see-through spots inside the body | Auto: `holes` (two-background test) |
| 6 | Sock tabs beside the shoes (Nov 28) | Nothing sticks out of the silhouette | Auto: `rough`; Eye joints.png knee/foot |
| 7 | Too much elbow separation; elbow dent (float, Nov 28) | Elbow reads as one round joint at every bend | Auto: `fake`; Eye item "joints closed" (elbow zooms) |
| 8 | Motion too basic (Nov 24) | Body reacts to every dribble, eased timing everywhere | Auto: `body`, `robotic`; Eye item "feels alive" |
| 9 | Arm tucks behind the jersey when crossing (Nov 29) | The arm crossing in front draws in front of the jersey | Eye item "layering right in every pose" |
| 10 | Jersey sits in front of the top of the shoulder (Nov 29) | Strap/arm overlap matches the painting | Eye joints.png shoulder at the inside frames |
| 11 | Shoulder rotates and pops up above the jersey (Nov 30) | Upper arm stays near its painted angle | Auto: rig `shoulderTwist` ≤ 38° |
| 12 | Jersey stripe lies over the arm (Nov 30) | No trim colour on top of the arm | Eye joints.png shoulder; colors.png with a light trim |
| 13 | Ball path awkward, not a fluid V (Nov 29) | No sudden turns while the ball is in the air | Auto: path `worstTurnDeg` ≤ 5° |
| 14 | Arm should cross further; wrist curves down at the inside (Nov 29) | The pose matches the coaching reference for the drill | Eye item "teaches the move right" |
| 15 | Wrong hand drawing / hand order / palm direction (Nov 29) | Right-handed art on the right hand, swaps in coaching order, palm/thumb as taught | Eye item "hands right" (keys.png, both hands) |
| 16 | Numbers must follow the player's colours (Nov 28) | Every coloured part follows the team colours | Eye colors.png (3 schemes) |
| 17 | Fingertip specks, wrist shard, wrist seam (Nov 28-30) | Hand joins the forearm cleanly; no specks between fingers | Eye joints.png wrist |
| 18 | Ghosting through fades (Nov 29) | No half-see-through layer showing another piece | Eye item "no ghosts"; Auto `holes` |
| 19 | Elbow snaps at full reach (found Dec 1 by the new checker) | No joint jumps in a single moment | Auto: `pops` |
| 20 | (Dec 1, found building Crossovers) Rig limits only measured the left arm | Two-hand drills: both arms stay inside the limits | Auto: `rig()` takes the worst of both arms when the motion has `twoHands` |
| 22 | (Dec 1, Crossovers) Joint zooms only showed the left arm | Two-hand drills: the right arm's shoulder, elbow and wrist get zoomed too | Auto: `joints()` adds them; review.py puts them in joints.png |
| 23 | Crossovers: the catching hand catches and flows with the ball too late (Jon, Dec 2) | The catching hand moves with the ball through the last quarter-bounce before it touches it; it reaches for the ball instead of arriving just in time | Auto: `meet` (direction match between hand and ball never below 0; approved drills 0.2-1.0, the rejected crossover -1.0) |
| 24 | Low crossover: the arms slip under the jersey and shorts (Jon, Dec 2) | The arm(s) handling the ball are never covered by the jersey, shorts or legs (only the top of the shoulder sits under the strap, by design) | Auto: `arm_hidden` paints the working arms flat green and counts arm pixels that don't come out green (approved drills 0-70 px, under the shorts 0-19; the rejected Low 1158 / 474) |
| 25 | A tiny point pops out on the outer knee, on every drill; where the inner wrist bends, the wrist separates and isn't smoothed out (Jon, Dec 2) | Knees, elbows and wrists bend as one smooth limb: nothing sticks out of the outline, no see-through wedge in the bend, no see-through line across the joint | Auto: `spurs` draws only each joint's own pieces, measures exact coverage (over black and white) and compares the outline with a smoothed copy: **point** = how far the outline sticks out (knee limit 1.5 px at 2×; the old knee point was 2.2-3.0, fixed 1.0), **notch** = see-through wedge area (limit 40; old wrists 40-209, fixed 5-31), **seam** = see-through line inside the limb (limit 20; old wrists/elbows 52-216, fixed 0). The wrist only counts its forearm side, so the natural thumb crease doesn't flag. |
| 26 | The shoulders poke out above the jersey during the low leaning drills (Jon, Dec 2) | A shoulder slopes down from the jersey strap into the arm; it never sits level with or above the strap like a shelf | Auto: `shoulders` (`shoulder_drop`): per side, how far the top of the visible upper arm sits below the top of the strap beside it (approved drills 2.5-6 CSS px; the rejected Ankle-Low and Crossovers Low -4 to -1.5; pass ≥ 2) |
| 27 | The avatar is layers: create bounds for the limbs and attire so we limit the overlapping (Jon, Dec 2) | Every piece stays inside its bound at every seam; the piece on top takes over cleanly | Auto: `bounds` (`tools/qa/bounds.py`): one render with every layer a flat colour shows which layer owns each pixel; for each seam in `docs/LAYER_BOUNDS.md` (knee, ankle, hip, elbow, wrist, armpit, neck, waist) it measures how far the lower layer still shows past the seam. Limits = furthest any approved drill reached (Dec 2) + 0.5 units. Debug: `bounds.py <drill> --debug <phase> --out x.png` paints out-of-bounds pixels white. New attire or moves add their seams to the map and to `RULES` first. The head is a swappable slot checked by `head_slot` (neck under the collar ≥ 2 units, no collar gap, head size ±10% of 61.2 units), so a generated head can replace today's. |
| 28 | Back view (shot game): every frame matters; seams must never open as the pieces move (Dec 3, found by looking: a slit along the old strap line, notches at the shoulder, a block under a raised arm, stray strands, an arm hovering a hairline off the jersey) | No see-through spot inside the figure's outline on any frame of the jump shot | Auto: `tools/qa/back_check.py` renders every frame of `shot_studio.html` (gather + shot, 30 fps) over black and over white; exact coverage finds see-through pixels inside the outline. Only thin spots count (≤ 3 px half-width): a wide enclosed area is a real gap between limbs. Fails if a frame is over 6 px and worse than `tools/qa/back_baseline.json` (+4) — the accepted Dec 3 residue (hairline specks on the jersey's soft side edge, ≤ 25 px at 2×). Maps: `worst.png`, `all_spots.png`. Also `tools/qa/back_reassemble.py` (pieces back at rest vs the painting). |
| 29 | Back view: "the arms seem to flap around randomly, especially the off hand" (Jon, Dec 3) | Each arm makes one clean move per phase of the shot; nothing whips round or waves back and forth | Auto: `tools/qa/back_motion.py` samples every frame (60 fps) and, per arm segment, measures the largest **turn** in one frame and **wobble** (direction reversals after a swing > 6°). Flapping version: the off forearm whipped 71°/frame (an angle written -170 then 175 blended the long way round), the shooting arm flipped 105°/frame coming down, 5-7 reversals per segment. Fixed: ≤ 16°/frame, ≤ 3 reversals. Limits: turn 18°/frame, wobble 3. Rules: write angles continuously; keys that skip a field get it from the keys either side (they used to copy, freezing one arm then snapping it). |
| 30 | "The off hand still flares out a bit more than what a natural shot looks like. Also, the shooter loads up his shot before he moves his body or arms like a catapult ... it needs to be a fluid motion: he begins with the ball from his hip ... jumps slightly and releases at the top" (Jon, Dec 3) | One fluid shot from the hip to a release at the top of a small jump; the off hand comes down close to his body | Auto (in `back_motion.py`): **flare** = how far the off wrist swings outside its shoulder after the release, in head widths (was 1.44, now 0.60 = the guide hand raised beside his head at the release; limit 0.6); **stall** = the longest near-stop before the release (whole-body speed < 25% of the median; was 0.32 s waiting at the set point, now 0; limit 0.08 s). The motion check follows the studio's `playPlan`, the frames the game plays. |
| 31 | Jon's jump-shot spec (Dec 3, with his eight-pose target sheet; frame labels at 60 fps) | Hip gather, continuous lift, release near the apex, wrist flick toward the hoop, cushioned landing | Auto (`back_motion.py` spec): **lane** 0040-0056 right wrist x spread ≤ 0.45 head widths (0.04); **flick** 0052-0060 fingertips over the wrist ≤ 0.2 (0.00), wrist above elbow, elbow within a head width of the head (0.56); **release** right elbow ≥ 160° (175), left wrist ≥ 0.5 head widths below the right (0.78), left elbow bent ≤ 160° (98); **landing** right wrist above eye level at first contact, pelvis drop ≥ 10 after (14); **jump** elbow/wrist ≤ 9 units/frame vs its shoulder (8.4). Arms that swing forward toward the hoop use a negative 2D length (through the shoulder point, flipped along the arm), not a sideways angle sweep; short segments (< 35% length on screen) skip the turn measure. Side-by-side with Jon's eight poses: render the studio at frames 0, 16, 28, 36, 46, 52, 64, 96. |
| 32 | Review of shot_reel4 (Jon, Dec 3): legs finish the dip before the ball lifts; takeoff and landing read as standing; the guide hand leaves the ball; the release hand stays open too long; one ball at separation, no pop | Ball and hips rise together; heels peel before takeoff and the pelvis keeps sinking after contact; the guide hand rides the ball until it peels; a compact flick within a few frames; the ball rolls off the fingertips onto its flight | Auto (`back_motion.py` review): **sync** ball vs waistband rise F16-F32 (lag 0 frames); **legs** feet planted while grounded (0.0), heel up by F36, max lift ≥ 14 (16.5), pelvis sinks ≥ 3 frames after contact (5); **guide** hand-to-ball gap F20-F41 ≤ 4 (0.0); **flick** compact by 2 frames after release. Auto (`shot_handoff.py`): held ball's last screen step vs the flight's first: ratio 0.4-2.5 (1.19), turn ≤ 35° (5°), size ≤ 6% (2.2%); the last 4 frames before release blend the held ball onto the flight path traced back in time. Look: legs-only strip (arms and ball hidden), game-size strip F38-F52. Found by looking: the guide upper arm's torso-side edge (dark painted outline + blocky skin extension) showed once the arm swung forward → `cut_back.py` folds the outline strip into the fill and rounds the edge. Real air between head, raised arm and ball (F36-F44) is baselined, not a hole. |
| 33 | "The off hand needs to go up with the follow through flick of the shooting hand. It also doesn't need to retreat outwardly with the bent elbow. It needs to have a more natural flow as it comes down" (Jon, Dec 3) | The guide hand rises with the flick and holds beside his head; it lowers like an arm coming down in front of the body (elbow along the shoulder line, hand passing in front of his chest, hidden by the jersey), then settles at his side | Auto (`back_motion.py` follow): **rise** guide wrist climbs ≥ 0.25 head widths after the release (was 0.0, now 0.34); **up** above eye level through the flick hold F48-F58 (was 42 below, now 3.8 above); **tuck** raised elbow ≤ 0.35 head widths outside the shoulder (was 0.79 = the chicken wing, now 0.03); **descent** wrist only goes down on screen (climb ≤ 0.5/frame), turns sideways at most once, 2nd difference ≤ 2.5 vs the shoulder (was 3.68, now 1.64). **Wobble** now counted per phase: ≤ 3 up to the release, ≤ 2 after (up-then-down is one move per phase, not a wave); the move out of the release frame belongs to the follow-through. Keys F60-F96 come from `tools/motion/guide_follow.py` (a path, not hand-tuned angles: by angle the forearm flipped while short and the hand spun 52°/frame). Found along the way: keys filed out of time order sampled garbage twice → `shotMotion.js` now refuses to load out-of-order keys. Look: follow strip F45-F96 at 3x and at game size. |
| 21 | (Dec 1, Crossovers) A hand slowing to a fraction of the ball's speed the moment it lets go | A hand leaves the ball at the ball's speed and eases to a stop | Auto: `pops` on the other hand (the left hand's contact edges are masked; the mirrored right hand's are not) |

## Render-quality checks
| Check | Why | How |
|---|---|---|
| Screen pixels vs. source pixels (`density`) | Art stretched over more screen pixels than it has looks soft; art shrunk a lot (below ~0.3) can shimmer as it moves | Auto, in the real app at phone, phone sideways, tablet, laptop, 1080p TV and 4K TV (Windows at 200%). Pass: stretched ≤ 1.25, shrunk ≥ 0.3 |
| Smoothing settings (`smoothing`) | `image-rendering: pixelated/crisp-edges` or `shape-rendering: optimizeSpeed` makes jaggies | Auto: computed styles on the drill SVG and every image |
| Edge halos and fringes | Old background colour left in soft edges shows as a pale or coloured line | Auto: art `halo` (2×); Eye realsize.png on the real court |
| Sub-pixel shake (`jitter`) | Pieces wobbling a fraction of a pixel each frame read as shimmering | Auto: a joint's acceleration flipping back and forth with a visible size |
| Pops (`pops`) | A joint jumping in one moment (solver locking, a switch, a clamp) | Auto: acceleration spikes away from bounces and catches |
| Loop seam (`seam`) | The loop's end must flow into its start | Auto |
| Frame cost and pacing (`cost`, `pacing`) | Dropped frames make motion stutter on slower phones/tablets | Auto: pose time with a 4× slower CPU (pass ≤ 6 ms) and real frame gaps in the app (≤ 5% long) |
| Time-based motion | Speed must not depend on the screen's refresh rate (60 vs 120 Hz) | The clock advances by elapsed time in `drillAnimation.js` (`(t - last)`); re-check if the engine changes |
| Half speed | Problems hidden at full speed show at half speed | Eye: the half-speed part of clip.mp4 |

## Motion-feel checks
| Check | How |
|---|---|
| Weight on bounces (`bounce`) | Auto: the ball is at its fastest going into the floor (≥ 0.6 of top speed, still speeding up), squashes (≤ 0.93) and leaves quickly (≤ 12% of the loop on the floor) |
| Catching hand meets the ball early (`meet`) | Auto: through the last quarter-bounce before contact, the catching hand never moves against the ball |
| Ease in and out of catches (`catch`) | Auto: hand and ball move together where contact starts and ends (relative speed ≤ 0.35 of the ball's top speed) |
| Nothing at constant robotic speed (`robotic`) | Auto: no stretch longer than 10% of the loop at an unchanging speed for the ball, hand, torso or head |
| Body reacts to the ball (`body`) | Auto: torso bobs ≥ 0.8 units at the dribble's beat; head bobs no more than the torso; the free hand moves |
| Arms stay in front of the jersey and shorts (`arm_hidden`) | Auto: working arms painted flat green; any covered arm pixel outside the shoulder strap counts |
| Hands really meet the ball (`hand_meets`) | Auto, from real pixels: while holding, no gap (≤ 1.5 px) and no sinking (≤ 0.45 of the ball's radius) |

## Eye-test items (copied into eye_test.md on every review)
- [ ] Joints closed: no gap, seam or jump at shoulder, elbow, wrist, hip or knee in any zoom (joints.png) or at half speed; no point on the outer knee, no wedge in the inner wrist or elbow bend (`spurs`)
- [ ] Clothes follow the limb: shorts, hem and jersey stay attached, no skin or filler showing (keys.png, half speed)
- [ ] No rubber or lumps: limbs never bend, bulge or stretch like rubber (half speed)
- [ ] Clean edges at real size: no jaggies, halos or fringes on phone, laptop or TV (realsize.png)
- [ ] Layering right in every pose: the arm in front when it crosses, strap over the shoulder as painted, no trim over the arm (keys.png, joints.png)
- [ ] No ghosts: nothing half-see-through showing another piece (joints.png, half speed)
- [ ] Hands right: correct hand drawing for each side, hand meets the ball, wrist joins cleanly (keys.png, joints.png wrist)
- [ ] Ball has weight: fast into the floor, squash, quick pop, slows into the hand (clip at half speed)
- [ ] Feels alive: knees and hips bob, head steadier, free arm balances, nothing robotic (clip)
- [ ] No shimmer or shake: edges and pieces hold still where they should (clip, realsize.png)
- [ ] Team colours: every coloured part follows all three schemes, numbers included (colors.png)
- [ ] Teaches the move right: matches the coaching reference for this drill (BRIEF course plan)
- [ ] Looks like the target: smooth painted 2D, clearly Jon's son, NBA Street feel (see "What a great result looks like")

## Log of new checks
- Dec 1: playbook created; added `tools/qa/feel.py` (pops, jitter, seam, robotic, bounce, catch, body, hand_meets, density, smoothing, cost, pacing), real-size screenshots and the eye-test score sheet in `review.py`. First finds: the elbow snapped at full reach on every drill (fixed with a soft reach limit), and the pieces were cut at 75% of the painting's resolution, so they looked soft on a 4K TV (now full size).
- Dec 1: added #20 (both arms checked in two-hand drills) and #21 (no speed drop at release), both from building Crossovers; #22 (right-arm joint zooms in two-hand drills).
- Dec 2: added #23 `meet` from Jon's note that the crossover's catching hand was late.
- Dec 2: added #27 `bounds`, the layer bounds map (`docs/LAYER_BOUNDS.md`); its first seam lines flagged normal anatomy on approved Pounds (shoulder top, shorts hem, sock in the shoe opening, crotch corners), so the shoulder went to #26 and the limits came from measuring all drills.
- Dec 2: added #26 `shoulders` from Jon's note on the low leaning drills. Cause: a forward lean squashes the torso on screen but not the top of the upper arm.
- Dec 2: added #25 `spurs` from Jon's notes on the outer-knee point and the wrist separating. Its first try (shaving the outline) was blind to the knee step and missed the wrist wedge; it now uses exact coverage and draws only each joint's pieces (a hand on the knee doesn't count), and it was proven on the old art first (knee 2.2-3.0 → 1.0 after the fix).
- Dec 2: added #24 `arm_hidden` from Jon's note that the Low crossover's arms slip under the jersey and shorts. Its first version miscounted skin over skin (a hand on the knee) as covered; fixed by painting the arms flat green.
