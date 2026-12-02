# Screen and element IDs

Jon and Claude use these to point at parts of the app ("DRL-10 is off-centre"). Screen code + number. Keep numbers stable: new parts get the next number. Selectors and the screenshot generator live in `tools/test/id_map.py` (run it to refresh the picture page).

## TTL · Title screen (opening screen)

| ID | Part | Selector |
|---|---|---|
| TTL-1 | Logo | `.title-screen .logo` |
| TTL-2 | Tagline | `.title-screen__tag` |
| TTL-3 | Tap to play | `.title-screen__tap` |

## HOM · Home (#/home)

| ID | Part | Selector |
|---|---|---|
| HOM-1 | Logo | `.home__brand` |
| HOM-2 | Greeting | `.greeting` |
| HOM-3 | Player card | `.player-card` |
| HOM-4 | Name + number plate | `.player-card__plate` |
| HOM-5 | Stats (stars, steps, reps) | `.player-card__stats` |
| HOM-6 | Edit player button | `.btn-settings` |
| HOM-7 | Play drills button | `.btn-cta` |
| HOM-8 | Music on/off (on every screen) | `.music-toggle` |

## PLR · Player editor (#/edit (and #/setup the first time))

| ID | Part | Selector |
|---|---|---|
| PLR-1 | Back | `.btn-back` |
| PLR-2 | Card preview | `.setup-preview` |
| PLR-3 | Name | `.field--grow` |
| PLR-4 | Jersey number | `.field--num` |
| PLR-5 | Jersey colour | `.swatches >> nth=0` |
| PLR-6 | Trim colour | `.swatches >> nth=1` |
| PLR-7 | Settings (music, developer mode) | `.panel--quiet` |
| PLR-8 | Reset progress | `.btn-danger` |
| PLR-9 | Save | `.setup-save` |

## TRN · Training (list of levels) (#/levels)

| ID | Part | Selector |
|---|---|---|
| TRN-1 | Back | `.btn-back` |
| TRN-2 | Screen title | `.topbar h1` |
| TRN-3 | Total stars | `.star-chip` |
| TRN-4 | Current level row | `.tile--current` |
| TRN-5 | Level ball badge | `.tile--current .ball` |
| TRN-6 | Progress bar | `.tile--current .tile__bar` |
| TRN-7 | Continue | `.tile--current .tile__end` |
| TRN-8 | Finished level row | `.tile--done >> nth=0` |
| TRN-9 | Locked level row | `.tile--locked >> nth=0` |
| TRN-10 | Court lines (background) | `screen area` |

## LVL · Level page (#/level/1, #/level/1b)

| ID | Part | Selector |
|---|---|---|
| LVL-1 | Back | `.btn-back` |
| LVL-2 | Level ball badge | `.ball--head` |
| LVL-3 | Level name | `.topbar--level h1` |
| LVL-4 | Level stars | `.star-chip` |
| LVL-5 | Version tabs | `.version-tabs` |
| LVL-6 | Version summary | `.version-sub` |
| LVL-7 | Finished step row | `.tile--done >> nth=0` |
| LVL-8 | Change stars button | `.tile__edit >> nth=0` |
| LVL-9 | Next step row | `.tile--current` |
| LVL-10 | Locked step row | `.tile--locked >> nth=0` |

## STR · Change stars (pop-up) (pop-up on the level page)

| ID | Part | Selector |
|---|---|---|
| STR-1 | Step label | `.sheet__kicker` |
| STR-2 | Heading | `.sheet .review__title` |
| STR-3 | Star choices | `.sheet .review__options` |
| STR-4 | Cancel | `[data-sheet="cancel"]` |
| STR-5 | Save | `[data-sheet="save"]` |

## DRL · Drill (#/drill/4a-1)

| ID | Part | Selector |
|---|---|---|
| DRL-1 | Back | `.btn-back` |
| DRL-2 | Step + hand | `.topbar__kicker` |
| DRL-3 | Move name | `.topbar--drill h1` |
| DRL-4 | Court (animation window) | `.anim` |
| DRL-5 | Hand cue | `.court-hud > span` |
| DRL-6 | Half-speed button | `.court-speed` |
| DRL-7 | Set length | `.practice-duration` |
| DRL-8 | Start drill | `[data-act="start"]` |
| DRL-9 | Dribble tips | `.practice-tips` |
| DRL-10 | Countdown ring + time left | `.timer` |
| DRL-11 | Lost it | `.btn-lost` |
| DRL-12 | Player | `drill scene box (150, 60, 100, 205)` |
| DRL-13 | Ball | `ball (drawn size)` |
| DRL-14 | Hoop | `drill scene box (165, 3, 70, 60)` |
| DRL-15 | Floor + court lines | `drill scene box (30, 190, 120, 40)` |

## CEL · Step complete (celebration) (pop-up after Done)

| ID | Part | Selector |
|---|---|---|
| CEL-1 | Title | `.celebrate__title` |
| CEL-2 | Art | `.celebrate__art` |

## DON · Nice work (rate your stars) (#/done/1-1)

| ID | Part | Selector |
|---|---|---|
| DON-1 | Header | `.bcast` |
| DON-2 | Question | `.review__title` |
| DON-3 | Star choices | `.review__options` |
| DON-4 | Your best | `.review__best` |
| DON-5 | Next step / next level | `.actions .btn-huge` |
| DON-6 | Retry | `.actions .btn-quiet >> nth=0` |
| DON-7 | Back | `.actions .btn-quiet >> nth=1` |
