# First Handles: Beta v1 Brief

The living record of decisions for the dribbling game. Read this at the start of every work session instead of working out the context again. Agent rules are in `AGENTS.md`.

> **Handoff note (Nov 25, 2026):** This brief was kept in a claude.ai project while Claude built Chunks A–C2 and the streetball pass. It now lives here in the repo, and this copy is the source of truth for Codex and any other agent.

## How we work
- **Own the module.** Carry routine, reversible decisions through implementation and verification. Ask Jon when a choice changes what players are taught, changes the visual direction substantially, or needs release approval. Share one review-ready preview per milestone and note the important choices.
- **Make the game feel great.** Treat the illustrated avatar, streetball presentation and fluid, natural motion as core quality goals. Before review, check both hands at full and half speed. Scrub the catch, release, floor contact and any joins between moves. Look for collapsing shoulders, separated joints, foot sliding, ball drift and sudden speed changes. Check readability on a phone in portrait and landscape.
- **Hand off at module boundaries.** Before switching chats, show Jon the next goal, quality bar, guardrails, approved work, local and public status, and open checks. Wait for his go-ahead. The next chat reads this brief first and works from the same standards.
- **Step by step.** Short replies, one topic at a time, with room for Jon to jump in. Don't get ahead of him.
- **Move fast, fill in blanks (Jon, Nov 25):** "expedite… instead of getting stuck on minute details. Fill in a lot of blanks that we can go back and fix later." Make sensible calls, list the blanks you filled, keep going. Polish comes later.
- **Work in chunks.** Each chunk is one focused task with a clear end. Finished chunks aren't reopened; later changes are new tasks and get recorded here.
- **Changing or adding features mid-way:** small fixes get done in the current task. If one would derail it, it goes in the **Fixes & tweaks queue**. Bigger features get decided with Jon first, then built as their own task or folded into the polish chunk.
- **Side ideas go to "Later modules"** instead of being explored on the spot.
- **Small, targeted edits** to code, never full rewrites.
- **Placeholders first, art later.**
- **GitHub:** the agent handles the repo (commits, pushes). Jon only does setup clicks and device testing.
- **Don't push until Jon approves** the preview. Pages deploys from `main`.
- **Always give the live link after every push:** https://purplejersey.github.io/First-Handles/
- **Testing progression:** turn on **Developer mode** (Settings, under Reset progress). Drills then show a Skip button that jumps to time's up.
- **Be honest about art limits.** Near-realistic art can't be hand-drawn in code. High-end art comes from Jon's AI image tool; the agent writes the prompts and does everything after that.
- **Polish workflow:** contact sheet (phases 0, 0.2, 0.4, 0.44, 0.6, 0.9, both hands) plus close-ups; a magenta background at 6× zoom shows joint seams; give Jon a change list, the sheet, and real-speed and quarter-speed recordings. `tools/test/screens.py` screenshots every screen at phone and laptop sizes. Test scripts must set `sessionStorage firstHandles.titleSeen = "1"` to skip the title screen. Tools are in `tools/test/` (see `tools/README.md`).

## Current status
- **Dec 2 Low crossover lower, closer, faster (local, not pushed):** Jon: Low should be even lower/closer and faster. Now `deeper` stance, ball caught around shin height (crest 224), V within his feet (catch x ±25), 0.46 s loop (was `deep`, 209, ±33, 0.66 s). All motion checks PASS (meet 0.71, upper arm 1.22). Trade-off: with both arms hanging straight down, the shoulder tops show the known flat/squared corner more (filler showing 712 at 2×, flat tops visible at 3×, slightly boxy at real size). Tried a higher ball (219, 216) and a less-bent crouch: filler barely moved (635-687), so stopped and kept Jon's requested depth. Real fix is the logged shoulder-corner repaint.
- **Dec 2 Crossovers catch timing (local, not pushed):** Jon: "the catching hand is catching and flowing with the ball too late." Measured first: the catching hand moved *against* the ball until 0.15 bounce before contact (came down onto a rising ball, then flipped), while every approved drill's hand moves with the ball through that last quarter-bounce. New check `meet` in `feel.py` (playbook #23). Fix in `crossoverMotion.js`: the hand meets the ball partway up its rise (catch .62, was .78 at the top) and rides it up to the top (.9) before the push; the waiting hand sinks with the falling ball to a low point on the ball's own incoming line, then rises with it off the bounce. Low's catch raised (crest 209) so the arm doesn't over-reach. meet 0.77 / 0.84 (was -1.0), all checks PASS, filler 306 / 472 (accepted range).
- **Dec 1 Crossovers (local, not pushed):** Jon: put crossovers (high and low) before In-and-Outs, since they're easier. New **Level 4 Crossovers** with **High** (`crossover-high`: normal stance, ball caught at the hip, wide V, catch x ±42, 1.0 s loop) and **Low** (`crossover-low`: `deep` stance, ball caught at the knee, short V ±34, 0.66 s), each 10/10/20/20/30/30 s with its own tips and stars; the step's hand = the hand that starts ("Start with your left hand"). **In-and-Outs moved to Level 5** (its step ids stay "4-x" so stars stay); placeholder is Level 6. Motion: `js/components/crossoverMotion.js` (`createCrossover()`): the approved In-and-Outs bounce and straight-legged V, hand drawing B on both hands; the right hand is the left hand one bounce later, mirrored. Avatar: new `twoHands` option (`avatarMarkup`) gives the right arm mirrored hand drawings, the blended arm and elbow cap, and draws both hands in front of the ball. Eye test found and fixed: arms over-reaching in the tall stance (upper arm 1.32×), a hitch where the hand slowed to 30% of the ball's speed on letting go, a steady "robotic" glide on the hand's way back, and a long drill title overflowing a small landscape phone (title font rule in `street.css`). New checks: both arms' rig limits, right-arm joint zooms (playbook #20-22). Both PASS rig, path, feel; art has no baseline yet (record after Jon accepts).
- **Dec 1 level tree (live):** Jon: Level 1 should be one entry on the Levels screen, not three. Now Levels shows one tile per level number (Level 1 "Pounds · 3 versions" with steps/stars summed); tapping it opens `#/level/1`, a page of its versions (Waist-High, Knee-High, Ankle-Low, each with its own progress and lock); each version opens its own six steps (`#/level/1a`). Back goes steps → versions → Levels; the last step's Back goes to the versions page. `levelGroups()` / `groupOf()` in `levels.js`. A new player finishes all three Pounds versions before Level 2 opens.
- **Dec 1 Level 1 split into heights (live, pushed with the eye-test fixes):** Jon: every version of a move is its own level with its own steps, tips and stars. Level 1 is now three levels: **Pounds / Waist-High** (the approved pound; keeps the old step ids 1-1..1-6 so saved stars stay), **Knee-High** (`pound-knee`, ball tops out at the knee, 0.32 s, `deep` stance) and **Ankle-Low** (`pound-ankle`, ball tops out low on the shin, 0.24 s, `deeper` stance), each 10/10/20/20/30/30 s. New motions squeeze the approved bounce toward its floor contact (`lowPound()` in `motions.js`); stances in `postures.js` (new `lean` field = shoulder dip toward the ball). Eye test: first try had a stiff locked elbow (fixed with the shoulder dip), then a dip of -6/-9° exposed the hidden filler under the jersey hem (842 px) and Ankle-Low squashed the thighs past the limit (0.59); settled on -3.8/-4.5° dips, more forward hinge and a slightly higher Ankle-Low sit (filler 379 / 467, thighs 0.66 / 0.64). Both PASS rig, path and feel; Jon accepted and the baseline now covers them. Screens: level ids are strings (`"1a"`), `num` + `name` + `version` in `levels.js` (`levelTitle()`), list shows "Level 1 · Pounds / Waist-High", locked levels show their name, steps show "Step 1..6", drill header "1-1 · Pounds / Knee-High · Left hand", last step offers "Next level: Knee-High", a level he has already started stays open. Click-through at six sizes clean.
 Jon asked Claude to catch animation problems before he does. New playbook `docs/ANIMATION_QA.md` (every Jon complaint as a check, render-quality + motion-feel checks, the target look, and the rule: when Jon finds something missed, add a check first, then fix). New `tools/qa/feel.py` (pops, sub-pixel shake, loop seam, robotic speed, bounce weight, soft catch, body bob, hand-on-ball pixels, screen vs. source pixels per device, smoothing settings, frame cost/pacing) wired into `review.py`, plus real-size app screenshots and an `eye_test.md` score sheet. Ran on Pounds, Floats, Pound + Float and In-and-Outs. Fixed: (1) the elbow snapped ~1.5 units in one moment at full reach on every drill → soft reach limit in `solveTwoBone` (`avatar.js`); (2) pieces were cut at 75% of the painting's resolution and the ball at 192 px, soft on a 4K TV → full-size pieces (`cut.py DOWN = 1.0`) and a 256 px ball sprite (`ball2.py`, `CELL` in `drillAnimation.js`); (3) the forearm's pointed "rounded tip" poked out as a shard beside the hands (all drills, worst on In-and-Outs) → forearm now ends at the wrist with a short fade (`cut.py`). See-through pixels per frame: In-and-Outs 997 → 810. All drills PASS (art, rig, path, feel); app click-through at six sizes clean. Left (all from before, logged in the queue): Pounds fuzzy wedge at the thumb base, Floats faint wrist ring, Floats elbow underside bump, In-and-Outs elbow notch at ~0.46, armpit spot, ball sliver under the fingers, shoulder corner bump. Jon approved; pushed Dec 1.
- **Dec 1 countdown sound (live):** Jon couldn't hear the last-5-seconds beeps over the drill music. `finalTick` in `js/screens/drill.js` went from a 0.075 sine to a 0.5 triangle (988 Hz) plus a soft sine an octave up; new `endHorn` (523 + 784 Hz triangle, 0.55 s) plays at 0. Browser check: beeps at 5..1, horn at 0, no errors. Before/after clip sent; Jon approved and it was pushed Dec 1.
- **Nov 30 Level 4 timings + release (live):** Jon set In-and-Outs to 10, 10, 15, 15, 20, 20 seconds (left/right at each length). Pre-release test: `review.py` VERDICT PASS on all four drills; app opened 1-1, 2-1, 3-2, 4-1 and 4-6 at 360×600, 390×664, 430×740, 568×320, 844×390 and 1024×768 with Start on screen, no scrolling and no console errors; a play-through with Developer mode off finished 4-1, 4-2 and 4-3 (timers 10/10/15), saved stars and kept them through a reload. Jon approved; pushed to GitHub Pages Nov 30 (14221fb). Live Level 4 data confirmed. Real-device playtest still open.
- **Nov 28 back with Claude: animation rebuild.** Jon brought the project back from ChatGPT/Codex after the animation work got stuck in loops (mesh warping, lumps, artifacts). The live Levels 1–3 stay up while we work, but their animation is **not approved**. Jon's goal and plans are in "Animation rebuild plan (Nov 28)" below. The first real test is Level 4, **In-and-Outs** (one-hand front V; replaces "Push-Pulls" in the course plan). Nothing goes live without tests and Jon's OK.
- **Nov 28 Plan A step 1 done (local, not pushed):** Jon approved Plan A. Built the automatic checker (`tools/qa/check.py` + `tools/qa/harness.html`). Puppet fixes: each shorts leg is now part of its thigh piece (no more sliding or floating flaps); the jersey is its own leaning piece hanging over a new level `hips` waist piece, fitted each frame to both legs (aligned within 0.1 px); thighs keep their painted angle and foreshorten vertically, with the shins taking up the knee spread (`THIGH_TURN = 0` in `avatar.js`); solid forehead under the hair; sock tabs beside the shoes removed; elbow patch shrunk inside the arm. Checker: see-through spots down ~89% (avg 10,125 → 1,108 px per frame at 2×). Left: fingertip specks and the wrist shard (the hand gets replaced by the hand-angle set), small sock/shoe notches from the painting, hair strands. Before/after clip made for Jon. Next: Jon generates the hand-angle sheet in ChatGPT (prompt in chat Nov 28), then Level 4 In-and-Outs.
- **Nov 28 elbow cap (local, not pushed):** Jon saw too much separation at the dribbling elbow on the float's high catch. The old flat skin disc was replaced by a small shaded elbow cap under the arm pieces (`elbowCap()` in `avatar.js`, painting's own elbow tones) that grows only with the bend (hidden under ~25°, full by ~70°). Fills the dent on the outside of a 90° elbow without a bump; larger caps were tried and rejected because they read as a ball. Checker: no new flags.
- **Nov 28 Level 4 In-and-Outs, draft 1 (local, not pushed):** Jon generated the hand set in ChatGPT (`art/source/hands_inout.png`) and set the loop: outside B (#2) push in -> C (#3) -> D (#1) -> E (#4 mirrored, thumb down, pinky front, arm crossed in front of the body, bent at the wrist) at the inside, then the reverse back out. `tools/avatar/cut_hands.py` cuts the hands (skin matched to the painting, wrist pivot, where the ball sits per hand -> `js/components/handPoses.js`; preview `tools/avatar/hand_fit.py`). The rig swaps hands at the wrist (`handPoses` on the motion, `arm.handPose`), takes a direct wrist/hand angle (`arm.wrist`, `arm.handAngle`) and a per-move elbow swing (`arm.elbowOut`). Motion: `js/components/inOutMotion.js` (all tunables in `IN_OUT`: 1.1 s per loop, two bounces, catches at x -42 / -2, V bottom at -10). The floor shadow now follows the ball sideways. Level 4 data added (6 steps, tips/stars filled in by Claude). App check: phone + laptop, both hands, no errors, no scroll. Checker: same leftovers as the other drills (armpit spot, thumb-to-ball sliver). Waiting on Jon's review of the draft clip.
- **Nov 29 In-and-Outs draft 2 (local, not pushed):** Jon's review: (1) the bicep/armpit tucked behind the jersey when crossing; (2) cross further in, hand more on the ball's side, wrist curving down; (3) ball path should be a fluid V. Fixes: a filler-free front copy of the upper arm (`upper{L,R}front`) draws over the jersey as the wrist passes inside the shoulder (`arm.armFront`, keyed in `IN_OUT.frontFrom/frontSpan`); the upper armhole trim (`trim{L,R}`, recolored) draws again on top so the arm still comes out of the armhole (fades out over y 436-506 of the source); the armhole's dark inside is now its own piece (`pit{L,R}`) under the arms, so it shows at rest and gets covered when the arm crosses (Pounds/Floats at rest unchanged: mean pixel diff 0.1). Inside catch x 4, hand E ball spot (-11, 15), E angle -26. Ball x now follows its height along straight V legs (`legX`), so: straight sides, crisp bounce, smooth turn in the hand. Checker: In-and-Outs avg see-through 924 px/frame (down from ~1250); Floats unchanged. App: phone + laptop, both hands, no errors.
- **Nov 30 shoulder in front (local, not pushed):** Jon: the jersey's armhole edge still sat in front of the top of the bicep/shoulder. Now the whole painted upper arm (shoulder cap + bicep, in the same two parts as the arm under the jersey) comes forward when crossing, and only the strap over the top of the shoulder stays on top (trim overlay fades out over source y 392-428). The front copy's inner edge (formerly hidden under the trim) is rounded off in `cut.py`. Checker unchanged (~940 px/frame); app checks pass.
- **Nov 30 shoulder stays down (local, not pushed):** Jon: the top of the shoulder rotated and popped up above the jersey, and a bit of stripe lay over the arm. Cause: the upper arm swung from ~60° out to ~28° in (painted at 35°), tipping the shoulder's flat top past the strap. Fix: in-out keeps the elbow out by his side (`arm.upperRange` = [0, 50] deg, soft limits in `avatar.js`) and the forearm does the reaching (stretch up to ~1.46x its usual reach, reads as a full-length forearm seen from the front); the front arm copy is cut off above the strap line in body space (`ARM_FRONT_LINE`, art y 405-423), so the strap and shoulder top stay under the jersey as painted; the strap overlay pieces were removed. Checker: in-out ~937 px/frame, Floats unchanged; app checks pass. Clips: `in_and_outs_draft3.mp4`, `shoulder_fix2.mp4`.
- **Nov 26 Levels 2–3 release approved:** Jon approved pushing the local Pound + Float build to GitHub Pages. The release includes all six Floats sets, all six Pound + Float sets and Developer mode access to playable sets. The sets alternate left/right at 15, 20, and 30 seconds per hand. Completing Floats opens 3-1, and completing the combo level opens the Level 4 placeholder. Pound + Float uses the course plan's coaching and star challenges, and starts and freezes with the ball in hand.
- **Nov 26 Level 3 map verification:** Browser played the full 3-1 timer with Developer mode off, saved three stars through reload and opened the right-hand 3-2 via Next step. Progress checks covered all six locks, best stars and the Level 4 gate. The drill fit 360×600, 390×664, 430×740, 568×320 and 844×390 without scrolling. Console clean. Real-device playtest remains open.
- **Nov 26 Level 3 Animation Lab:** `dev/pound-float-preview.html` repeats two .4 s Pounds and one .76 s Float on the selected hand (1.56 s total). A reusable combo sampler joins the approved motions at maximum floor compression and blends free-hand/body recovery over 55 ms on either side. Catches retain fingertip contact. The combo uses the Float elbow guide throughout and keeps the approved low stance and art. The lab has beat highlighting, both hands, 1×/½×, pause, scrub and frame stepping. Jon reviewed the lab before the map was wired.
- **Nov 26 Level 3 verification:** 20,000 motion samples pass finite values, floor bounds, held-ball contact, low stance, distinct Float height and position/velocity continuity at all three joins, including the wrap. Browser playback sampled with both hands at 1×/½×; catches and joins scrubbed visually. Feet transforms stay fixed throughout. Portrait 360×600, 390×664, 430×740 and landscape 568×320, 667×375, 844×390 checked; short landscape controls tightened after finding overflow. Browser console clean. A timed CDP playback probe stalled; visual playback checks and deterministic motion tests were used instead. Physical-device review remains Jon's check.
- **Nov 26 Floats approved and Level 3 handoff:** Jon approved the local Floats playtest and asked to begin Pound + Float in a fresh chat. Build and verify a fluid two-pounds, one-float loop first. Use the standalone Animation Lab for review before wiring the Level 3 map.
- **Nov 26 Developer mode access (local):** Jon asked to open playable levels directly for testing. Developer mode opens every playable level and step, with the existing timer Skip button. Normal progression applies when Developer mode is off.
- **Nov 26 Level 2 map (local):** Jon asked for Floats to match Pounds. The six sets alternate left and right at 15, 20, and 30 seconds per hand. The existing Step 2-1 ID preserves earned stars. Finishing all six opens the Level 3 placeholder.
- **Nov 26 Floats shoulder and rhythm refinement (local lab):** The painted shoulder cap keeps its shape as the upper arm shortens in perspective. A shallower elbow lift and greater overlap make the bend read as one arm. The knees and torso dip just after the push, with 1.26 rig units of hip travel per cycle (Pounds uses 1.8). Float keeps its .76 s loop and existing bounce. Review both hands at full and half speed in the standalone lab.
- **Floats quick review:** Jon prefers the standalone Animation Lab for incremental animation review. `dev/floats-preview.html` opens the game's actual Float loop directly with hand selection, half speed, pause, and a position slider. Use the full drill for timed sets and progression checks.
- **Nov 26 Level 2 Floats playtest:** Coach Dags calls it a change of height and pace. Let the ball and the same hand come up while the body stays low (1:55–2:20 and 2:45–3:16). The first prototype is a 15-second left-hand set with standalone floats, slower than Pounds. The two-pound lead-in belongs to the later combo drill. Step 2-1 opens after Level 1 and saves stars normally. Level 2 is marked as a preview so finishing that one step does not unlock Level 3. Private phone playtest first.
- **Nov 26 phone release approved:** Jon approved the combined device preview with the larger landscape court, saved-map startup fix, and final-five timer cues for GitHub Pages.
- **Nov 26 final-five drill cue (approved in local preview):** After completing Level 1, the player asked for a warning as the timer nears zero. The running timer turns coral at 5 and plays a soft tick at each displayed second through 1 using the existing sound toggle. The cue clears when the set pauses or finishes. Jon approved the cue for a final device check alongside the larger landscape court on First Handles Phone Preview.
- **Nov 26 full-height landscape playtest:** The header moved beside the court. Wide phones put the court between the header and controls. Narrower landscape screens put them together on the right. Dribble Tips expands in the controls area and temporarily hides Start. The court measures 374 px high on an 844×390 viewport, up from 310 px in the first pass. Checked five landscape sizes, portrait at 390×664, and Start, Lost it, and tips on the shortest landscape viewport. The existing private First Handles Phone Preview is the phone test target before any GitHub Pages release.
- **Nov 26 phone playtest fixes (local preview):** A fresh load of a saved Levels or level-map address with an existing player now opens the avatar home screen. The map remains reachable through Play Drills, and direct drill links still open the drill. Landscape drills give the court most of the screen height with the timer and controls beside it. Checked five landscape sizes from 568×320 to 1366×768 and the three target portrait sizes. Start and Lost it fit on the shortest landscape screen.
- **Nov 26 Pounds integration (approved for release):** The actual Level 1 drill uses Revised for every One-Hand Pounds step, with the low stance, earlier catch and 0.4 s cycle at full speed (0.8 s at half speed). The original motion remains the lab baseline. The taller posture remains available for future drills. The drill fit at 360×600, 390×664 and 430×740 without scrolling. Verified half-speed selection, countdown into play, Lost it freezing in the low pose, and the static reduced-motion pose and arrow. Gameplay screenshot: `dev/review/pounds-drill-phone.png`.
- **Nov 26 posture preservation:** Jon approved the lower stance and asked to retain the taller posture for future drills. `js/components/postures.js` now provides named `low` and `tall` presets plus `samplePosture(name, react)`. `tall` preserves the earlier Revised posture exactly; `low` preserves the accepted lower stance. Revised Pounds selects `low`, independently of ball/hand timing. Original Current motion is also unchanged. Future drills can use either preset; this does not add a player-facing stance switch. No push.
- **Nov 26 lower-stance follow-up (local):** Jon liked the uptempo pass and requested a more aggressive bent-over posture. Revised now sits 7.4 rig units deeper, increases forward torso foreshortening from .065 to .16, adds knee bend, and reduces body bob from 2.4 to 1.8 units. Feet remain planted; the accepted 0.4 s cycle and ball/hand path are unchanged. Full-body stance and rebound joint check inspected in the browser with no console errors. Portable phone preview rebuilt; `dev/review/lower-stance.png` records this pass. No push.
- **Nov 26 uptempo follow-up (local):** Jon requested faster pounds with the ball intercepted on its return. Revised now uses a 0.4 s cycle (150/min, 25% faster than Current's unchanged 120/min). Catch is at phase .78 with upward velocity, followed by a brief continuous fingertip redirection instead of waiting for a free-flight apex. This supersedes the initial equal-cycle comparison below. The two variants share elapsed time, with their own cycle durations; phase scrubbing still aligns poses. Both hands and 1×/½× remain available. The 150/min setting is an implementation choice for review, not a measured cadence from the videos. Numerical contact/floor/continuity and rising-catch checks passed; refreshed browser preview has no console errors. Portable `dev/review/phone-preview.html` is rebuilt; `uptempo-preview.png` shows this pass. Earlier contact sheets and WebM clips document the previous slower pass. No push.
- **Nov 26 animation comparison (local, awaiting Jon's review):** `dev/animation-preview.html` now compares Current/Revised for both hands at 1× and ½×, using the existing illustrated puppet and 0.5 s cycle. Current remains the production motion. The lab-only candidate (`dev/revised-pound.js`) extends fingertip push contact, softens the catch, follows through at the wrist, shortens floor compression, and reduces body bob. Coach Dags at 1:21 and CoachUp at 0:38 were opened and visually inspected; timing is an original interpretation, not motion capture. No Blender or new art needed. Mirror view retained. Synchronized pairs, pause/restart, shared phase scrub, hand close-up, magenta joint check and team colors are available. Phone widths 360/390/430 and laptop 1366 checked without horizontal overflow; browser console clean, reduced-motion starts paused, 10,001 numerical motion samples passed floor/contact/continuity checks. Review images and a self-contained phone HTML are in `dev/review/`; rebuild the portable file with `node tools/test/pack_animation_preview.mjs`. No push or deployment made.
- **Nov 26 playtest checkpoint:** The private [Sites preview](https://first-handles-phone-preview.resplendenthawk2.chatgpt.site/) changes through the green Done button were recovered into the editable GitHub review branch, `redesign/player-prototype`. The public build still deploys from `main`.
- **Next phase:** Open a focused Work chat within the First Handles project named **First Handles — Animation Lab**. Find useful real footage of One-Hand Pounds and evaluate reusable tools, rigs and licensed assets against the current illustrated 2D animation. Compare the existing rig with Spine and Rive before choosing or buying anything. Test fingertip contact, a natural bounce and smooth full- and half-speed loops. Consider what each option needs for rear three-quarter views, ball occlusion, different player likenesses, recolorable gear and Android play.
- **Build phase follows research:** Switch to a focused Codex thread for a playable One-Hand Pounds before-and-after on the review branch. Use this as the quality benchmark before a second-angle or accessory test and before course expansion. Keep one phase per chat, share a short handoff and exact steps when switching, and seek approval before public releases, purchases or a major change in direction. Reuse existing resources when their quality, editability, performance and licensing fit.
- **Chunks A, B, C, C2: done.** C2 = his illustrated puppet avatar, polished pound dribble, team colors on the card and in the drill (944f11e); follow-ups e665e90 (Level 1 rename, menu music) and 82f0970 (shoulder/neck cleanup, laptop button, autoplay).
- **Streetball UX pass: done** (8329344): game skin, title screen, trading-card player card, level tiles with progress, streetball court behind the drill (placeholder art made in code), countdown punch, broadcast Nice Work + swoosh celebration, drill music. Follow-ups: aab4076 (real basketball logo icon, themed Settings button), cfafd92 (compact Settings; step tiles show stars on their own line).
- **Chunk F (course research): proposed, waiting on Jon.** The full course is below under "Course plan". Jon needs to (1) confirm what a "float" is (see the open question) and (2) approve or adjust the course. After that, mark Chunk F done.
- **Handed off to Codex (Nov 25).**
- **Waiting on Jon:** a device check of the live app (new look on tablet/phone/laptop, title screen tap, both music tracks, dribble at real speed). Optional later: painted art from his AI tool (prompts under "Art to replace later").
- **Next after F:** build Level 2's content + animation (new motion in `motions.js`), then the later levels in order. The APK step (PWA + package) is small and can happen any time Jon wants it.

## Animation rebuild plan (Nov 28)

### Jon's goal (his words, simplified)
- A smooth, good-looking 2D animation of his son that a kid can copy. No choppiness, sliding pieces, warping, lumps, bubbles or jagged edges.
- The face is his son's (current art). The body is a swappable base so other kids' faces can go on later. Team colors and accessories must be easy to add later.
- Free tools, or tools Jon already pays for. Nothing new to buy.
- 2D first. Copying high-end game techniques (2K, Fortnite, Unreal) is parked, not scrapped. Their actual assets are off-limits (copyrighted); their *techniques* are fair game.
- Claude works mostly on its own, runs its own zoomed-in checks, and asks Jon only for quick thumbs up/down. If an approach stops making progress, call it early instead of looping.

### Audit of the live puppet (Nov 28, magenta background, 2× zoom)
1. **Thigh tops are fake.** The hidden part of each thigh was filled with flat, boxy skin with hard straight edges and a leftover brown line where the shorts hem was. When the knees bend, those boxy tops and torn corners poke out beside the shorts hem.
2. **Shorts are glued to the torso.** The shorts move with the torso (and get squashed by the forward-lean `hinge` scale) while the thighs swing underneath, so the legs slide past the shorts. Dark inner-hem flaps painted on the torso piece float under the hem.
3. **See-through forehead.** The hair piece's soft edge doesn't overlap solid skin, so the background (court) shows through a band across the forehead. White specks (old background) ring the hair outline.
4. **Ragged cuts** at the sock bottoms and some piece edges; light fringe on the socks.
5. Root cause: the puppet was cut from one flat painting that was never drawn for rigging. Better motion math can't fix that; the art pieces have to be rebuilt. Mesh warping to hide gaps is what made the lumps and bubbles in the ChatGPT attempts.

### Tools checked (Nov 28)
- **Spine:** paid ($69 Essential with no meshes/IK; $379 Professional). Out.
- **Rive:** the editor is free, but free exports play a Rive splash screen; removing it is $9/month. Out unless Jon chooses to pay later.
- **DragonBones:** free but no longer maintained. **Rigby2D:** free/open source, Spine-compatible, very new (~90 GitHub stars). Fallback editors only.
- **Mixamo (Adobe, free):** mocap animations usable royalty-free inside a game (raw files can't be redistributed). Useful for Plan C.
- **Blender (free):** for Plan C. Not available in this cloud workspace; would run on Jon's PC.
- Already here: Python image tools (OpenCV, scikit-image, Pillow), headless Chrome + Playwright, ffmpeg.

### Plan A (main): rebuild the puppet the way 2D game studios do, in our own rig
No new tool; keeps what works (motions, combos, recolor, jersey number, title/card).
1. **Automated QC first** (`tools/qa/`): render every move, both hands, many phases, on magenta at high zoom; flag see-through holes inside the body, light/dark fringe at edges, ragged edges, pieces drifting apart at joints, and shorts/leg separation. A contact sheet + pass/fail report per change, so Jon doesn't do joint checks.
2. **Clothing follows the limbs:** each shorts leg opening becomes part of its thigh piece; the torso keeps only the waistband. The crotch overlap is hidden under the waistband.
3. **Rig-ready pieces:** fully painted thigh tops, rounded joint ends that overlap (shoulder, elbow, knee), clean anti-aliased edges with no fringe, forehead skin under the hair. Source: re-cut from `art/source/stance.png` with a better cutter; missing areas are painted from matching skin/fabric rather than flat fills. Jon's AI image tool fills anything the original art can't (prompts written by Claude).
4. **Hand angle set:** a few drawn hand positions (palm down, turned in, turned out, wrist cocked) that swap as the wrist turns. Needed for In-and-Outs; a flat hand can't twist.
5. **Swappable kit:** face kit = head + hair + skin tone; body base shared; accessory slots pinned to joints (headband, wristbands, sleeves).
6. **Level 4 In-and-Outs:** new motion with hand swaps, reviewed in a dev lab at 1× and ½×.
- **Quit rule:** if the QC report still shows the same class of flaw after two fix rounds, or Jon gives two thumbs-down on the wrist, stop and move to Plan B or C instead of looping.

### Plan B (backup): same rebuilt pieces in a free skeletal editor
Only if rigid pieces can't make elbows/knees read cleanly even with good art. Import the layered pieces into Rigby2D (or DragonBones) and use small, tightly weighted meshes at elbows/knees only. Web runtime replaces our SVG rig. Costs: a new runtime, recolor/accessories re-plumbed, and a young tool (Rigby2D) or an unmaintained one (DragonBones).

### Plan C (backup-backup, parked): 3D body rendered as 2D frames
The legal version of "how 2K does it": a free 3D kid body (e.g. MakeHuman) with Mixamo dribbling mocap, rendered in Blender with a painted/toon look into sprite frames; the son's 2D face kit composited live on top; jersey colors from a mask pass; accessories as 3D items. Best joints, wrists and extra camera angles. Costs: Blender on Jon's PC, matching the painted style, bigger files, several days of setup. Revisit for rear/three-quarter views or if Plans A and B stall.

## Animation rules learned (Nov 28-30, Jon asked to remember these)
**Before showing Jon any animation work, follow `docs/ANIMATION_QA.md` (the eye test).** It turns every problem Jon has spotted into a check, adds render-quality and motion-feel checks, and says how to score the review pack by eye. When Jon finds something it missed, add a check there first, then fix it.
Hard-won findings from the puppet rebuild. Follow them for every new move; the checker (`tools/qa/`) tests the measurable ones automatically.
1. **The art has to be rig-ready; motion math can't hide bad pieces.** A piece cut from one flat painting shows whatever was hidden behind it when it turns. Fix the pieces (real painted pixels, overlaps, layered clothes), never warp the art to cover gaps (that made the lumps and bubbles).
2. **Clothes follow the limb they're on.** Shorts legs live on the thighs; the jersey is its own leaning piece hanging over a level waist piece fitted to both legs each frame. Seams go where the clothes really have an edge (the jersey hem), so a small offset reads as cloth.
3. **Keep pieces near the angle they were painted at.** Foreshorten instead of turning: thighs only squash vertically (`THIGH_TURN = 0`); the upper arm stays within soft limits (`arm.upperRange`) and the forearm does the reaching. Turning a piece far from its painted angle tips its cut edges into view (the popped shoulder: upper arm swung to -28° vs. 35° painted).
4. **Joints need a rounded cap underneath**, sized to stay inside the limb and grown with the bend (elbow cap). Big caps read as a ball.
5. **Layering is per pose, not fixed.** When a limb crosses in front of the body, bring a copy of only its real painted pixels forward (no hidden filler), cut off along the clothing edge that really stays on top (the strap line), not a vertical fade (fades ghost the jersey through the arm).
6. **Swappable drawings for twisting parts.** A flat hand can't rotate its wrist; use a few drawn hand angles that swap at the wrist (`HAND_POSES`). Generate them in ChatGPT from the painted reference; mirror a wrong-handed drawing rather than regenerating.
7. **Paths: let one variable drive the other.** The V dribble's x follows its height along straight legs, so there are no kinks; contact bounces stay sharp, turns in the hand stay smooth.
8. **Check like this every time (now automatic):** magenta + green renders (see-through), zoomed joint crops (shoulder, elbow, wrist, hips, knees) at the worst frames, both hands at 1× and ½×, alternate team colors, rig limits (shoulder twist, stretch, hand on ball), path smoothness, and hidden filler exposure. Run `python3 tools/qa/review.py <drill>` and read the report, then score `eye_test.md` by looking (`docs/ANIMATION_QA.md`) before showing Jon.
9. **Fades between layers ghost; switching a piece on/off leaves bites.** If a fix needs either, the real fix is usually in the art (repaint the area as part of the body piece that really owns it).
10. **Stop after a few failed variants of the same idea** (Nov 30: five ways of handling the shoulder corner each traded a bump for a bite or ghost). Revert to the version Jon accepted, log what was tried and the next real idea, and move on.

## Course plan (structure approved by Jon Dec 1)

### Versions as levels (Jon, Dec 1)
Pros practise every move in versions (height, width, speed): e.g. Lillard's "Front V's" (standing tall, wide) vs. "Machine Gun" (crouched, very low, fast); pounds at waist, knee and ankle. So **every version of a move is its own level**, shown as "Level 1 · Pounds / Waist-High", with its own six steps (left/right alternating at **10, 10, 20, 20, 30, 30 s**), its own key tips and its own star challenges. Order inside a move: learn it (big, controlled) → control it (lower) → speed it (lowest, quickest). Each version needs its own animation (different bounce height, stance and speed), and each passes the eye test (`docs/ANIMATION_QA.md`) before Jon sees it. Later: replaying finished levels earns more stars to spend on upgrades and unlocks (see Later modules).

Plan (built = ✓):
| Level | Versions |
|---|---|
| 1 Pounds | ✓ Waist-High (`one-hand-dribble`), ✓ Knee-High (`pound-knee`), ✓ Ankle-Low (`pound-ankle`) |
| 2 Floats | ✓ one version for now |
| 3 Pound + Float | ✓ one version for now |
| 4 Crossovers (Jon, Dec 1: before In-and-Outs, easier) | ✓ High (`crossover-high`), ✓ Low (`crossover-low`); later maybe Machine gun (low and fast) |
| 5 In-and-Outs | ✓ current (one version); next: Short V in front of the foot → Wide V across the body → Low and quick |
| 6 Push-Pulls (side V, proposed Dec 1, Jon didn't object) | Slow rock beside the foot → longer rock → low and quick |
| 7 In-and-Out + Cross (combo, replaces Pound-Pound-Cross) | |
| 8-11 | Between the legs, Cross + Between, Behind the back, The Combo, each with versions |
Blanks filled by Claude (Jon can change): Floats, Pound + Float and In-and-Outs keep their current step times until they get versions; Push-Pulls as Level 5; version names; the tips and star challenges for Knee-High and Ankle-Low.

### Original proposal (Nov 25, superseded by the table above where they differ)

### Research basis
- Breakthrough Basketball's beginner stationary progression: right-hand pound, left-hand pound, half circles each hand, continuous crossovers, one-dribble crossovers, control dribble. Cues: finger pads not palm, pound it hard, eyes up. https://www.breakthroughbasketball.com/play.asp?id=8326
- Youth Sports Coaching 4-phase sequence: 7U–9U stay stationary (ball control + low dribble), with no two-ball drills for 7U; directional change and pressure come at 10U+.
- Zig-zag teaching order: crossover first, then between the legs, then behind the back (FastModel Sports).
- So the course is **stationary, one ball**. Moving and two-ball drills go to Later modules.

### Levels (10 levels, 4 zones; zones match the future level map)
| # | Zone | Level | What it is | Animation work |
|---|---|---|---|---|
| 1 | Driveway | Pounds | built (`one-hand-dribble`) | done |
| 2 | Driveway | Floats | same hand rises with a higher, slower bounce while the player stays low | **six steps in local playtest** |
| 3 | Driveway | Pound + Float | 2 pounds, 1 float, repeat | combo; build a reusable "combo player" that chains motions here |
| 4 | Driveway | Push-Pulls | one hand, ball rocks forward/back beside the foot | variation of Floats (turned 90°, depth shown by ball scale + shadow) |
| 5 | Park | Crossovers | bounce in front, hand to hand, nonstop | **new motion** (both hands) |
| 6 | Park | Pound-Pound-Cross | 2 pounds, cross, repeat | combo |
| 7 | Gym | Between the Legs | staggered stance, through and back | **new motion** + new leg pose for the puppet |
| 8 | Gym | Cross + Between | cross, then between back | combo |
| 9 | Arena | Behind the Back | wrap around the back to the other hand | **new motion**, the hardest: the ball passes behind the body (layer swap) |
| 10 | Arena | The Combo | cross → between → behind | combo |

Totals: 4 new motions, 1 variation, 4 combos.

### Steps, times, stars
- 6 steps per level. One-hand levels alternate left/right (like Level 1). Two-hand levels alternate "start left / start right" (store as `hand: "left"`/`"right"` = starting hand).
- Times: Levels 1–6 are 15/15/20/20/30/30 s. Levels 7–10 are 20/20/30/30/45/45 s.
- ★ = finish. ★★ = "Eyes up the whole time" on every level. ★★★ = eyes up plus:
  - Floats, Pound + Float, Push-Pulls: "stay low the whole time"
  - Crossovers, Pound-Pound-Cross: "crosses stay below your knees"
  - Between the Legs, Behind the Back: "the ball never touches you"
  - Cross + Between, The Combo: "never hit Lost it"

### Key tips (3 per drill, shown under the animation)
- **Floats:** "Stay low as the ball rises" · "Let your hand rise with the ball" · "Keep your hand above it, then push it back down"
- **Pound + Float:** "Pound, pound, float: keep the beat" · "Hand stays on top for the float" · "Stay low the whole time"
- **Push-Pulls:** "Push it forward, pull it back" · "Keep it beside your foot" · "Hand on top, no carrying"
- **Crossovers:** "Low and quick across your body" · "Catch it with the other hand's fingertips" · "Bounce it in the middle"
- **Pound-Pound-Cross:** "Two hard pounds, then cross" · "Cross low, below your knees" · "Same beat both sides"
- **Between the Legs:** "Step one foot forward first" · "Bounce it in the middle, under you" · "Stay low so it fits"
- **Cross + Between:** "Cross, then through" · "Smooth first, fast later" · "Eyes up between moves"
- **Behind the Back:** "Wrap it around your hip" · "Bounce it behind your heels" · "Turn your hand to push it across"
- **The Combo:** "Smooth first, fast later" · "Same beat every move" · "Eyes up between moves"
- Pro tips (do / don't / level up) get written per drill when each level is built. Idea: "high-low pounds" as a Level 1 level-up tip.

### Reference videos (to analyze when each level gets built)
- Floats / Pound + Float: Coach Dags, https://www.youtube.com/watch?v=8qvCSEG0SIQ (floats 1:51–3:16)
- Push-Pulls: none picked yet; choose one at build time
- Crossovers / Pound-Pound-Cross: https://www.youtube.com/watch?v=vYKacBAyDWs · https://www.youtube.com/watch?v=I-_yRvGPkWU
- Between the Legs / Cross + Between: Jr. NBA under-the-leg drill https://www.youtube.com/watch?v=KIBJzEn_QG8 · Hawks Academy stationary cross + between https://www.youtube.com/watch?v=h7s31K0kPh4
- Behind the Back: https://www.youtube.com/watch?v=nLvBb6bGLcc · https://www.youtube.com/watch?v=Ze9QKvjZxYQ

### Open question for Jon
- **Float definition for the playtest:** The Coach Dags demo shows a higher, slower bounce on the same side with the hand rising and the body staying low. The earlier front-V idea is a different move.

### Blanks filled (Jon can change)
Zone names (Driveway/Park/Gym/Arena), the level names, 45 s steps in Levels 7–10, and high-low pounds as a tip instead of a level.

## Install as an app (APK) (goal set Nov 25)
Jon wants to install First Handles as an APK on his Android phone/tablet. Plan (no backend; the GitHub Pages site stays the source):
1. **Make it a PWA:** `manifest.webmanifest` (name, short name, dark theme color, landscape+portrait, icons 192/512 + maskable, start URL `/First-Handles/`), a small service worker that caches the app files, music, art and font for offline play, and "Add to Home Screen" support. Installed PWAs also get reliable music autoplay. Needs an app icon (the basketball + "FH", made in code; painted icon later if Jon wants).
2. **Package as an APK:** wrap the live PWA as a Trusted Web Activity APK with PWABuilder (pwabuilder.com, enter the live URL, choose Android) or Bubblewrap. Jon downloads the APK and sideloads it (allow "install unknown apps"). For full screen with no browser bar, Digital Asset Links needs `.well-known/assetlinks.json` at the domain root (`purplejersey.github.io/.well-known/`), which means a `purplejersey.github.io` repo or a custom domain. Without it the APK still works but shows a slim URL bar.
3. **Keep in mind while building:** everything must work offline from a fixed start URL; no dependence on the browser's back button; progress stays in local storage per device (the APK and the browser keep separate progress).
- Play Store publishing is possible later (one-time $25 developer account) but isn't needed for sideloading.

## Fixes & tweaks queue
- **Shoulder corner bump while crossing (In-and-Outs, known, Jon: "not that bad"):** the arm's hidden filler in the corner where the shoulder meets the strap shows as a small bump as the arm crosses in (checker: hidden filler up to ~470 px/frame, recorded in the baseline). Tried Nov 30 and rejected: trimming it (bite), fading it (ghost), switching it off (bite), a dome around the pivot (bite), moving it with the torso (bite). Next real idea: repaint that corner as anatomy (top of the shoulder running under the strap) in the torso art, so the arm doesn't own it.
- **Wrist (Dec 1 update):** the In-and-Outs "seam" was the forearm's pointed tip poking out; fixed Dec 1. Tried and rejected: a longer hand stub (52 → 84 px, no change), a longer rounded forearm end (knob on In-and-Outs), solid hand near the wrist (no change), a solid forearm end with a short fade (nub + corner). Still left, both from before: **Pounds fuzzy wedge at the thumb base** (the original hand piece's own soft outer edge where the thumb was cut out; next idea: repaint that corner of the hand solid in the art, or move Pounds/Floats to the swappable hand set) and **Floats faint ring across the wrist** (next idea: same).
- **Pounds thumb-base wedge more visible on Knee-High (Dec 1):** the hand now passes in front of the light knee, so the fuzzy wedge shows more at 3× (still invisible at real size). Found: it's in the dribbling hand's rebuilt thumb notch (the `hand_a` branch in `cut.py`), not the wrist fade (changing that fade had no effect). Next idea: move the Pounds family onto the swappable hand set (a ChatGPT hand drawing for the pound grip) or repaint the notch.
- **Crossovers right wrist (Dec 1):** a very small step on the outer edge of the right wrist at 3× (0.17-0.33), where the painted right forearm is a touch wider than the mirrored hand drawing. Invisible at real size.
- **Review tool: real-size crop (Dec 1):** `realsize.png` should crop to the player but frames the whole court (Chrome measures the ball's frame bigger than the ball). Still 1:1 screen pixels, so still usable.
- **Floats elbow underside (Dec 1, from before):** at frames 0.00-0.17 the underside of the bent elbow shows a round bump and a small soft notch at 3× zoom; subtle at real size. Needs the elbow repainted as one bent joint or a smaller cap for that bend.
- **Pale bump under the elbow at ~0.46 (In-and-Outs):** check the elbow cap size/position for this pose.
- **Dev Skip button overlaps the "Copy with your right hand" label** on laptop/landscape right-hand drills (developer mode only).
- **Shorts hem inner edge (Nov 28):** with non-default team colors a hairline of the original neon shows along the inside bottom edge of the shorts hems (recolor mask misses the outermost trim pixels). Widen the trim mask there.
- **Fingertip specks (Nov 28):** pale specks between the dribbling fingertips (the wrist shard was fixed Dec 1).
- **Uncomplete a step** completed by accident (long-press or edit option in the step list). Re-lock later steps? Decide when building.
- **Pro tips panel:** 3 key tips under the animation + a "Pro tips" button with a scrollable ✅ Do / ❌ Don't / ⭐ Level up list (data in `DRILL_TIPS[drill].pro`). Before Start only.
- **Drill page scrolls by ~36px at 1366×680 in the intro** (Start still visible).
- **Portrait shoe logo (minor):** swoosh-like mark on the portrait's left sneaker.
- **Neck under the collar (minor):** a little hidden neck shows in the V at the lowest knee bob; invisible at normal size.
- **Card stat labels** are a bit wide-spaced on laptops (cosmetic).
- **Test script output paths:** some `tools/test/` scripts write to `/home/claude/c2/`; make the path configurable.

Done (recent): compact Settings + step tile stars (cfafd92); logo ball + Settings button (aab4076); streetball UX pass + drill music (8329344); shoulder joints, neck in the V, laptop Start button, music autoplay (82f0970). Earlier: drill fits all screen shapes, star review, developer mode + Skip, tip 3 reworded, Level 1 renamed, menu music.

Done (Nov 26): Developer mode opens playable levels and drills for local testing. Floats has a full six-step map and refined animation ready for local review. Jon approved the revised One-Hand Pounds drill and the recovered private playtest changes for release together.
Done (Nov 26, Level 3): Same-hand Pound + Float lab and six playable course steps built and checked locally.
Review bundle: `dev/review/phone-preview.html` (portable, embedded art/modules), `phone-preview.png`, `contact-sheet.png` (both hands at 0/.2/.4/.44/.6/.9), `joint-closeups.png`, and `real-speed.webm` / `quarter-speed.webm` (both hands, wall-clock sampled canvas recordings). The live HTML remains the best smooth-motion comparison; recordings depend on capture frame rate. Physical Android testing remains for Jon.

## Goal of Beta v1
Get **Level 1** working end to end with a solid base UX. Use it with the player, learn from that, then expand.

## Locked decisions
- **It's a game more than an app (Jon, Nov 24).** Direction: **NBA Street–style streetball** (Nov 25): sleek, sporty, fun.
- **Platform:** a single static web app (HTML/CSS/JS, no backend), on GitHub Pages from `purplejersey/First-Handles`. **Live: https://purplejersey.github.io/First-Handles/** Will also be installable as an **APK**.
- **Devices:** mainly tablet and laptop/TV; must also work on a phone. Progress saves on one device (browser storage). The drill screen fits a phone held upright without scrolling.
- **Structure:** levels contain steps; locked ladder; finished steps are replayable.
- **Completion:** timed, honor system. Lost it (any time, also after time's up) pauses and resets the timer; "I'm ready" → 3-2-1 → full restart. Only Done saves.
- **Drill flow:** tutorial loops with optional tips and half-speed playback → Start drill → 3-2-1 → "GO!" → animation loops next to a big timer → Done → Nice Work with the star review.
- **Mirror vs. true view:** basic drills use mirror view + a "YOUR LEFT HAND" helper; set per drill (`DRILLS[drill].view`).
- **Content pipeline:** drill videos are analyzed to make original animations.
- **Music (Jon's own Suno tracks, by johnnycito):**
  - **Menu: "Jackie Moon"**, starts 5 s in, loops outside the countdown, active drills and paused drills.
  - **Drill: "Nostalgia"**, starts 10 s in, starts at GO and plays until time's up. The countdown plays three separate tones, then the drill track starts. Finishing restarts the menu track.
  - The completed **Tap to play** gesture starts music when enabled. The music button top-right turns all music on/off (saved). `js/music.js` (`setTrack()`, `restartMusic()`) is the one place to change.
- **Title screen:** "First Handles" logo + "Tap to play" over the court, once per app open (sessionStorage).
- **Art direction:** game-quality painted style for the character (his AI illustration, cut-out puppet). The UI skin is the streetball look; backgrounds are placeholder art made in code until painted art replaces them.
- **One avatar everywhere:** the same character on the card (portrait) and in drills (puppet), with the same team colors and number.
- **Privacy:** his illustrated avatar is on the public site (Jon's choice); photos never go in the repo.
- **Team colors:** main = jersey + shorts (and the UI glow); accent = trim, number, buttons, highlights. Sneakers use the secondary color for their body and the primary color for their accents. Socks keep their own color. Swatches include Neon Yellow.
- **Jersey number:** drawn live in block athletic digits (`jerseyNumber.js`), never baked into art.
- **Stars per step:** ★ finish; ★★ / ★★★ honor-system bonus challenges; one star unlocks the next step; the best is kept. Level 1: ★★ eyes up the whole time; ★★★ eyes up + stay low.

## Streetball UX pass (DONE Nov 25)
- **Skin:** `css/street.css` layered over `css/styles.css` (layout/sizing stays in styles.css). Dark court background with team-color radial glow and diagonal texture; **Anton** display font (bundled `assets/fonts/anton.woff`, OFL license next to it), italic uppercase headings with an accent slash; slanted clip-path buttons with drop shadows and a light sweep on main buttons; slanted back button, inputs, tips, tiles.
- **Logo:** wordmark (`logo()` in `js/ui.js`): an SVG basketball (true seams, shading, outline, tilted) + "FIRST" + "HANDLES" on an accent slab.
- **Title screen:** `js/components/titleScreen.js`.
- **Home:** logo, "What's up, <name>!", trading-card player card (`playerCard(profile, stats)`: holo shine, team-color frame, halftone glow, "#23 NAME" plate, Stars/Steps/Reps badges from `getTotals()` in `progress.js`), **Settings** button (`GEAR_SVG` in `ui.js`), **"Let's ball"** button. Landscape: card left, the rest right.
- **Levels:** tiles with side stripe, steps done, stars x/18, progress bar (`levelList` items take `meta` and `progress`).
- **Drill:** court backdrop `assets/scene/court.webp` (made by `tools/avatar/court_bg.py`) + team-color glow in the SVG; contact/foot shadows; 3-2-1 punches in, then "GO!".
- **Nice Work:** broadcast band (kicker "STEP 1-2 COMPLETE", "NICE WORK!", "#23 NAME" tag) animating in; star review. Celebration = skewed swoosh band (a step closes after 1.6 s; a level waits for a tap).
- **Screen transitions:** each screen slides in slightly (`#app.screen-in`).

## Art to replace later (optional, Jon's AI tool; upload the boy portrait as style reference)
- **Drill court (4:3):** painted 2D game background in the reference's style; outdoor streetball court at dusk, city skyline, chain-link fence, colorful graffiti wall, asphalt with painted lines; seen from mid-court at a child's eye height; court floor in the bottom 30% with a straight horizon; calm center, no people/ball/text/logos. Keep the floor line at y 258 and the ball bounce line at y 268 of the 400×300 box (re-tune shadows if needed).
- **Title / menu backdrop (16:9):** the same court, wider, more dramatic lighting, room in the middle for the logo.
- **App icon (512×512, for the APK):** basketball on a dark court tile with "FH", bold and readable at small sizes.

## Animation spec: one-hand pound dribble (revised Nov 26)
The local drill uses a 0.4 s cycle with the low stance. The hand releases at phase .16, the ball compresses at .34–.375, and the fingertips meet the rising ball at .78. The original motion below is retained as the comparison baseline.

Front view, full body, ~60% of box height. 0.5 s cycle on one clock. Push 0–0.30 (catch at upper thigh, ball accelerates into the floor), floor 0.30–0.355 (squash 0.78/1.14), up to 0.88, catch/give to 1.0. Fingertips on the top-outer ball, thumb on the inner side, palm hovering; wrist steady while touching, flicks on release. Body dips after each push, shoulder dips, head steady, hair trails. Painted 8-panel ball, 48-frame spin, 45° per bounce. No screen shake. Helper: small dark pill "YOUR LEFT HAND" + thin arrow. Freeze on paused/finished, restart on I'm ready, reduced motion = still stance + arrow. New motions should match this quality bar and live in `js/components/motions.js` with the same `sample(p)` shape.

## Puppet avatar (Chunk C2)
Art: `art/source/stance.png`, `art/source/portrait.png`. Cutting: `tools/avatar/cut.py` (defringe, pieces incl. hair + dribbling thumb, hidden fills, shoulder skin on arms, armhole on torso, despike, neck fitted). Renderer `avatar.js`, ball `tools/avatar/ball2.py`, recolor `recolor.js`, card `playerCard.js`. New art means re-measuring joints, thumb pivot, armhole boxes, chest number box and the portrait number spot. New poses (e.g. the staggered stance for Between the Legs) may need new pieces or joint ranges.

## Where things live in the repo
- **Eye test (Dec 1):** `docs/ANIMATION_QA.md` is the playbook every animation change follows. `tools/qa/feel.py <drill>` = motion-feel + render checks (also run by `review.py`; results in `feel.json` and report.txt `FEEL` lines). `review.py` now also writes `realsize.png` (the real app at phone/laptop/TV, 1:1 device pixels) and `eye_test.md` (the playbook's eye-test items to score). Harness hooks: `track(n)`, `isolate(what)`, `renderCost(n)`, `density()`.
- **Review pack (Nov 30):** `python3 tools/qa/review.py <drill>` → `/tmp/review_<drill>/` with `report.txt` (verdict), `keys.png`, `joints.png` (auto-located shoulder/elbow/wrist/hip/knee close-ups at the worst frames), `colors.png` (3 team schemes), `check/sheet.png`, `clip.mp4`. Starts the local server if needed.
- **Checker (Nov 30 additions):** `tools/qa/check.py` now also tests rig limits per frame (`RIG`: shoulder twist ≤ 38°, forearm stretch ≤ 1.9, upper-arm stretch 0.5-1.25, thigh squash ≥ 0.6, swappable hand ≤ 1 unit off the ball; read via `rig()` in `harness.html`), ball path kinks (`pathCheck()`, ≤ 5° sudden turn in the air), and hidden filler showing (debug pieces from `QA_DEBUG_DIR=../qa/debug_assets python3 cut.py …`, filler painted pure green). Art checks compare against `tools/qa/baseline.json` (known leftovers Jon accepted; fails only on regressions). Record a new baseline only after Jon accepts a change: `check.py OUT --write-baseline --note "why"`. `QA_URL=…` points it at another checkout (used to prove it catches old bugs: shorts-sliding live version, kinked V draft 1, popped shoulder).
- `tools/qa/`: the automatic zoomed-in checker (Plan A). Serve the repo root on 8765, run `python3 tools/qa/check.py OUT_DIR` → PASS/FAIL, `report.json`, `sheet.png` of the worst frames (red see-through, yellow halo, blue rough edge, green fake fill). `harness.html?drill=…&hand=…&court=1` renders one drill frame for clips.
- Puppet pieces now include `hips` (shorts waist) and thigh pieces that carry the shorts legs; `thighL_mask`/`thighR_mask`/`hips_mask` recolor them.
- `AGENTS.md`: agent rules. `docs/BRIEF.md`: this file.
- `index.html`: loads `css/styles.css` + `css/street.css`, preloads the font.
- `js/app.js`: router; `initMusic()`; `showTitleScreen()`; screen-in animation.
- `js/music.js`: menu + drill tracks, `setTrack(name, {restart})`, `restartMusic()`, `preloadDrillMusic()`, music button. `assets/audio/menu.mp3`, `assets/audio/drill.mp3`.
- `js/data/levels.js`: `LEVELS`, `DRILLS`, `DRILL_TIPS`. `js/data/swatches.js`.
- `js/screens/`: `home.js`, `levels.js`, `level.js`, `drill.js` (Start → `setTrack("drill")`; finish → `restartMusic()`; cleanup → menu), `nicework.js`, `setup.js` (first launch + Settings).
- `js/components/`: `drillAnimation.js` (court backdrop + glow, shadows, rig, helper), `motions.js`, `avatar.js`, `puppetRig.js` (generated), `recolor.js`, `jerseyNumber.js`, `playerCard.js`, `titleScreen.js`, `celebration.js`, `levelList.js`, `toast.js`.
- `js/progress.js`: saved state (`firstHandles.v1`: profile, completions, dev, music); `completeStep()`, stars, `getTotals()`, dev mode, music on/off.
- `js/ui.js`: helpers, `header()`, `logo()`, `GEAR_SVG`.
- `assets/avatar/`, `assets/scene/court.webp`, `assets/fonts/`, `art/source/`, `tools/avatar/`, `tools/test/`, `dev/animation-preview.html`.
- Pounds motion: `js/components/poundMotion.js` supplies the revised motion registered in `motions.js`. The animation lab in `dev/animation-preview.js` compares the original and revised variants. `tools/test/pack_animation_preview.mjs` packages the offline comparison.
- Combo motion: `js/components/comboMotion.js` chains aligned same-hand bounces; `motions.js` registers `pound-float`. `dev/pound-float-preview.html` + `.js` provide its standalone review lab. `tools/test/combo_check.mjs` checks floor/contact/stance/joins (`node tools/test/combo_check.mjs`).

## Chunk B: Level 1 content (DONE)
Reference: Coach Steve Dagostino ("Coach Dags"), "Basketball Dribbling Drills for Beginners", https://www.youtube.com/watch?v=8qvCSEG0SIQ (ages ~5–10). Pound dribble 0:25–1:51; floats 1:51–3:16. Tips: "Sit in your stance: knees bent, back straight" · "Push it, don't slap it: use your fingertips" · "Pound it low by your hip, sneak a peek up"; 9 pro tips; stars as above. Level 1 steps: 1-1/1-2 15 s, 1-3/1-4 20 s, 1-5/1-6 30 s, alternating left/right.

## Beta v1 work chunks
- **A, B, C, C2, Streetball UX pass:** DONE.
- **F. Course research:** proposed (above), waiting on Jon's OK.
- **Install as APK (any time):** PWA manifest + service worker + icon, then PWABuilder APK.
- **Then:** build the next levels' content + animations (one motion per new move in `motions.js`, a combo player for combo levels), then **E. polish + test with the player** (real devices, fixes queue, Pro tips panel), and painted art when Jon has it.

## Later modules (doors kept open)
- **Replay stars → upgrades (Jon, Dec 1):** repeating finished levels earns more stars to spend on upgrades and unlocks (locker items, colours). Completion counts are already saved per step (`completions[id].count`).
- **Avatar locker + unlockables (Jon):** shoes, shoe/sock colors, accessories (headband, wristbands, sleeves, goggles, balls), some unlocked by stars/levels. Fits the puppet: recolor masks for shoes/socks; accessories as image layers pinned to joints; the profile gains a `look` object; keep card and puppet in sync.
- **More audio:** sound effects (bounce, countdown, star tally), volume slider.
- **More course:** moving drills (walk/jog dribbling, zig-zag), two-ball drills, ball-control warmups (slaps, around the world, figure 8).
- Game-style level map (driveway → park → gym → arena) · park/driveway backgrounds · "upload a photo" avatar for other kids (needs an AI service + backend) · progressive celebrations · parent controls · Play Store release · 3D character (parked) · camera dribble counting · cross-device sync · skip-ahead progression.

## Design notes for keeping doors open
- Postures are reusable: `js/components/postures.js` exports `POSTURES` and `samplePosture(name, react)`. Spread the returned fields into a motion's pose; choose `low` for aggressive Pounds or `tall` when a future drill needs the previous higher stance. Ball paths, timing, arms, hair and cloth remain owned by the motion.
- Levels/steps are data; completions record stars; "step complete" is one signal.
- Colors are CSS variables; recolor reads the theme; the street skin is one file (`css/street.css`) and can be swapped.
- One avatar shared everywhere; tips and star challenges are data per drill.
- New moves = new motion entries in `motions.js`, not a new engine.
- Music has one home (`js/music.js`); celebration and level list are swappable components.
- Stay install-friendly: relative asset paths, everything cacheable for offline, own Back buttons.
