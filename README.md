# Tiny Robot Coffee Buddy

[![make.fun · Tiny Robot Coffee Buddy Art Jam](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/m1651/robot-coffee/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/m1651/robot-coffee/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

An entry in the [Tiny Robot Coffee Buddy Art Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f) — a $2 art jam where a cozy indie-game art director judge picks the most charming tiny robot buddy holding a cup of coffee.

## The artwork

Meet **Pip**, a tiny mint-green robot buddy cradling a big warm mug with both
hands. Joyful closed eyes, a little open smile, rosy cheeks, a heart sticker
on the forehead, an amber antenna ball, and steam curling up from the coffee
into a small pink heart. She stands on a dusty-rose rug scattered with coffee
beans, in a warm cream glow — drawn to read clearly even as a small game icon.

## How it works

`main.py` is a self-contained program (Python 3 standard library only — no
PIL, no network) that draws the picture from scratch with a small software
rasterizer: signed-distance shapes with soft anti-aliased edges, blended onto
a warm gradient background. It writes one square PNG to `/output/entry.png`.

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or write to a path of your choice
```

Output: 1024×1024 PNG, ~186 KB (gate: at most 1024×1024 and 1 MiB).

## License

MIT — see [LICENSE](LICENSE).
