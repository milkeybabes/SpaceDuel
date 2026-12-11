# Space Duel
## A native Python reconstruction of Atari's colour-vector arcade game

**Technical white paper · Release edition · December 2026**

### Abstract

Space Duel (1982) combines the inertia and screen wrapping familiar from Asteroids with multicolour geometric animation, a shared rigid-body spacecraft, competitive two-player scoring and changing rules during its onslaught rounds. The original software is unusually rewarding to study because it expresses these mechanics with compact integer arithmetic on a 6502. This project translates the gameplay routines into ordinary Python, extracts the authored vector paths and sound envelopes, and synthesizes audio directly from two digital POKEY models. It does not execute the original arcade program at runtime. This document describes the engineering choices, important source discoveries, and the distinction between verified individual routines and outstanding whole-game timing questions.

## 1. From Asteroids II to Space Duel

The supplied historical source begins with the heading `.TITLE AST2RD-ASTERIODS 2 (28503)` (including the original spelling) and records the initiation date as **12 March 1980**. The declaration file also retains the Asteroids 2 name. The later selection-display source explicitly credits Owen Rubin and uses the Space Dual working spelling. Those traces of development history are preserved in the archive; they do not by themselves establish the reason for any postponement or renaming.

Space Duel ultimately distinguishes itself from Asteroids by supporting four game modes, including the joined station, whose translational and angular response requires the player or players to manage a single physical body. The display adds colour to the geometric vocabulary, and the bonus phase deliberately replaces free wrapping with an enclosing force field. The original programmer's notes and Atari engineer Jed Margolin's account of the vector hardware provide complementary historical context (references at the end).

## 2. Native architecture, not a recompiled CPU

The supplied initial conversion contained a large generated Python instruction translation, CPU register state, assembled binary ROMs and a vector-generator interpreter. It was valuable as a development reference, but the runtime architecture here is different. Objects carry semantic state such as position, velocity, shield energy, size, type, damage and timers. Python methods translate individual source routines into native calculations. Static vector geometry is retained as paths, and the sound sequencer holds the original compact effect data. The 6502, AVG and original ROM images are not runtime dependencies.

![Runtime architecture](diagrams/architecture.svg)

| Runtime area | Modules | Responsibility |
|---|---|---|
| Flight and math | `engine.py`, `ship_entry.py`, `ship_explosion.py` | Fighter motion, sine lookup, entry and fragments |
| Shared mechanics | `battle.py`, `onslaught.py` | Rock table, scoring, wave changes, force-field rules |
| Multiplayer | `station.py`, `station_damage.py`, `station_battle.py`, `fighter_battle.py` | Rigid body, fuse, independent competitive fighters |
| Enemies | `mines.py`, `comets.py`, `saucers.py` | Tracking, spawning, movement and contact |
| Vector data | `artwork.py`, `saucer_art.py`, `*_art.py` | Authored paths, colour and beam intensity |
| Presentation | `hud.py`, `menu.py`, `attract.py`, `play.py`, `display_layout.py` | Text, score, demonstration, keyboard, display |
| Audio | `sound_sequence.py`, `pokey_audio.py`, `game_audio.py`, `sound_test.py` | Sound programs, event synthesis, SDL PCM playback |
| Persistence | `high_scores.py`, `settings.py` | JSON score tables and options |

The game update rate is derived from a 1,512,000 Hz master clock and 24,576 clocks per update:

- Nominal simulation rate = 1,512,000 / 24,576 = approximately **61.5234375 Hz**.
- Sound/IRQ rate = 1,512,000 / 6,144 = approximately **246.09375 Hz**.
- Four original interrupt periods correspond to one nominal game update.

`play.py` accumulates elapsed host time and advances gameplay in fixed steps. Rendering is decoupled from these steps. Unlike the arcade's exact hardware scheduling, gameplay events are currently batched before the four audio ticks; this is a documented timing boundary rather than a claim of interrupt-exact execution.

## 3. Vector paths and colour

The original artwork stores short vector movements, blank movements and colour/intensity changes. The conversion represents visible segments as `(x, y, next_x, next_y, colour, intensity)`. The renderer maps the three colour bits into RGB, using intensity times 17 for each selected channel. It draws antialiased lines on a black background; local supersampling preserves small projectile and saucer rays. The optional soft halo is a host-display effect, not an emulation of the original phosphor or beam electronics.

The fighter art is taken from `A2SHIP.MAC`: each ship has 17 authored poses, reflected into other quadrants. The 8-bit heading selects one of 64 visible orientations. `AST2RT.MAC` and the original geometric picture files supply animation and colour sequencing; the runtime never substitutes a continuously rotated generic polygon for the original authored ship poses.

![Vector catalogue](diagrams/vector-catalogue.svg)

The illustrations show actual native path data, independently enlarged for readability. They are not emulator screenshots, and they do not imply equal gameplay sizes. The seven geometric shape families include both spinner rotation directions. Rock fragments use the original wave-dependent picture selection; they do not necessarily preserve the parent shape.

### Small objects and reused artwork

One notable discovery during visual testing was the seemingly simple octagonal saucer. Its centre contains four animated rays, not a filled white dot. The `SPARK2` routine builds their changing lengths and angles; its geometry is reused by enemy bullets at a smaller scale. The burning station fuse also uses this shared spark technique. The red and green player bullets use their own short vector strokes and fading intensity. A small local supersampled surface preserves their subpixel geometry before blending into the main vector canvas.

The original ship explosion is separate from the rock explosions. `SHPEXP` and `EXPSET` provide individual ship-colour fragments, progressively removed as the counter advances. The normal ship entry uses `SHPPLACE` and a pulsing colour/intensity pattern, rather than an arbitrary modern invulnerability animation.

## 4. Fixed-point fighter motion

The native flight model stores positions in a logical 8,192 × 6,144 coordinate space (eight position units per nominal display pixel), and maps it into a 1,024 × 768 logical image. The velocity accumulator retains fractional low-byte precision; its signed high byte supplies the integer displacement. The original sine lookup contains 65 values and is reflected around the quadrants. An angle is one byte: 0–255 represents a complete revolution.

A healthy fighter changes heading by four units per simulation update when turning; its full revolution therefore takes 64 updates, about 1.04 seconds. A damaged competitive fighter changes heading by two. Thrust and coasting friction are processed on the appropriate alternating frame. High-byte velocity saturation retains the low byte; this is significant around the limit. The runtime intentionally uses source-derived integer operations rather than floating-point trigonometry and a generic physics integrator.

For example, in `engine.accelerate`, after adding the scaled signed component, the high byte is restricted to −64…63 while the low byte is retained. `Flight.tick` applies `vx // 256` and `vy // 256` to position. The normal Y wrapping routine retains the original low byte at the crossing. Projectiles inherit the ship's velocity, clamp their components, occupy at most four healthy fighter slots and decrement their lifetime every fourth frame. Holding Fire does not generate a projectile every frame: it is triggered by a new press.

### Collision geometry

The original `COLIDE` approach avoids a square root. The native rock helper takes a half-difference, complements a negative result, and checks each axis separately plus a combined distance. For a radius `r`, the accepted region is `dx <= r`, `dy <= r` and `dx + dy <= r + r//2`. This is a clipped square rather than a circle. The following schematic describes that geometry; the actual implementation retains discrete integer distances and size-specific limits.

![Collision region](diagrams/collision.svg)

## 5. Linked space station

This is the defining engineering feature. `RIGTHRUST`, `POSBAR` and `DORIGID` model the two ends of the station through one centre of mass and a rotating bar. Both translation and rotation respond to thrust. Each endpoint's heading is independent of the bar angle. The position is determined by the centre plus or minus a trigonometric offset; its inherited projectile velocity includes a tangential component from the angular motion.

![Rigid-body mechanics](diagrams/station-physics.svg)

The native `Station.thrust` follows the source's staged integer multiplications. In outline, using the relative heading `r = ship_angle − endpoint_bar_angle`, it computes:

1. Angular increment from the sine component, via a signed multiply with coefficient 40.
2. A tangential translational contribution from the sine component, using coefficient 240 and the bar orientation.
3. A radial translational contribution from the cosine component using the same coefficient.
4. Saturation and signed extension at the original intermediate operations.

This is not simply an idealized floating-point `F = ma` calculation. `station.py` retains intermediate truncation and the original signs. The initial bar angle, endpoint positions, angular accumulator, damping and straddling state belong to the shared body. In solo mode the controls are mirrored. Crucially, `DORIGID` selects **end 0 for both thrust passes** in solo mode. Applying symmetric thrust at the two ends instead produced the wrong angular response; controlled reference tests exposed that discrepancy.

### Damage and the burning fuse

The first unshielded station hit causes partial destruction. The damaged end can return as a crippled hull; it turns at half rate and has one new projectile slot. Subsequent fatal damage starts a fuse propagating along the connecting bar, eventually destroying the other end. The partial and full explosions use their own counters. The shared score and reserves are handled by `StationGame`, while `Station` owns the physical body and damage state.

A shielded body collision reverses the angular momentum and exchanges velocity at the shared centre of mass; a shielded projectile contact reverses rotation without the same body-velocity exchange. Shield drain in linked mode is halved relative to fighters in the relevant original routines. The shield has an authored eight-segment outline whose intensity reflects energy. Exact collision ordering and linked death drift remain areas for additional reference work.

## 6. Enemies, score and wave difficulty

| Object | Main behaviour | Base score |
|---|---|---:|
| Large rock | Rotating geometric shape; fragments | 20 |
| Medium rock | Further fragmentation | 50 |
| Small rock | Destroyed without smaller fragments | 100 |
| Saucer | Rock- or player-targeted shots; octagonal or rotating art | 300 |
| Paired super-saucer | Two linked enemies with a shared moving column of shots | 300 per destroyed saucer |
| Killer mine | Homes, stops and is displaced when shot; repeated hits change colour | 100 |
| Dwarf | Straight initial trajectory | 200 |
| Comet | Grown dwarf; steers towards player | 200 |
| Opponent in competitive fighter mode | Nonfatal competitive hit | 500 healthy / 250 crippled |

The score includes a level-dependent addition of `10 * (level - 1)` in native gameplay. Rock allocation uses 17 slots, including explosion slots; there are two saucer slots, six killer-mine slots and eight comet/dwarf slots. Slot scarcity matters because a large object cannot always spawn both fragments. The source uses several different pictures for the rocks, with variation based on its wave table and mix counter.

Early saucers may deliberately shoot rocks rather than the ship. Their aiming uses a short arctangent table instead of a standard floating-point atan2. The paired super-saucer has the additional `AS2SAC.MAC` formation routine: the follower shares the leader's horizontal position, and enemy projectiles are held in that same moving column. The two ends fire vertically in opposite directions. Each screen crossing can widen the formation; removing either saucer breaks the pairing. This mechanic creates a moving obstacle rather than two unrelated targets.

The killer mine can be pushed and stopped by fire. Its colour advances with hits, and the seventh rapid hit can destroy it before the hit state decays. Dwarfs travel straight initially; a boundary crossing transforms them into colour-cycling comets with turn capability. Two source details are particularly instructive: the second group of comets gains an additional acceleration unit from the carry flag, and `MDIF20` computes a new `NWCACH` value without storing it. It proceeds to load `NWCSPD`, which is stored; the source comment also notes a preference for straight initial trajectories. The conversion preserves the actual stored values rather than applying the apparently intended but absent assignment.

### Mode-specific difficulty

`A2NAME.MAC` contains the exact tables:

| Named option | Fighter DIFFF | Station DIFFS |
|---|---:|---:|
| Easy | 1 | 1 |
| Normal | 2 | 1 |
| Medium | 2 | 2 |
| Hard | 3 | 3 |

`NEWAST` changes rock speed limits with different wave masks for each difficulty. The code preserves the carry from the maximum-limit comparison into the minimum increment. The original mine tables are also distinct for ordinary fighters, linked stations and competitive fighters. Early builds incorrectly used the Normal fighter mapping in station mode; the corrected station curve was verified against isolated original execution. No arbitrary later-wave speed cap was introduced.

## 7. Onslaught and force field

When the last rock explosion has cleared, the game enters the bonus sequence. Native `quota` indexes the comet and dwarf tables using `((wave + level) & 255) // 4`, capped at 15. The mature comet quota grows from 2 to 8 and the dwarf quota from 3 to 12. Each entry opportunity is spaced 16 frames apart; mature comets enter first. A `$60` countdown decremented once per 16 updates gives approximately 24.97 seconds for the full timer. The wave can end earlier if the quota is exhausted and no relevant enemies remain; departures and death conditions can delay the next wave.

The source-derived `FRCFLD` border cycles colour and beam intensity. During the cage, position is clamped at the offending wall rather than wrapping, and the velocity is reversed. Linked motion includes straddling checks and rotational reversal. The sound sequencer follows this timer to produce its changing-pitch hum. The exact original ordering of the cage boundary, shield consumption, contact and death is not fully established by the isolated tests.

## 8. Entry, death and safe respawn

`SHPPLACE` confines candidate high-byte coordinates to the appropriate half-screen bands, retaining the original low bytes. `NEARBY` checks both distance and velocity direction: a nearby object moving away is not equivalent to one arriving at the candidate position. The native return paths retry unsafe candidates without consuming a second reserve life. The Build 14 corrections compared placement, proximity and friction primitives with the supplied assembled reference.

The fighter entry counter begins at `$10` and advances by two until overflow (120 updates, approximately 1.95 seconds). The normal station entry counter is `$50`, and the returning crippled end uses `$02`. The original entry colour pulse accompanies that protection. Independent fighter explosions coast with per-update friction; absent fighters stop moving. The linked-station respawn waits for remaining comets to depart rather than simply deleting them. This is more faithful than the earlier protection-only countdown. Some whole-game initial spawn/target and final-life timing remain open.

## 9. Native audio: the dual POKEY system

The POKEY implementation is a particularly important departure from earlier WAV-based approaches. `AS2POK.MAC` defines fourteen effect programs using compact envelope records, plus the dynamic hum. Each record describes a starting value, an interrupt interval, a change and a repeat count. Frequency and control are independent sequences. Effects share channels and can interrupt one another, while a different channel continues to sound.

| Sound | Chip (one-based) | Channel |
|---|---:|---|
| Red fire / entry / shield / fuse / high score | 1 | 1 |
| Green fire / entry / shield / fuse | 1 | 4 |
| Saucer fire / pop | 1 | 2 |
| Extra life | 1 | 3 |
| Thrust | 2 | 1 |
| Explosion | 2 | 3 and 4 |
| Force-field hum | 1 and 2 | 3 and 2 respectively |

The red firing program in the original source is a compact example. Its frequency starts at hexadecimal `$24` and increases by 3 each interrupt for `$40` values. The control record starts at `$A4` and reduces the volume nibble in four steps, each spaced `$10` interrupts apart. An increasing frequency divisor lowers the pitch. The following diagram visualizes the envelope data, not an actual waveform.

![Red fire sound envelope](diagrams/sound-envelope.svg)

`Sequencer.tick` processes the 16 frequency/control streams in descending index order; the register write buffer transfers their values to the two `Chip` instances. The digital model holds four timer counters per chip, output latches and shared clock phase. It supports the relevant divider modes, polynomial noise sequences of lengths 15, 31, 511 and 131,071, and the control register values required by the game. Timer reload occurs on overflow rather than immediately on a frequency-register write. The event-based synthesis integrates piecewise-constant levels into 48 kHz PCM; one sample spans 31.5 chip clocks. It carries the partial sample across interrupt ticks, avoiding independent rounding drift.

The force-field hum changes the second chip's `AUDCTL` to `$01`, selecting the slower /114 clock (about 13,263.16 Hz prescaler pulses, compared with 54,000 Hz at /28). A decreasing divisor raises the pitch as the timer progresses. The hum shares the extra-life channel and yields it while the corresponding effect is active. The system preserves digital phase and counters between effects; no WAV loop or per-effect sample reset is used.

The audio adapter submits four sound ticks per game update, queues blocks of roughly two game frames and accepts mono or stereo signed 16-bit PCM. Stereo duplicates the mono signal; it does not invent an arcade stereo soundstage. The final low-pass/DC-removal filter and gain are explicitly a listening mix, not a calibrated circuit transfer function. The model does not implement every possible POKEY register mode or full peripheral behaviour. Ordered register comparisons are distinct from analogue waveform parity, which has not been established.

## 10. Attract, score tables and cabinet settings

The attract title is not a static modern splash screen. The original letters are held in destructible cubes in object slots. Demo fighters and stations are driven through the normal native gameplay API. Score panels appear between demonstrations. The sound event hook is suppressed in attract, following the original `SNDON` logic. The implementation alternates the special title and normal rock scenes and rotates the original game-mode choices; exact random phase and demo duration depend on the native simulation.

The font is extracted from `VGAN.MAC`, with 37 glyphs, including the original shared O/0 and S/5 geometry. The HUD places red score on the right, green on the left and a yellow combined score in linked mode. The selection screen uses the original vector drawings and flashing border sequences, and the credit system implements the simple per-player charging option.

There are four five-row high-score tables. Two competitive scores may qualify independently; the two-player station stores both sets of initials against the combined score. The native JSON implementation retains all five rows of each table, deliberately improving upon the original EAROM's top-entry persistence. The F2 settings panel uses the original 3–6 ship, four difficulty and four bonus options with JSON persistence; it is a convenience interface, not the original technician's screen.

## 11. Bezel and host presentation

The selected user-supplied Bezel Project image is 1920 × 1080 with alpha transparency. The central rectangle `(290, 37, 1340, 1005)` was measured as completely transparent and has an exact 4:3 aspect ratio. `display_layout.py` fits the entire artwork into the host window and rounds the scaled opening inward. It then centres a 4:3 gameplay surface in that rectangle, using a separate clipped surface for the antialiased vectors and glow. Only after rendering does it composite the bezel on top. This ensures the image does not stretch gameplay, crop HUD geometry or receive stray glow from vectors outside the playfield. F10 toggles it without resetting the game, including on the settings and score screens. Fullscreen resizing preserves the same composition. The optional asset is excluded from the public-source candidate pending a redistribution rights check.

## 12. Validation and limits

The original supplied archive's assembled chip images and instruction interpreter were used as a development reference, not as runtime assets. The following counts are recorded in the development notes. They describe controlled comparisons of isolated routines or vector lists, not independent whole-game MAME traces; the old reference harness is not bundled. The release itself reruns the native suite.

| Area | Historical controlled comparison |
|---|---:|
| Ship explosion updates | 780 |
| Linked thrust | 1,500 |
| Healthy linked motion | 2,000 |
| Mine steering | 3,000 |
| Shield arithmetic | 1,024 |
| Damaged hull orientations | 128 |
| Rod vectors | 512 |
| Comet steering | 2,000 |
| Rock speed progression | 1,020 |
| Mine difficulty parameters | 12,288 |
| Comet difficulty updates | 1,600 |
| Paired saucer formation and vertical bounds | 1,400 + 1,400 |
| Paired saucer crossing and fire | 28 + 700 |
| Score/life and bonus message vector cases | 200 + 72 |
| Selection screen visible lists | 320 |
| Title and attract bonus vectors | 117 + 60 |
| High-score table vectors | 40 |
| Sound IRQ programs, overlaps and hum | 10,758 + 2,000 + 1,600 |
| Fighter placement, proximity and friction | 1,024 + 4,096 + 4,096 |

The final source package passed **188 native regression tests**, including four new bezel layout tests. Compilation also passed. Player testing during development approved flight, enemy visuals, all four game modes, HUD, native audio, attract and high-score controls. The final display changes have not been tested on a physical Windows/SDL device in this environment. No full frame-by-frame MAME parity claim is made. In particular, native random sequences, exact object traversal/contact latches, enemy timer scheduling, final-life accounting and circuit-level sound output still differ in level of verification. See the consolidated [fidelity notes](FIDELITY.md) for the detailed audit.

## 13. Intentional scope decisions

The original hardware diagnostics are not included: the native program has no physical arcade RAM, ROM, EAROM, coin hardware or board circuitry to diagnose. Software regression tests and a native settings panel serve the relevant home-use purpose; the standalone sound-test tool supports audio inspection. Paid play supports the per-player setting only, not all the original coin hardware combinations. The English upright layout is used. Full persistence, keyboard aliases, optional glow, bezel, windowing and direct testing are host features. AVI recording is omitted from this release: the user prioritized actual vector gameplay and screenshots, and recording is not necessary to play. No substitute implementation is represented as an original hardware feature.

## 14. Primary references and credits

- Atari historical source: [historicalsource/space-duel](https://github.com/historicalsource/space-duel). Principal files: `ASTRD2.MAC` (game engine), `A2IRQ.MAC` (interrupts), `AS2DEC.MAC` (declarations), `AST2RT.MAC` (rotation), `A2SHIP.MAC` (hull paths), `AS2ROM.MAC` (vector artwork), `AS2SAC.MAC` (paired saucers), `VGAN.MAC` (font), `A2NAME.MAC` (options and selector), `A2EARO.MAC` (score persistence), `AS2POK.MAC` (sound programs), `AS2TST.MAC` (original diagnostics). The `A2*.DAT` files contain geometric artwork.
- Owen Rubin: [Space Duel development notes](https://atarimuseum.ctrl-alt-rees.com/orubin/spaceduel.html).
- Jed Margolin: [The Secret Life of Vector Generators](https://jedmargolin.com/vgens/vgens.htm).
- MAME: [POKEY device implementation](https://github.com/mamedev/mame/blob/master/src/devices/sound/pokey.cpp), credited in the native audio module.
- Optional artwork: user-supplied Bezel Project Space Duel image; redistribution permission not verified.

The original game is Atari's work. This reconstruction is intended as an examination of its software design and a playable native implementation. The engineering achievement belongs to the original programmers and hardware designers: compact integer code, carefully authored vector animation and reusable sound and spark machinery produced a game that remains remarkable decades later.
