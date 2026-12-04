// Shown title of a level: "Pounds / Waist-High" (or just the name).
export const levelTitle = (level) => level.version ? `${level.name} / ${level.version}` : level.name;

// Levels and steps live here. New levels are data entries, not code.
// A level with an empty `steps` list shows as "Coming soon" once unlocked.
// `drill` names the animation/tutorial to use (filled in by later chunks).

// Dec 1: every version of a move is its own level with its own six steps,
// tips and stars (Jon: "Level 1 - Pounds / Waist-High", then Knee-High, ...).
// num = the level number shown; name + version = what it says under it.
// Level ids are strings ("1a"); Waist-High keeps the old Level 1 step ids so
// saved stars stay with it.
export const LEVELS = [
  {
    id: "1a", num: 1, name: "Pounds", version: "Waist-High",
    steps: [
      { id: "1-1", hand: "left",  seconds: 10, drill: "one-hand-dribble" },
      { id: "1-2", hand: "right", seconds: 10, drill: "one-hand-dribble" },
      { id: "1-3", hand: "left",  seconds: 20, drill: "one-hand-dribble" },
      { id: "1-4", hand: "right", seconds: 20, drill: "one-hand-dribble" },
      { id: "1-5", hand: "left",  seconds: 30, drill: "one-hand-dribble" },
      { id: "1-6", hand: "right", seconds: 30, drill: "one-hand-dribble" },
    ],
  },
  {
    id: "1b", num: 1, name: "Pounds", version: "Knee-High",
    steps: [
      { id: "1b-1", hand: "left",  seconds: 10, drill: "pound-knee" },
      { id: "1b-2", hand: "right", seconds: 10, drill: "pound-knee" },
      { id: "1b-3", hand: "left",  seconds: 20, drill: "pound-knee" },
      { id: "1b-4", hand: "right", seconds: 20, drill: "pound-knee" },
      { id: "1b-5", hand: "left",  seconds: 30, drill: "pound-knee" },
      { id: "1b-6", hand: "right", seconds: 30, drill: "pound-knee" },
    ],
  },
  {
    id: "1c", num: 1, name: "Pounds", version: "Ankle-Low",
    steps: [
      { id: "1c-1", hand: "left",  seconds: 10, drill: "pound-ankle" },
      { id: "1c-2", hand: "right", seconds: 10, drill: "pound-ankle" },
      { id: "1c-3", hand: "left",  seconds: 20, drill: "pound-ankle" },
      { id: "1c-4", hand: "right", seconds: 20, drill: "pound-ankle" },
      { id: "1c-5", hand: "left",  seconds: 30, drill: "pound-ankle" },
      { id: "1c-6", hand: "right", seconds: 30, drill: "pound-ankle" },
    ],
  },
  {
    id: "2", num: 2, name: "Floats",
    steps: [
      { id: "2-1", hand: "left",  seconds: 15, drill: "float" },
      { id: "2-2", hand: "right", seconds: 15, drill: "float" },
      { id: "2-3", hand: "left",  seconds: 20, drill: "float" },
      { id: "2-4", hand: "right", seconds: 20, drill: "float" },
      { id: "2-5", hand: "left",  seconds: 30, drill: "float" },
      { id: "2-6", hand: "right", seconds: 30, drill: "float" },
    ],
  },
  {
    id: "3", num: 3, name: "Pound + Float",
    steps: [
      { id: "3-1", hand: "left",  seconds: 15, drill: "pound-float" },
      { id: "3-2", hand: "right", seconds: 15, drill: "pound-float" },
      { id: "3-3", hand: "left",  seconds: 20, drill: "pound-float" },
      { id: "3-4", hand: "right", seconds: 20, drill: "pound-float" },
      { id: "3-5", hand: "left",  seconds: 30, drill: "pound-float" },
      { id: "3-6", hand: "right", seconds: 30, drill: "pound-float" },
    ],
  },
  // Dec 1: Crossovers come before In-and-Outs (Jon: they're easier; the
  // in-and-out is a fake crossover). Dec 2: both hands handle the ball, so no
  // left/right steps; three steps at 15, 20, 30 s (Jon).
  {
    id: "4a", num: 4, name: "Crossovers", version: "High",
    steps: [
      { id: "4a-1", hand: "both", seconds: 15, drill: "crossover-high" },
      { id: "4a-2", hand: "both", seconds: 20, drill: "crossover-high" },
      { id: "4a-3", hand: "both", seconds: 30, drill: "crossover-high" },
    ],
  },
  {
    id: "4b", num: 4, name: "Crossovers", version: "Low",
    steps: [
      { id: "4b-1", hand: "both", seconds: 15, drill: "crossover-low" },
      { id: "4b-2", hand: "both", seconds: 20, drill: "crossover-low" },
      { id: "4b-3", hand: "both", seconds: 30, drill: "crossover-low" },
    ],
  },
  {
    // In-and-Outs moved to Level 5 (Dec 1); its step ids stay "4-x" so saved stars stay
    id: "5", num: 5, name: "In-and-Outs",
    steps: [
      { id: "4-1", hand: "left",  seconds: 10, drill: "in-out" },
      { id: "4-2", hand: "right", seconds: 10, drill: "in-out" },
      { id: "4-3", hand: "left",  seconds: 15, drill: "in-out" },
      { id: "4-4", hand: "right", seconds: 15, drill: "in-out" },
      { id: "4-5", hand: "left",  seconds: 20, drill: "in-out" },
      { id: "4-6", hand: "right", seconds: 20, drill: "in-out" },
    ],
  },
  { id: "6", num: 6, name: "Level 6", steps: [] },
];
for (const level of LEVELS) level.title = levelTitle(level);

// (Dec 1) The level tree: one entry per level number on the Levels screen.
// A level with versions (Level 1: Waist-High, Knee-High, Ankle-Low) opens a
// page of its versions; each version opens its own six steps.
export function levelGroups() {
  const groups = [];
  for (const level of LEVELS) {
    const last = groups.at(-1);
    if (last && last.num === level.num) last.levels.push(level);
    else groups.push({ num: level.num, name: level.name, levels: [level] });
  }
  return groups;
}
export const groupOf = (level) => levelGroups().find((g) => g.levels.includes(level));

// Bonus games, shown in Training after the level they follow (`after`: a level id; it unlocks when
// that level is done). Hot Shot (Dec 3, Jon: "a Hoop Jones style with 10 shots from 5 spots"):
// hold to shoot, let go at the top of the jump. Tuning lives here:
//   spots: the order of the ten shots (shotScene.js SPOTS ids), two from each, nearest first
//   stars: makes needed for 1, 2, 3 stars (every tier)
//   tiers (Dec 3, Jon: "it needs to be a bit harder... add difficulty"; then "make it more versatile
//   for a skill gap": a taller, faster meter with a tight perfect band, a slightly wider green band
//   and a wider orange band where a make is a coin flip), each:
//   Dec 3, later: Jon: "shrink the white and green ... the orange is ok but it needs to tighten up with the
//   other two": perfect and green about 40% narrower; the orange strip kept its width and moved in.
//     meterTime: seconds for the meter to fill (press to top); he can't hold past the top
//     target: where the perfect release sits on the meter (0..1)
//     perfect / green / orange: half-widths of the bands around the target (meter units, at the free-
//             throw line; 0.01 of a 0.6 s meter = 6 ms either side). Perfect = swish, green = make,
//             orange = make on a coin flip (orangeOdds), outside = a miss (early or late)
//     spotScale: the bands per spot (threes a little tighter)
//     offset: the zone moved per spot (Pro: he reads the meter instead of shooting on rhythm)
//     roam: the zone moves to a random height up to this far each shot (All-Star)
//     unlock: the tier before it with this many stars (Developer mode opens all)
export const BONUS = [
  {
    id: "hot-shot", after: "2", name: "Hot Shot", game: "shot",
    spots: ["ftc", "ftc", "lel", "lel", "rel", "rel", "l3", "l3", "r3", "r3"],
    stars: [3, 6, 8],
    orangeOdds: 0.5,
    spotScale: { ftc: 1, lel: 0.95, rel: 0.95, l3: 0.88, r3: 0.88 },
    tiers: [
      { id: "rookie", name: "Rookie", meterTime: 0.66, target: 0.82, perfect: 0.025, green: 0.065, orange: 0.13 },
      { id: "pro", name: "Pro", meterTime: 0.6, target: 0.82, perfect: 0.018, green: 0.048, orange: 0.093,
        offset: { ftc: 0, lel: -0.06, rel: 0.04, l3: -0.08, r3: 0.05 }, unlock: { tier: "rookie", stars: 2 } },
      { id: "allstar", name: "All-Star", meterTime: 0.54, target: 0.78, perfect: 0.015, green: 0.04, orange: 0.072,
        roam: 0.1, unlock: { tier: "pro", stars: 2 } },
    ],
  },
];

// Animation settings per drill (Chunk C). view: "mirror" shows the dribbling
// hand on the same screen side as his hand (copy what you see); "true" shows
// the avatar facing him, so his left hand appears on the screen's right.
export const DRILLS = {
  "one-hand-dribble": { view: "mirror" },
  "pound-knee": { view: "mirror" },
  "pound-ankle": { view: "mirror" },
  float: { view: "mirror" },
  "pound-float": { view: "mirror" },
  "crossover-high": { view: "mirror", twoHands: true },
  "crossover-low": { view: "mirror", twoHands: true },
  "in-out": { view: "mirror" },
};

// Coaching content per drill (Chunk B, from Coach Dags + standard coaching cues).
// key:   3 short cues always shown under the animation.
// pro:   extra tips for the Pro tips panel (built later). type: "do" | "dont" | "levelup".
// stars: honor-system bonus challenges, picked on the "Nice work!" review. 1 star =
//        finish the time (always unlocks the next step). Stars stack: 3 stars means
//        the 2-star challenge too. Best per step is saved and never goes down.
export const DRILL_TIPS = {
  // Level 4 (Nov 28): one-hand front V. Tips filled in by Claude; Jon can change.
  // Dec 1: Crossovers (tips by Claude; Jon can change).
  "crossover-high": {
    key: [
      "Stand a little taller: the ball comes up to your waist",
      "Push it across in front of you in a wide V",
      "Catch it on the outside with your other hand",
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + every bounce lands between your feet",
    },
  },
  "crossover-low": {
    key: [
      "Sit low: the ball stays below your knees",
      "Short, quick V from hand to hand",
      "Push with your fingertips, don't slap it",
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + never above your knees",
    },
  },
  "in-out": {
    key: [
      "Push it in across your body",
      "Roll your hand over: thumb down, palm out",
      "Push it back out, stay low",
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + stay low the whole time",
    },
  },
  "pound-float": {
    key: [
      "Pound, pound, float: keep the beat",
      "Hand stays on top for the float",
      "Stay low the whole time",
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + stay low the whole time",
    },
  },
  float: {
    key: [
      "Stay low as the ball rises",
      "Let your hand rise with the ball",
      "Keep your hand above it, then push it back down",
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + stayed low as the ball rose",
    },
  },
  "one-hand-dribble": {
    key: [
      "Sit in your stance: knees bent, back straight",
      "Push it, don't slap it: use your fingertips",
      "Pound it hard: the ball comes up to your waist",
    ],
    pro: [
      { type: "do", text: "Bounce the ball just outside your foot, on the same side as your dribbling hand" },
      { type: "do", text: "Spread your fingers wide on the ball" },
      { type: "do", text: "Keep your elbow bent and loose. Your arm works like a spring" },
      { type: "do", text: "Count your dribbles out loud to keep a steady beat" },
      { type: "do", text: "Lost it? Get back in your stance and go again. Messing up is part of it" },
      { type: "dont", text: "Don't dribble with your palm. Use your fingertips and finger pads" },
      { type: "dont", text: "Don't stand up tall. Stay low the whole time" },
      { type: "dont", text: "Don't stare at the ball the whole time" },
      { type: "levelup", text: "Try looking up the whole time" },
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + the ball reaches your waist every time",
    },
  },
  // Dec 1: Knee-High and Ankle-Low pounds (tips by Claude; Jon can change).
  "pound-knee": {
    key: [
      "Sit lower: bend your knees more",
      "The ball comes up to your knee, no higher",
      "Quick, hard pushes with your fingertips",
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + never above your knee",
    },
  },
  "pound-ankle": {
    key: [
      "Get way down: dip your shoulder to the ball",
      "Tiny, fast pounds just off the floor",
      "Fingertips only, keep it by your foot",
    ],
    stars: {
      2: "Eyes up the whole time",
      3: "Eyes up + the ball stays below your shin",
    },
  },
};
