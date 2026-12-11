# Space Duel — native Python

A source-guided recreation of Atari's 1982 colour-vector arcade game. All four original game modes, linked-ship rigid-body motion, geometric enemy artwork, onslaught rounds, attract mode and real-time dual-POKEY sound are implemented as native Python. No arcade ROM, 6502 interpreter, prerecorded audio or separate emulator is needed to run it.

![Source-derived Space Duel vector artwork](docs/diagrams/vector-catalogue.svg)

## Quick start

Install Python 3.10 or newer and pygame-ce. The development Windows machine used Python 3.14.3 and pygame-ce 2.5.8.

```shell
python -m pip install -r requirements.txt
python play.py --glow
```

On Windows, `run.bat --glow` does the same thing. It starts in the game's silent attract sequence; press **2** (or Tab) to select a game and **1** (or Enter) to start. Free play is the default. Press **F10** for the optional single bezel, **F11** for fullscreen and **F2** for game options.

## Documentation

- [Run Help — complete controls and launch options](docs/RUN_HELP.md)
- [Technical white paper — original design, fixed-point mechanics, vector artwork and native POKEY synthesis](docs/TECHNICAL_WHITE_PAPER.md)
- [Fidelity and release notes — verified routines, remaining limitations and intentional exclusions](docs/FIDELITY.md)
- [Asset provenance and redistribution notes](assets/README.md)

## Gameplay controls

| Action | Solo: either keyboard side | Two players: red / P1 | Two players: green / P2 |
|---|---|---|---|
| Rotate left/right | A/D or Left/Right | A/D | Left/Right |
| Thrust | W or Up | W | Up |
| Fire | F, Space or Left Ctrl | F or Space | Right Ctrl |
| Shield | S, Down or either Shift | S or Left Shift | Down or Right Shift |

Solo station controls both linked ships. In competitive fighter mode, shooting the other fighter awards points without taking a life. The original shared-station damage and fuse mechanics are present.

## Verification

Run from the repository root:

```shell
python -m unittest discover -s tests -v
```

The release passed 188 automated tests (184 previous tests and four new display-layout tests). Prior development included controlled comparisons against the assembled Atari source for individual routines. This is **not a claim of complete frame-by-frame MAME equivalence**. The final bezel needs a live display check; see the fidelity notes for other limitations.

## Project scope and attribution

Original game, vector designs and sound programs: Atari. Historical assembly: [historicalsource/space-duel](https://github.com/historicalsource/space-duel). POKEY digital behaviour was checked against [MAME's POKEY implementation](https://github.com/mamedev/mame/blob/master/src/devices/sound/pokey.cpp). The optional bezel is the user-supplied Bezel Project artwork. The project is an unofficial source-guided recreation, not affiliated with Atari.

ROM-free does not mean rights-free. No redistribution license for the original artwork/sound tables or the supplied bezel has been verified; see [asset and licensing notes](assets/README.md) before publishing publicly. No project-wide open-source license is asserted by this package.
