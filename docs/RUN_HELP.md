# Space Duel — Run Help

## 1. Install and launch

From the extracted project directory, with Python available on your PATH:

```shell
python -m pip install -r requirements.txt
python play.py --glow
```

Windows users may run `run.bat --glow`. Python 3.10+ is required by the code's type annotations; the development player's setup was Python 3.14.3 / pygame-ce 2.5.8. The engine tests require only Python's standard library. pygame-ce is required for interactive graphics and sound.

The normal startup is the attract demonstration, with free play enabled. Press **2** or **Tab** to enter selection and recall the last selected mode; repeat to cycle the available modes, then press **1** or **Enter** to start. Under paid play, press **5** for a credit; one-player modes cost one and two-player modes cost two. More elaborate coinage DIP options are deliberately not exposed. `--no-attract` opens the selection screen immediately.

## 2. The four modes

| Mode | Description | Direct launch |
|---|---|---|
| Single fighter | One red ship | `--direct` or `--fighters solo` |
| Two fighters | Independent scores, lives and opponent-shot rewards | `--fighters two` |
| Single station | One player controls both linked ships | `--station solo` |
| Two-player station | Independent controls, shared station and combined score | `--station two` |

Explicit launch flags bypass the coin/selection screen. They are useful for testing. Normal play uses the original selector artwork.

## 3. Keyboard

| Function | Single-player | Red player in multiplayer | Green player in multiplayer |
|---|---|---|---|
| Rotate left | A / Left | A | Left |
| Rotate right | D / Right | D | Right |
| Thrust | W / Up | W | Up |
| Fire | F / Space / Left Ctrl | F / Space | Right Ctrl |
| Shield | S / Down / either Shift | S / Left Shift | Down / Right Shift |

Thrust builds inertia; releasing the key does not stop the ship immediately. Fire is edge-triggered: press again for the next shot. Shields consume energy, and damage can also consume it. Solo station mirrors the controls to both ships while preserving the original asymmetric torque calculation.

| Cabinet/presentation key | Function |
|---|---|
| 5 | Insert coin in paid mode |
| 2 / Tab | Select game |
| 1 / Enter | Start selected game |
| F2 | Game options (not hardware diagnostics) |
| F3 | Reset to a new game / restart attract, depending on current screen |
| F5 | Pause/resume |
| G | Toggle vector glow |
| F10 | Toggle the single optional bezel on/off |
| F11 | Fullscreen/windowed |
| F12 | Save a screenshot to `screenshots/` in the working directory |
| Esc | Exit (or cancel settings) |

The supplied bezel starts enabled if the image is present and supported by SDL. `--no-bezel` starts without it. The opening is fitted at exactly 4:3; toggling never changes game physics. If the optional asset cannot be loaded, the game runs without it. The default window is 1280×720 with the bezel requested, or 1024×768 with `--no-bezel`. Window resizing and fullscreen preserve the aspect ratio. On a 4:3 display it is usually preferable to turn the bezel off.

## 4. Game settings and high scores

Press F2, use Up/Down to select an option, Left/Right to change it and Enter to save and restart. Esc/F2 cancels. Options are ships (3–6), difficulty (Easy/Normal/Medium/Hard) and bonus life (none, 8,000, 10,000 or 15,000). Defaults: 3 ships, Normal, 10,000. The same named difficulty can use different internal parameters in different modes, as in the original.

`settings.json` and `high_scores.json` are created next to `play.py`. Keep them when upgrading if you want to retain your settings and scores. Delete them with the game closed only if you want factory defaults. CLI settings override the saved values for that session; saving the F2 screen writes its displayed values. Initials entry uses rotation to change a character and shield, thrust or fire to confirm it. Confirm each of the three letters. Both players enter initials for a qualifying shared two-player station score; competitive scores qualify independently. Factory rows start at 5,000 points; qualification uses a strict greater-than comparison.

The high-score test is isolated from your real score file:

```shell
python play.py --glow --test-high-score
python play.py --glow --station two --test-high-score
```

## 5. Launch options

| Option | Effect |
|---|---|
| `--glow` | Soft optional vector halo |
| `--fullscreen` | Start fullscreen |
| `--no-bezel` | Start without cabinet artwork |
| `--no-attract` | Skip attract at launch |
| `--coin-play` | Paid one-credit-per-player mode |
| `--mute` | Disable real-time native sound |
| `--lives 3` to `--lives 6` | Override starting ship count |
| `--difficulty easy/normal/medium/hard` | Override saved difficulty (choose one) |
| `--bonus 0/8000/10000/15000` | Override bonus threshold (choose one) |
| `--fighters solo/two` | Direct fighter mode (choose one) |
| `--station solo/two` | Direct station mode (choose one) |
| `--direct` | Direct single-fighter gameplay |
| `--invincible` | Development invincibility |
| `--seed N` | Repeatable native random stream (not hardware RNG parity) |
| `--debug-hud` | Show development statistics |
| `--gallery` | Start artwork gallery |
| `--station-lab` | Retained isolated station laboratory; combine with `--station` |
| `--test-high-score` | Test initials entry with temporary scores |
| `--frames N` | Exit after N rendered frames, for smoke tests |

## 6. Retained development shortcuts

These were useful for checking the original code and are kept for reproducible troubleshooting. They intentionally alter gameplay; they are not original arcade controls. Avoid using them during a normal score attempt. Development cheats are not an anti-cheat system and can affect normal scores; use an isolated copy if testing.

| Key | Function |
|---|---|
| F1 / F6 | Artwork / saucer inspection galleries |
| F4 / Shift+F4 | Ordinary rotating / octagonal saucer |
| Ctrl+F4 | Paired super-saucers |
| F7 / Shift+F7 | Force red / green ship damage |
| F8 / F9 | Switch fighter/station / station controls |
| Ctrl+F2 | Development independent-fighter mode toggle |
| Ctrl+F10 / Ctrl+Shift+F10 | Spawn dwarf / mature comet (moved from F10 for bezel) |
| B / N | Force onslaught / advance wave |

The native sound laboratory is also retained:

```shell
python sound_test.py
python sound_test.py --all wav_tests
```

The first opens the interactive test (Up/Down selects, Enter plays, Space stops). The second only generates WAV files for listening elsewhere. Generated WAVs are not needed by the game. The longest hum tests represent the full bonus timer, roughly 25 seconds. The mixer accepts mono or stereo 48 kHz signed 16-bit output; `-16` is the correct signed format.

## 7. Troubleshooting

- Missing pygame: install `requirements.txt`; if both pygame and pygame-ce have been installed, use a fresh environment to avoid import conflicts.
- No sound: check Windows output device/volume and that `--mute` was not set. The sound laboratory can isolate synthesis from the gameplay buffer. If the mixer opens an unsupported format, a warning is printed and the game can continue without sound.
- Bezel missing: see `assets/README.md`; no alternate bezel is loaded. Press F10 to return to the unobstructed playfield.
- Windows sticky keys: repeated Shift presses may activate the host accessibility shortcut; adjust it in Windows accessibility settings if it interrupts play.
- Test suite: `python -m unittest discover -s tests -v` from the repository root. `python -m compileall -q .` checks compilation.
