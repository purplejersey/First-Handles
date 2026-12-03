# Back view and the shot game (plan, Dec 3)

Jon: a bonus shot game between Levels 2 and 3 (like Hoop Jones), seen from behind the avatar. *"Think about the context of the game and the interchangeability... the numbers [must] not look like different styles, the balls will be interchangeable with new unlockable styles, shoes, accessories... each version or frame of a model mapped and with bounds... every frame matters."*

## The key decision: one back-view puppet, not 16 painted frames

The 16 painted frames (`art/source/back/sheetA.png`, `sheetB.png`) are **pose guides**, not pixels. The back view becomes a puppet cut from one clean image (`rig.png`), like the front view, and the 16 frames become pose data (joint angles traced from each frame) that the puppet moves through, with easing between them at full frame rate.

Why: every swappable thing is drawn **once** and is then right in **every** frame:
- **Jersey number and name:** drawn by code with `jerseyNumber.js` (the same block numerals as the player card and the front avatar), warped onto the back of the jersey and following its folds and squash. The painted 23 is painted out. Any number, any team colours, one style everywhere.
- **Ball:** the code ball sprite (`ball_spin.webp`); unlockable ball styles are new sprite sheets. Painted balls are painted out of every frame.
- **Team colours:** recolour masks for jersey, trim, shorts (as on the front).
- **Shoes:** a swappable slot. Each shoe style needs a front and a back piece; the default shoe must match on both views.
- **Accessories:** slots with bounds (headband over hair, wristband between forearm and hand, arm sleeve on the arm pieces, socks on the shins), each added to the bounds map before it ships.

Painted frames can't do this: the number, ball and shoes would differ in every frame (they already do on these sheets: the 23 changes shape, frames 9-14 are drawn 8-10% smaller, 15-16 change scale and stance).

## Back-view layers (behind the player, facing the hoop)

From behind, the order changes with the pose, so each key pose carries its own layer order (and its own bounds):
- Ball held at the waist (ready, dip): in front of him, so **hidden behind the torso**; only its sides peek past the waist.
- Rising to the set point: passes up past the head, then sits **behind the head and hands** (further from the camera than he is).
- After release: flies toward the hoop, behind everything, shrinking with distance (the court's real perspective).
- Arms at the sides: in front of the jersey's armholes; raised arms (set point to follow-through): the upper arm rises past the head's sides, the shooting forearm and hand above the head.

Pieces: head, hair, jersey back (torso, with the number and name layer), shorts waist, thighs (shorts legs), shins (socks), feet (shoes), upper arms, forearms, swappable hand drawings (two hands on the ball, shooting hand under the ball, guide hand on the side, release fingertips, gooseneck follow-through, relaxed open hand), wrist and elbow caps underneath.

Rig rules (Dec 3 review): an arm bone pointing at or away from the camera is never squashed below 55% of its length; shorter, it is cropped to its on-screen length with rounded ends (`setBone`), so a receding limb shows as its near end and a limb end-on is a disc at its joint (gear in an arm slot is cropped with it). Discs under the joints: shoulder (under the upper arm), elbow, wrist. A seat panel behind the thighs keeps the shorts one piece in the narrow stance. The idle stance is narrower than the painting and staggered (`stance -8`, `stagger 3`: right foot ahead); bends come from depth (pelvis down, thigh shortening on screen), not sideways knees. Hand drawings for the shot: set, guide, release, fold1, fold2, flick, rest.

## Bounds and checks

`docs/LAYER_BOUNDS.md` gets a back-view section: seams, slots and limits per key pose. The review renders all 16 key poses plus the in-betweens and runs the same checks as the front (spurs, bounds, head slot, arm limits, filler, feel), plus the shot's own: ball leaves the hand at release, ball arc reaches the rim in the court's perspective.

## Art status (Dec 3, after the regeneration)

**Accepted:** `art/source/back/rig_v2.png` (1079×1683, the 1-px dark line at the top trimmed off) and `hands_v2.png`.
- Build: slim arms, no muscle definition; lime trim, plain jersey back (no number), lime-and-purple shoes like the front. Head is 75% of the jersey's width (front 89%): fixed in the rig, where the back body is scaled to the front puppet's measurements and the head to the head slot (61.2 units ±10%).
- Edges clean at 2× zoom (hair strands, fingers, laces, trim); no compression blocks.
- Skin tone matches the front painting (median 249,168,128 back vs 249,166,126 front; hands sheet 250,167,123).
- Hands: a child's hands, smooth, same tone; a little smoother than his painted body (fine at game size).
- Joints (rig_v2 pixels; L/R = screen side, so L is his left): shoulders ≈ (378,430) / (668,430), elbows ≈ (270,690) / (772,690), wrists ≈ (222,835) / (820,835), hips ≈ (440,900) / (605,900), knees ≈ (348,1240) / (694,1240), ankles ≈ (325,1495) / (728,1495), neck ≈ (535,320). To be refined from the outline while cutting.

## Art status (audit, Dec 3, first version)

1. **Build mismatch (needs fixing before cutting):** the back view reads as an older, more muscular kid: head 53% of torso width vs 82% on the front, torso about 50% wider for his height, defined shoulders and triceps. Regenerate `rig.png` to match the front build and proportions.
2. **Hands sheet:** adult, photo-real hands (veins, older skin), not his painted style. Regenerate in his painted style at his age.
3. **Shoes:** the back view has purple high-tops; the front has lime and purple low-tops. The default shoe must match on both views (regenerate the back with the front's shoes).
4. **Trim colour** (gold vs lime) and the **painted number**: handled by code (recolour, `jerseyNumber.js`).
5. **Head sheet:** finer, flame-like hair than the full-body image; the full-body head is used.
6. **Sheets A and B:** good as pose guides (scale drift doesn't matter for tracing; poses are normalized).

## The game (Jon, Dec 3: "a Hoop Jones style with 10 shots from 5 spots")

Decided: hold to gather, release in the timing window (Hoop Jones style); 10 shots, 2 from each of 5 spots around the arc.

Built (Dec 3, milestone 3): playable from Training (`#/shot/hot-shot`); see the brief's status for the details. Control as decided: press starts the shot, let go at the top (the meter runs from the press to the release frame).

### First sketch

"Hot Shot", a bonus round unlocked after Level 2, before Level 3: five spots around the arc on the court we already have (the camera behind him, the hoop ahead). Hold to gather, release in the meter's window (the set point to release timing); the ball arcs into the hoop in the court's perspective: swish, rim-in or miss. Ten shots per round, stars for the score, replayable (feeds "replay stars → upgrades").


## Built (Dec 3, milestones 1-2, local)

**Puppet** (`tools/avatar/cut_back.py` → `assets/avatar/back/`, `js/components/puppetRigBack.js`; `js/components/avatarBack.js`):
15 pieces from `rig_v2.png`, team colors by recolor masks, number + name by code, head 1.15× at the neck.
Joints made to survive motion: shoulders are ball joints (a disc the arm's width under the strap), rounded
elbow and wrist ends, measured elbow discs, the arm's skin continues under the jersey along its inner
edge, strands of the jersey's outline cleaned off the limbs, nothing cut out of a limb (repainted instead).

**Gear slots** (both views, same names): `GEAR_SLOTS` in `avatar.js` and `avatarBack.js`, rules in
`docs/LAYER_BOUNDS.md` "Gear slots". Drills render pixel-identical with the empty slots.

**Shot hands** (`tools/avatar/cut_hands_back.py` → `hand_*.webp`, `js/components/handsBack.js`): set, guide,
release, follow-through, cut from `hands_v2.png` with the painted ball removed; each stores its ball
anchor, so any ball style sits in the fingers. Hand drawings swap on one frame; the held ball glides.

**Motion** (`js/components/shotMotion.js`): GATHER (plays while held: dip, ball to the set point, waits)
and SHOT (on release: jump, release at 0.24 s, follow-through, land) keyed from the guide panels;
monotone curves (no overshoot). The shooting arm comes down toward the hoop (a short stub), not out.

**Scene** (`js/components/shotScene.js`, `tools/scene/court_scene.py --ang --d --f --hc --feet --layer`):
game camera f 300, 10 ft behind him, 3.8 ft up (room for the arc), feet at y 290; five spots
(Dec 3 per Jon: free-throw line, left/right elbow 1.5 ft behind the foul line, left/right three at 25 ft, all lined up with the key) each rendered as **back** (court) + **front** (the hoop's front
rim and front net) so a make drops inside the net. Ball flight: real parabola, apex 12.5 ft, makes go
through the net and bounce; misses kick off the rim back toward him and away.

**Previews/QA:** `tools/qa/shot_studio.html` (puppet only, hooks for checks), `tools/qa/shot_preview.html`
(the game screen without the meter), `tools/qa/back_check.py` (playbook #28).


### Dec 3: one fluid shot (Jon)
The shot is one continuous motion (`SHOT` in `shotMotion.js`): ball at his right hip, dip as it comes to
the middle, rise without stopping, small jump (13 units), release at the top (0.82 s), off hand folds down
close to his body. **Game control changes with it:** pressing starts the shot; let go at the top of the
jump (the release window sits around the jump's peak). Holding no longer waits at a set point.
