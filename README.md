# heyclank.dev

The website of [Clank](https://github.com/jon-lange/clank-bot), the AI desk robot you build yourself.

Plain HTML and CSS, and a few lines of JavaScript that play a clip while you can see it. No trackers, and nothing loads
from anyone else's server.

| | |
|---|---|
| `index.html` | The front page |
| `build/index.html` | The building guides. `guide.py` writes the steps |
| `media/` | Clips from Clank's film. Copy `film.mp4` again when `hardware/pictures/clank.mp4` changes in the robot's repo |

Look at it:

```bash
python3 -m http.server 8000
```

Check links, sizes and weight. GitHub runs this on every push:

```bash
python3 check.py
```

The building guide is written once, in the robot's repo. Bring a change over here, and never edit those steps by hand:

```bash
python3 guide.py ../clank/hardware/build-guide/README.md
```

A push to `main` puts it online.

## License

[Apache 2.0](LICENSE), like Clank. The font is Bricolage Grotesque, under [its own license](fonts/OFL.txt).
