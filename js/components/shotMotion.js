// Jump shot for the bonus shot game, seen from behind (docs/BACK_VIEW.md).
//
// Keyframes traced from the 16 pose guides (art/source/back/sheetA.png, sheetB.png; "guide"
// is the panel number). Two parts, to fit hold-to-gather / release-to-shoot:
//   GATHER  plays while the player holds: dip, ball up to the set point, then waits there
//   SHOT    plays on release: jump, release, follow-through, land, recover
// Pose fields are documented in avatarBack.js poseBack(). Arm angles: + = toward screen
// left (his left arm rises through +90 to +180), - = toward screen right (his right, the
// shooting arm, rises through -90 to -180); len < 1 = the bone points toward the hoop.
// ball: centre in the art's frame (pelvis x 0, floor y 258); free after the release.

export const BALL_R = 19;          // same ball size as the drills (motions.js R), so every ball style fits both

const arm = (ua, ul, fa, fl, h = 0, hp = "rest", hl = 1, ik = 0) => ({ u: [ua, ul], f: [fa, fl], h, hp, hl, ik });
// guide arm locked onto the ball's side (avatarBack.js poseBack: the hand's ball point on the ball)
const guide = (ua, ul, fa, fl, hp = "none", ik = 1, bend = 1) => ({ ...arm(ua, ul, fa, fl, 0, hp, 1, ik), bend });
const F = (n) => n / 60;          // Jon's frame labels (60 fps) as timing anchors
// hp: which hand shows (handsBack.js: set / release / follow on his right, guide on his left;
// "rest" = the painted hanging hand; "none" = hidden behind his body). hold: 0..1, how much the ball rides in his right hand
// (1 = at the hand's own anchor, so any ball style sits in his fingers) vs the keyed carry.

// Angles are written continuously (no jumps across +-180): a blend between two nearly equal
// directions written as -170 and 175 took the long way round and whipped the forearm a full turn
// (Jon, Dec 3: "the arms seem to flap around randomly"; check: tools/qa/back_motion.py). Each arm
// makes one clean move per phase: no waving back and forth.
//
// Arms that swing forward toward the hoop and up (or back down) use a negative 2D length: from behind
// the arm shortens to a point at the shoulder and grows the other way, flipped along its length (the
// right picture for a forward swing: its outer side stays outer). Swinging the angle round instead
// threw the elbow out sideways like a wing (back_motion, Dec 3).
// Jon's shot spec (Dec 3; target: his eight-pose sheet). Right-handed, camera straight behind him.
// One continuous motion from a two-handed gather at the right hip to a compact release above the
// right eyebrow; frame labels at 60 fps are the timing anchors (F(n)). Checks: back_motion.py spec.
//  0000-0016 gather and dip: both hands on the ball just in front of the right hip (hidden by his
//            body from behind; a sliver of orange beside the hip), elbows close to the ribs, hips and
//            knees bend together into a short dip
//  0016-0036 lift from the hip: the ball rises the instant the legs straighten, passing the right
//            ribs, chest and chin to the right eyebrow, behind his torso and head; the right elbow
//            comes forward (short on screen) and under the wrist; no stop at the set point
//  0036-0048 jump and release: heels up, off the floor, right arm extends up and slightly forward;
//            the left hand stays on the ball until the right elbow straightens, then opens; release
//            near the apex (F(46))
//  0048-0064 wrist flick and hold: forearm and fingers aimed at the hoop (into the screen): the hand
//            folds toward it, so from behind it shortens with the fingertips over the wrist (hl),
//            wrist above the elbow, upper arm by the ear; the left hand stays by the face, then
//            relaxes first; the shooting hand holds as the feet come down
//  0064-0096 land and recover: forefeet near the takeoff point, knees bend to absorb, right hand
//            still up at first contact, then the arm folds down as he straightens to a ready stance
export const GATHER = [];        // (kept for older callers: the shot is one motion now)

// Dec 3 review of shot_reel4: the legs finished the dip before the ball lifted (a knee bob, then an
// arm raise); take-off and landing looked like standing; the guide hand left the ball; the release
// hand stayed open. Keys from the revision brief: the ball rises with the hips from the bottom of the
// dip (F16 -> F20), heels peel (F32-F39), a readable flight (apex F49), release still rising (F45),
// compact flick drawing, forefeet first then compression (F61 -> F66). Checks: back_motion.py review,
// shot_handoff.py.
export const SHOT = [
  // F0 is the top of a dribble (DRIBBLE below): ball at the right hip under the right hand, the off
  // hand hanging; the off hand comes onto the ball during the gather (Dec 3: he dribbles at the line
  // and the shot starts when the ball is back at the hip)
  { t: F(0), guide: 1, pose: { drop: 0, squash: 1, heel: 0, stance: -8, cropBlend: 1, armL: guide(11, 1, 9, 1, "rest", 0, 1), armR: arm(-9.0, 0.86, -21.24, 0.546, 7.87, "dribble", 0.5) }, hold: 0, ball: [30.5, 147.0] },
  { t: F(2), pose: { cropBlend: 1, drop: 0.942, squash: 0.991, kneeOut: 0.06, heel: 0.014, head: { drop: 0.094 }, armL: { ...guide(10.727, 1, 4.133, 1.005, "rest", 0.055, 1) }, armR: arm(-9.75, 0.882, -7.02, 0.352, -6.35, "dribble", 0.5) }, hold: 0, ball: [27.393, 145.6] },   // the contact hand rides the ball in to the gather
  { t: F(4), pose: { cropBlend: 1, drop: 3.263, squash: 0.97, kneeOut: 0.21, heel: 0.047, head: { drop: 0.333 }, armL: { ...guide(10.062, 1, -7.688, 1.019, "rest", 0.188, 1) }, armR: arm(-10.5, 0.905, 7.21, 0.526, -9.2, "none", 1) }, hold: 0, ball: [25.75, 141.5] },   // the contact hand rides the ball in to the gather
  { t: F(6), pose: { cropBlend: 1, drop: 6.202, squash: 0.944, kneeOut: 0.405, heel: 0.088, head: { drop: 0.656 }, armL: { ...guide(9.242, 1, -22.289, 1.035, "rest", 0.352, 1) }, armR: arm(-11.25, 0.927, 20.11, 0.56, -10.73, "none", 1) }, hold: 0, ball: [22.391, 137.611] },   // the contact hand rides the ball in to the gather
  { t: F(8), pose: { drop: 9, cropBlend: 0, kneeOut: .6, squash: 0.92, head: { drop: 1 }, armR: arm(-12.0, 0.95, 34.16, 0.522, -13.41, "none", 1) }, hold: 0, ball: [21, 136] },   // the hidden hand keeps the dribble top's turn (180) until the set hand shows at F36 at 180 too
  { t: F(16), guide: 2, pose: { drop: 20, kneeOut: 1.5, squash: 0.84, head: { drop: 3 }, armL: guide(6, 1, -80, 1.1), armR: arm(-7, 1, 20, .6, 46.25, "none") }, hold: 0, ball: [21, 146] },
  // first push: four frames off the bottom, hips and ball are both already rising
  { t: F(20), pose: { drop: 15, kneeOut: 1.2, squash: 0.87, head: { drop: 2.2 }, armR: arm(-8, .98, 35, .7, 54.0, "none") }, hold: 0, ball: [21, 133] },
  { t: F(26), guide: 3, pose: { drop: 8, kneeOut: 0.8, squash: 0.94, head: { drop: 1 }, armL: guide(20, .85, -110, 1.05), armR: arm(-11, .8, 95, .85, 28.13, "none") }, hold: 0, ball: [20, 102] },
  { t: F(32), pose: { drop: 2, kneeOut: 0.2, squash: 1, head: { drop: 0 }, heel: .5, armL: guide(60, .62, -130, 1, "none", 1, .25), armR: arm(-8, .25, 160, .6, -2.75, "none") }, hold: .3, ball: [17, 62] },
  { t: F(34), pose: { armL: guide(80, .7, -138, 1, "none", 1, -.2) } },
  { t: F(36), guide: 4, pose: { drop: 0, kneeOut: 0, heel: 1, lift: 0, armL: guide(100, .8, -145, 1, "guide", 1, -.6), armR: arm(5, -.3, 180, .55, 0, "set") }, hold: 1, ball: [18, 24] },
  { t: F(39), pose: { lift: 3, armL: guide(105, .95, -147, 1, "guide", 1, -1), armR: arm(5, -.45, 180, .65, 10, "set") }, hold: 1, ball: [19, 14] },
  { t: F(41), pose: { armL: guide(108, 1, -150, 1, "guide", 1, -1) } },
  // final push: the shooting hand takes over, the guide fingertips peel off the ball's side
  { t: F(42), pose: { lift: 10, squash: 1.01, stance: -8, armL: { ...arm(190, .95, -135, .92, 0, "guide", .5, .5), bend: -1 }, armR: arm(5, -.65, 180, .8, 20, "release") }, hold: 1, ball: [20, 0] },
  // release shortly before the apex, the arm still extending (an arm stopping at the release made the ball pop)
  { t: F(45), guide: 5, release: true, pose: { lift: 15, squash: 1.02, head: { drop: -1 }, armL: guide(178, .57, -146, .6, "guide", 0, -1), armR: arm(5, -.86, 180, .93, 22, "release") }, hold: 1, ball: [16, -18] },
  { t: F(46), pose: { armR: arm(5, -.9, 180, .96, 12, "fold1") } },
  { t: F(47), pose: { armR: arm(4, -.93, 180, .98, 5, "fold2") } },
  { t: F(48), guide: 6, pose: { lift: 16.5, stance: -7, armR: arm(4, -.95, 180, 1, 0, "flick") } },
  // the guide hand rises with the flick but stays lower and softer: elbow bent, hand by the side of his head
  { t: F(49), pose: { armL: guide(166, .66, -168, 1, "guide", 0, -1) } },
  { t: F(52), pose: { lift: 15.5, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  { t: F(54), pose: { armL: guide(165, .66, -166, 1, "guide", 0, -1) } },
  { t: F(56), pose: { armL: arm(165, 0.65, -166, 0.98, 0, "guide", 0.98), lift: 9, stance: -7.5, head: { drop: 0 }, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  // forefeet first, then the heels settle as the hips keep sinking
  { t: F(58), pose: { armL: arm(165, 0.60, -166, 0.93, 0, "guide", 0.91) } },
  { t: F(60), pose: { armL: arm(166, 0.54, -166, 0.84, 0, "guide", 0.80), lift: 2.5, stance: -8, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  { t: F(61), guide: 7, pose: { lift: 0, heel: 1, drop: 2, squash: 1, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  { t: F(62), pose: { armL: arm(166, 0.45, -166, 0.73, 0, "guide", 0.67) } },
  { t: F(63), pose: { armL: arm(166, 0.41, -164, 0.66, 0, "guide", 0.60) } },
  { t: F(64), pose: { armL: arm(166, 0.35, -160, 0.60, 0, "guide", 0.53) } },
  { t: F(65), pose: { armL: arm(166, 0.30, -152, 0.54, 0, "guide", 0.45) } },
  { t: F(66), pose: { armL: arm(165, 0.24, -143, 0.48, 0, "guide", 0.38), drop: 17.5, kneeOut: 1.2, squash: 0.89, head: { drop: 2 }, heel: 0, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  // recovery: he rises out of the landing; the shooting arm lowers a beat behind the guide arm
  { t: F(67), pose: { armL: arm(163, 0.18, -131, 0.43, 0, "guide", 0.32) } },
  { t: F(68), pose: { armL: arm(158, 0.12, -118, 0.38, 0, "rest", 0.26) } },
  { t: F(69), pose: { armL: arm(142, 0.07, -104, 0.33, 0, "rest", 0.21) } },
  { t: F(70), pose: { armL: arm(73, 0.04, -89, 0.30, 0, "rest", 0.18), drop: 13, kneeOut: 1, armR: arm(4, -.96, 180, 1, 0, "flick") } },
  { t: F(71), pose: { armL: arm(29, 0.09, -74, 0.27, 0, "rest", 0.16) } },
  { t: F(72), pose: { armR: arm(4, -0.92, 180, 0.96, 0, "flick", 0.95), armL: arm(19, 0.15, -59, 0.25, 0, "rest", 0.15) } },
  { t: F(73), pose: { armL: arm(16, 0.21, -44, 0.25, 0, "rest", 0.16) } },
  { t: F(74), pose: { armR: arm(2, -0.82, 175, 0.83, 0, "flick", 0.80), armL: arm(15, 0.28, -30, 0.26, 0, "rest", 0.18) } },
  { t: F(75), pose: { armL: arm(15, 0.35, -17, 0.27, 0, "rest", 0.21), drop: 9, kneeOut: 0.6, squash: 0.95, head: { drop: 0.8 } } },
  { t: F(76), pose: { armR: arm(-1, -0.66, 163, 0.60, 0, "flick", 0.60), armL: arm(15, 0.41, -5, 0.29, 0, "rest", 0.26) } },
  { t: F(77), pose: { armR: arm(-2, -0.57, 154, 0.48, 0, "flick", 0.49), armL: arm(16, 0.48, 4, 0.32, 0, "rest", 0.32) } },
  { t: F(78), pose: { armR: arm(-5, -0.47, 144, 0.37, 0, "flick", 0.38), armL: arm(17, 0.54, 12, 0.35, 0, "rest", 0.38) } },
  { t: F(79), pose: { armR: arm(-8, -0.36, 132, 0.28, 0, "rest", 0.29), armL: arm(18, 0.60, 16, 0.41, 0, "rest", 0.45) } },
  { t: F(80), pose: { armR: arm(-13, -0.25, 120, 0.22, 0, "rest", 0.21), armL: arm(19, 0.66, 18, 0.48, 0, "rest", 0.53) } },
  { t: F(81), pose: { armR: arm(-22, -0.14, 107, 0.18, 0, "rest", 0.17), armL: arm(19, 0.72, 18, 0.56, 0, "rest", 0.60) } },
  { t: F(82), pose: { armR: arm(-70, -0.04, 94, 0.16, 0, "rest", 0.15), armL: arm(20, 0.77, 18, 0.64, 0, "rest", 0.67) } },
  { t: F(83), pose: { armR: arm(11, 0.10, 81, 0.16, 0, "rest", 0.17) } },
  { t: F(84), pose: { armR: arm(-3, 0.22, 67, 0.17, 0, "rest", 0.21), armL: arm(21, 0.86, 18, 0.80, 0, "rest", 0.80) } },
  { t: F(85), pose: { armR: arm(-9, 0.33, 54, 0.22, 0, "rest", 0.29), drop: 3, kneeOut: 0.2, squash: .99 } },
  { t: F(86), pose: { armR: arm(-12, 0.45, 41, 0.30, 0, "rest", 0.38), armL: arm(22, 0.94, 18, 0.92, 0, "rest", 0.91) } },
  { t: F(87), pose: { armR: arm(-15, 0.56, 29, 0.42, 0, "rest", 0.49) } },
  { t: F(88), pose: { armR: arm(-17, 0.66, 18, 0.56, 0, "rest", 0.60), armL: arm(23, 0.98, 18, 0.98, 0, "rest", 0.98) } },
  { t: F(90), pose: { armR: arm(-20, 0.84, -1, 0.81, 0, "rest", 0.80), armL: arm(23, 1.00, 18, 1.00, 0, "rest", 1.00), drop: 1 } },
  { t: F(92), pose: { armR: arm(-21, 0.96, -14, 0.96, 0, "rest", 0.95) } },
  { t: F(94), pose: { armR: arm(-22, 1.00, -19, 1.00, 0, "rest", 1.00) } },
  { t: F(96), guide: 8, pose: { armR: arm(-22, 1.00, -19, 1.00, 0, "rest", 1.00), armL: arm(23, 1.00, 18, 1.00, 0, "rest", 1.00), drop: 0, kneeOut: 0, squash: 1 } },
];
export const RELEASE_T = SHOT.find((k) => k.release).t;

// A casual dribble at the spot, in a loop (Dec 3, Jon: "a dribble animation like he's casually
// dribbling at the foul line"). Its first and last keys are the shot's first frame (ball at the
// right hip under the right hand), so the loop repeats seamlessly and the shot can start at any top
// of the dribble. One bounce every 32 frames (~0.53 s): the hand pushes, the ball hits the floor at
// F14 (DRIBBLE_HIT) and comes back up into the hand, the knees give a little with the push.
// generated by tools/qa/dribble_keys.py: one hand drawing (dribble) within 10 deg of the forearm; push F0-F6, floor F15, catch F24; release 6.00/frame
export const DRIBBLE_T = F(30), DRIBBLE_HIT = F(15), DRIBBLE_FLOOR = 250.0;   // the bounce: ball bottom (art y; the soles are at 258, so this is ahead of his feet)
export const DRIBBLE = [
  { t: F(0), pose: { drop: 0.0, squash: 1, heel: 0, stance: -8, cropBlend: 1, armL: guide(11, 1, 9, 1, "rest", 0, 1), armR: arm(-9.0, 0.86, -21.24, 0.546, 7.87, "dribble", 0.5) }, hold: 0, ball: [30.5, 147.0] },
  { t: F(1), pose: { drop: 0.074, armR: arm(-8.89, 0.863, -21.33, 0.507, 7.59, "dribble", 0.547) }, hold: 0, ball: [30.5, 147.5] },
  { t: F(2), pose: { drop: 0.259, armR: arm(-8.61, 0.87, -20.59, 0.496, 6.52, "dribble", 0.593) }, hold: 0, ball: [30.5, 149.0] },
  { t: F(3), pose: { drop: 0.5, armR: arm(-8.25, 0.88, -18.79, 0.519, 4.51, "dribble", 0.64) }, hold: 0, ball: [30.5, 151.5] },
  { t: F(4), pose: { drop: 0.741, armR: arm(-7.89, 0.89, -16.43, 0.506, 2.13, "dribble", 0.76) }, hold: 0, ball: [30.5, 155.0] },
  { t: F(5), pose: { drop: 0.926, armR: arm(-7.61, 0.897, -12.86, 0.541, -1.28, "dribble", 0.88) }, hold: 0, ball: [30.5, 159.5] },
  { t: F(6), pose: { drop: 1.0, armR: arm(-7.5, 0.9, -8.73, 0.63, -5.22, "dribble", 1.0) }, hold: 0, ball: [30.5, 165.0] },
  { t: F(7), pose: { drop: 1.047, armR: arm(-7.57, 0.9, -7.55, 0.696, -6.34, "dribble", 0.988) }, hold: 0, ball: [31.021, 171.148] },
  { t: F(8), pose: { drop: 1.15, armR: arm(-7.76, 0.9, -6.57, 0.74, -7.53, "dribble", 0.975) }, hold: 0, ball: [31.526, 177.593] },
  { t: F(9), pose: { drop: 1.253, armR: arm(-8.0, 0.9, -5.78, 0.765, -8.75, "dribble", 0.962) }, hold: 0, ball: [32.0, 184.333] },
  { t: F(10), pose: { drop: 1.3, armL: guide(12, 1, 10, 1, "rest", 0, 1), armR: arm(-8.24, 0.9, -5.2, 0.773, -9.82, "dribble", 0.95) }, hold: 0, ball: [32.428, 191.37] },
  { t: F(11), pose: { drop: 1.248, armR: arm(-8.43, 0.9, -5.04, 0.771, -10.32, "dribble", 0.947) }, hold: 0, ball: [32.798, 198.704] },
  { t: F(12), pose: { drop: 1.124, armR: arm(-8.5, 0.9, -5.5, 0.766, -9.97, "dribble", 0.944) }, hold: 0, ball: [33.098, 206.333] },
  { t: F(13), pose: { drop: 0.976, armR: arm(-8.52, 0.9, -6.39, 0.757, -8.96, "dribble", 0.941) }, hold: 0, ball: [33.319, 214.259] },
  { t: F(14), pose: { drop: 0.852, armR: arm(-8.57, 0.899, -7.45, 0.744, -7.62, "dribble", 0.939) }, hold: 0, ball: [33.454, 222.481] },
  { t: F(15), pose: { drop: 0.8, armR: arm(-8.66, 0.897, -8.65, 0.729, -6.0, "dribble", 0.936) }, hold: 0, ball: [33.5, 231.0] },
  { t: F(16), pose: { drop: 0.783, armR: arm(-8.76, 0.895, -9.86, 0.713, -4.13, "dribble", 0.933) }, hold: 0, ball: [33.454, 222.481] },
  { t: F(17), pose: { drop: 0.737, armR: arm(-8.88, 0.892, -10.95, 0.701, -2.06, "dribble", 0.93) }, hold: 0, ball: [33.319, 214.259] },
  { t: F(18), pose: { drop: 0.67, armR: arm(-9.0, 0.89, -11.8, 0.693, 0.08, "dribble", 0.948) }, hold: 0, ball: [33.098, 206.333] },
  { t: F(19), pose: { drop: 0.591, armR: arm(-9.12, 0.888, -12.26, 0.691, 2.03, "dribble", 0.965) }, hold: 0, ball: [32.798, 198.704] },
  { t: F(20), pose: { drop: 0.509, armR: arm(-9.24, 0.885, -12.21, 0.695, 3.37, "dribble", 0.983) }, hold: 0, ball: [32.428, 191.37] },
  { t: F(21), pose: { drop: 0.43, armL: guide(13, 1, 12, 1, "rest", 0, 1), armR: arm(-9.34, 0.883, -11.91, 0.701, 4.01, "dribble", 1.0) }, hold: 0, ball: [32.0, 184.333] },
  { t: F(22), pose: { drop: 0.363, armR: arm(-9.43, 0.881, -11.67, 0.707, 4.04, "dribble", 1.0) }, hold: 0, ball: [31.526, 177.593] },
  { t: F(23), pose: { drop: 0.317, armR: arm(-9.48, 0.88, -11.52, 0.711, 3.5, "dribble", 1.0) }, hold: 0, ball: [31.021, 171.148] },
  { t: F(24), pose: { drop: 0.3, armR: arm(-9.5, 0.88, -11.46, 0.712, 2.57, "dribble", 1.0) }, hold: 0, ball: [30.5, 165.0] },
  { t: F(25), pose: { drop: 0.278, armR: arm(-9.46, 0.879, -13.8, 0.586, 3.85, "dribble", 0.907) }, hold: 0, ball: [30.5, 159.5] },
  { t: F(26), pose: { drop: 0.222, armR: arm(-9.37, 0.875, -16.55, 0.508, 5.58, "dribble", 0.813) }, hold: 0, ball: [30.5, 155.0] },
  { t: F(27), pose: { drop: 0.15, armR: arm(-9.25, 0.87, -19.22, 0.475, 7.42, "dribble", 0.72) }, hold: 0, ball: [30.5, 151.5] },
  { t: F(28), pose: { drop: 0.078, armR: arm(-9.13, 0.865, -21.38, 0.463, 8.93, "dribble", 0.647) }, hold: 0, ball: [30.5, 149.0] },
  { t: F(29), pose: { drop: 0.022, armR: arm(-9.04, 0.861, -22.08, 0.488, 9.13, "dribble", 0.573) }, hold: 0, ball: [30.5, 147.5] },
  { t: F(30), pose: { drop: 0.0, squash: 1, heel: 0, stance: -8, cropBlend: 1, armL: guide(11, 1, 9, 1, "rest", 0, 1), armR: arm(-9.0, 0.86, -21.24, 0.546, 7.87, "dribble", 0.5) }, hold: 0, ball: [30.5, 147.0] },
];
// keys out of time order sample garbage (an F50 key filed after F52 made the guide hand jerk out for
// a frame, Dec 3): refuse to load instead
for (const [name, ks] of Object.entries({ GATHER, SHOT })) ks.forEach((k, i) => {
  if (i && k.t <= ks[i - 1].t) throw new Error(`shotMotion: ${name} key ${i} (t ${(k.t * 60).toFixed(0)}) is not after key ${i - 1}`);
});

// ---------- sampling ----------
// Monotone cubic (Fritsch-Carlson) per number: smooth through every key, never overshoots,
// so a joint never swings past where the guide puts it.
function flatten(o, pre = "", out = {}) {
  for (const [k, v] of Object.entries(o)) {
    if (typeof v === "number") out[pre + k] = v;
    else if (Array.isArray(v)) v.forEach((x, i) => { out[`${pre}${k}.${i}`] = x; });
    else if (v && typeof v === "object") flatten(v, `${pre}${k}.`, out);
  }
  return out;
}
function unflatten(flat) {
  const out = {};
  for (const [path, v] of Object.entries(flat)) {
    const ks = path.split(".");
    let o = out;
    ks.forEach((k, i) => {
      if (i === ks.length - 1) { o[k] = v; return; }
      if (!(k in o)) o[k] = /^\d+$/.test(ks[i + 1]) ? [] : {};
      o = o[k];
    });
  }
  return out;
}
function monotone(ts, ys, t) {
  const n = ts.length;
  if (t <= ts[0]) return ys[0];
  if (t >= ts[n - 1]) return ys[n - 1];
  let i = 0; while (t > ts[i + 1]) i++;
  const d = (k) => (ys[k + 1] - ys[k]) / (ts[k + 1] - ts[k]);
  const m = (k) => {
    if (k === 0 || k === n - 1) return 0;              // ease out of the first key and into the last
    const a = d(k - 1), b = d(k);
    if (a * b <= 0) return 0;                          // a turning point: flat, no overshoot
    const h0 = ts[k] - ts[k - 1], h1 = ts[k + 1] - ts[k];
    const w1 = 2 * h1 + h0, w2 = h1 + 2 * h0;
    return (w1 + w2) / (w1 / a + w2 / b);              // weighted harmonic mean (Fritsch-Carlson)
  };
  const h = ts[i + 1] - ts[i], s = (t - ts[i]) / h;
  const h00 = 2 * s ** 3 - 3 * s ** 2 + 1, h10 = s ** 3 - 2 * s ** 2 + s, h01 = -2 * s ** 3 + 3 * s ** 2, h11 = s ** 3 - s ** 2;
  return h00 * ys[i] + h10 * h * m(i) + h01 * ys[i + 1] + h11 * h * m(i + 1);
}

// Every key carries the full pose (missing fields filled from the key before), so each
// channel has a value at every key.
const HAND_FADE = 0.05;      // s: the held ball glides from one hand's anchor to the next (the drawings swap at once)
// A key that leaves a field out gets it from the keys either side, in proportion to time (it used
// to copy the previous value, so an in-between key for one arm froze the other arm, which then
// snapped to catch up: back_motion, Dec 3). Before the first key that sets a field: the rest pose.
function filled(keys, rest) {
  const own = keys.map((k) => {
    const f = flatten(k.pose);
    for (const s of ["L", "R"]) delete f[`arm${s}.hp`];   // hand ids are not numbers: handled as steps
    return f;
  });
  const chans = new Set([...Object.keys(flatten(rest)), ...own.flatMap((f) => Object.keys(f))]);
  const r0 = flatten(rest);
  const out = keys.map(() => ({}));
  for (const ch of chans) {
    if (ch.endsWith(".hp")) continue;
    const set = own.map((f, i) => (ch in f ? i : -1)).filter((i) => i >= 0);
    keys.forEach((k, i) => {
      if (ch in own[i]) { out[i][ch] = own[i][ch]; return; }
      const a = [...set].reverse().find((j) => j < i), b = set.find((j) => j > i);
      if (a === undefined && b === undefined) out[i][ch] = r0[ch] ?? 0;
      else if (a === undefined) out[i][ch] = r0[ch] ?? own[b][ch];
      else if (b === undefined) out[i][ch] = own[a][ch];
      else out[i][ch] = own[a][ch] + (own[b][ch] - own[a][ch]) * (k.t - keys[a].t) / (keys[b].t - keys[a].t);
    });
  }
  // the ball and its hold weight fill the same way (copying froze the ball for two frames, then it
  // jumped 24 units, Dec 3); after the last key that has a ball, there is no held ball
  const withBall = keys.map((k, i) => (k.ball ? i : -1)).filter((i) => i >= 0);
  const lastBall = withBall[withBall.length - 1];
  keys.forEach((k, i) => {
    if (i > lastBall) { out[i].hold = 0; return; }
    const a = [...withBall].reverse().find((j) => j <= i), b = withBall.find((j) => j >= i);
    const f = a === b || a === undefined ? 0 : (k.t - keys[a].t) / (keys[b].t - keys[a].t);
    const A = keys[a ?? b], Bk = keys[b];
    out[i]["ball.0"] = A.ball[0] + (Bk.ball[0] - A.ball[0]) * f;
    out[i]["ball.1"] = A.ball[1] + (Bk.ball[1] - A.ball[1]) * f;
    out[i].hold = (A.hold ?? 0) + ((Bk.hold ?? 0) - (A.hold ?? 0)) * f;
  });
  return out;
}
// a key that doesn't mention an arm keeps that arm's hand (it used to reset to "rest", so a legs-only
// or guide-only key flashed the painted hand into view and broke the held ball's anchor, Dec 3)
const handAt = (keys, side, i) => {
  for (let j = i; j >= 0; j--) { const hp = keys[j].pose[`arm${side}`]?.hp; if (hp) return hp; }
  return "rest";
};
const cache = new WeakMap();
/** Pose (plus ball centre while held) at time t seconds into a key list. */
export function sampleKeys(keys, t, rest) {
  if (!cache.has(keys)) cache.set(keys, filled(keys, rest));
  const fk = cache.get(keys), ts = keys.map((k) => k.t), out = {};
  const chans = new Set(fk.flatMap((f) => Object.keys(f)));
  for (const ch of chans) {
    // a channel that stops (the held ball after its last key) only covers the keys that have it
    const idx = fk.map((f, i) => (ch in f ? i : -1)).filter((i) => i >= 0);
    if (t > ts[idx[idx.length - 1]] + 1e-9) continue;
    out[ch] = monotone(idx.map((i) => ts[i]), idx.map((i) => fk[i][ch]), t);
  }
  const u = unflatten(out);
  const { ball, hold, ...pose } = u;
  let i = 0; while (i < keys.length - 1 && t >= keys[i + 1].t) i++;
  for (const s of ["L", "R"]) {
    const a = pose[`arm${s}`] || (pose[`arm${s}`] = {});
    a.hp = handAt(keys, s, i);
    a.hpFrom = i > 0 ? handAt(keys, s, i - 1) : a.hp;
    a.mix = Math.min(1, Math.max(0, (t - keys[i].t) / HAND_FADE));
    // snap (opt-in, the dribble, Dec 3): the next key changes drawing with a very different hand
    // turn; hold this key's turn until it (blending the turn would spin the old drawing for a frame)
    const nx = keys[i + 1];
    if (nx?.snap && t > keys[i].t && handAt(keys, s, i + 1) !== a.hp) a.h = fk[i][`arm${s}.h`] ?? a.h;
  }
  return { pose, ball, hold };
}
