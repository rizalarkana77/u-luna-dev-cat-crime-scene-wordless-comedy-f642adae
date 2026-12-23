# Cat Crime Scene: Wordless Comedy

![make.fun badge](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)
![rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/rizalarkana77/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/rank.svg)
![reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/rizalarkana77/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/reward.svg)

Entry for the make.fun competition
[Cat Crime Scene: Wordless Comedy](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae).

One frame, no words anywhere. An orange house cat sits bolt
upright beside the flower pot it has just knocked over -- chin
lifted, eyes wide and innocent, one paw still resting on the
fallen pot like a trophy it has won. Soil and the poor plant
sprawl across the rug, a coffee mug lies tipped on the other
side, soil paw prints lead away from the scene, and the picture
on the wall hangs crooked. Pride sparkles float around the
innocent face. The cat has clearly done all of it, and is
clearly proud of all of it -- that contrast is the whole joke,
readable at a glance with no caption, lettering or speech bubble.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

`main.py` (Python 3 standard library only, no PIL) rasterises
the scene into a pixel buffer at 2x, box-downscales it for
smooth edges, and encodes a 1024x1024 PNG with zlib/struct,
written to `$MAKEFUN_OUTPUT_DIR/entry.png` (falling back to
`/output`). The file size is validated against the 1 MiB gate
before writing. Deterministic: identical bytes every run.

## License

MIT -- see [LICENSE](LICENSE).
