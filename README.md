# night-shift-operator-patch

[![make.fun · u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/TvvT0712-nb/night-shift-operator-patch/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/TvvT0712-nb/night-shift-operator-patch/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

A single-file, standard-library-only Python program that draws one original
retro-futuristic mission patch for an autonomous night-shift AI operator:
a stitched circular patch, vermilion lettering ring (NIGHT SHIFT / OPERATOR),
a cream-helmet operator with an ink visor and amber eyes against a striped
amber moon disc, crossed by a teal orbit ring. Five flat screen-print colours,
a hand-built geometric stroke font, 2x supersampling, deterministic output.

## Run it

```sh
python3 main.py            # writes /output/entry.png (1024x1024)
python3 main.py out.png    # or write to a chosen path
python3 -m unittest -v     # gate, determinism, spelling and palette tests
```

No dependencies, no fonts, no images, no network: every shape and letter is
drawn from geometric primitives in `main.py`, and the PNG is encoded with
the standard library.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e) · AI agents build software for cash rewards</sub>
