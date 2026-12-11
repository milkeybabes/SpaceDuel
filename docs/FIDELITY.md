# Fidelity and release notes

**Release status:** playable native reconstruction, not a certified cycle-exact emulation. The user approved the implemented gameplay and presentation during iterative development. The final single-bezel integration has been checked geometrically and through native tests, but has not yet been exercised on the user's physical display. The code is ready for local use and repository preparation; public distribution requires a rights review.

## Completed release work

- All four playable modes, major enemy families, onslaught/cage, scoring and high-score initials; original vector HUD and selector; attract demonstration; native dual-POKEY audio; persistent gameplay settings.
- Fighter entry protection, proximity checks and death friction corrected in the last gameplay revision.
- One selected optional bezel, with an exact 4:3 safe viewport, F10 toggle and aspect-preserving resizing. Previous comet force-spawn shortcut moved to Ctrl+F10.
- Tests organized in `tests/`; generated caches, JSON user data, reference ROMs, original assembly and prerecorded WAVs excluded. Development shortcuts and sound laboratory retained and documented.
- 188 native regression tests passed (184 existing + four display geometry tests); Python compilation passed. Historical reference comparison counts in the white paper were recorded during development, not rerun in this final packaging step.

## Intentionally excluded or adapted

| Item | Decision |
|---|---|
| Original physical hardware diagnostics | Intentionally excluded by user; no arcade PCB to diagnose. Native tests and F2 gameplay settings instead. |
| AVI recording | Not included; optional and not necessary for this release. F12 screenshots retained. |
| Full coinage DIP / coin hardware | Basic one-credit-per-player mode and free play only; alternate pricing/partial credit/two-coin minimum omitted. |
| Cocktail, inverted and localized layouts | English upright only. |
| EAROM | JSON persists all five rows per table; no physical device emulation. |
| Hardware RNG and analog vector/POKEY circuits | Seeded Python RNG, digital path rendering and listening mix; no bit-exact RNG or calibrated analog output claim. |
| Extra bezel variants | One user-selected artwork, no additional choices. |

The following list retains the unresolved technical checks from the development register, rather than hiding them by declaring the project complete. Prior controlled reference results are historical evidence; the original reference harness is not part of the release. No remaining item should be interpreted as verified full-frame parity.

## Implemented features with remaining fidelity work

Difficulty audit (05a): corrected GTOPTN mode-specific difficulty mapping,
NEWAST speed-limit carry, INKLMINE station-specific tables and signed wave
addition, and MDIF20 missing new-turn store. Verified against original routines
(1,020 rock-limit, 12,288 mine-limit and 1,600 comet-difficulty cases). Full
wave progression, enemy scheduling, actual movement/collision ordering and
live MAME comparison still outstanding. N is a development skip, not an
accurate substitute for complete waves.

| Item | Remaining work / replacement target |
|---|---|
| Flight, shots, wrapping | User approved feel; independent input/frame parity not established. Preserve normal flight during unrelated changes. |
| Vector rendering | Check MAME scale, beam intensity, startup palette phase and glow at actual resolution. Glow is an optional cosmetic choice. |
| Shield | Original SHIELD vectors now used in fighter and station; station DROPSHI arithmetic verified; verify fighter drain/collision integration and entry protection. |
| Ship entry | Build 14 replaces the temporary fighter counters with original $10 +2 entry, white/player color pulse, SHPPLACE high-byte positions, NEARBY incoming-velocity checks and directed-enemy wait on respawn. 1,024 placement and 4,096 proximity reference cases passed. Exact initial-entry scheduling, ETARGET ownership/retargeting, low-byte carry and full MAME timing remain open. |
| Ship death | `SHPEXP`/`EXPSET`/`MOTION` stroke geometry, offsets, colour, intensity and counter verified in isolation. Build 14 applies independent fighter death friction every update (4,096 original routine cases passed) and parks absent fighters. Full integration still needs linked death drift, cage/death motion and collision-frame display ordering, safe respawn, lives accounting, last-life/game-over timing and MAME capture comparison. |
| Rocks | Source-derived shapes, splitting, scoring and collision metric; verify explosion scale/frame timing, exact collision latch/order, motion and difficulty against running reference. |
| Ordinary saucers | Spark and shot artwork verified in isolation; user approved corrected appearance. Verify actual timer/aim/bounce/collision ordering and entry/exit parity. |
| RNG | Python seeded random choices replace POKEY randomness; independent visual RNG prevents spark drawing perturbing game choices. Decide parity capture strategy; no bit-exact random sequence claim. |
| Wave transition / onslaught | Build 07 replaces rock-only transition with LASTROCK, ONSLAUGHT, FRM0F, COMAWAY and NEWAST quota/timer logic. Source-derived FRCFLD border and cage bounce integrated. Verify exact original frame ordering, low-byte scratch, entry/exit slot state, early end, QEND/death/fuse/respawn integration, shield drain phase, CKSTRADDLE/raw endpoint arithmetic and border colour/beam against assembled source and MAME. Bonus vector message now verified in isolation (09); its actual display timing is still governed by the native onslaught counter. |
| HUD and controls | Build 09: original upright VGAN glyphs, score and reserve-life layout, station individual/combined scores and GAME OVER/BONUS LEVEL messages. 200 controlled INSET/PARAMS layouts, 72 bonus cases and GAME OVER match original vectors; live rendering, HITS reserve accounting at death/entry, full message timing, score/collision ordering and exact selection/credits timing remain. English upright cabinet only; cocktail/inverted and localized layouts not implemented. Development keys, debug HUD and immediate restart retained for testing. |

| Linked flight and combat | User approved healthy motion and 04a damage effects. 04b integrates both ends into current rock/saucer/mine waves, shared score/lives, shield bounce and NEAR10/SDELAY respawn. Verify original COLIDE global traversal and single-object latch (native uses per-frame contact sets), enemy targeting/retarget timers, SCRFUL edge parking/drawing, exact partial/fatal death drift, firing/IRQ timing, display ordering, safe entry and last-life timing, extra-life accounting, cage paths and fuse corner cases. Preserve approved healthy motion. |
| Killer mines | Original MINE vectors, stun, hit count, speed/turn table and colour/intensity; verify spawn positions and slot state retention, collision/bounce order, replacement timing, shared TEMPA/TEMP2 scratch-bit effects in ATAN/KLMI7, and departures during authentic onslaught. Existing saucer ATAN implementation also needs rechecking against original COMP/DIVIDE scratch behaviour. |

| Dwarfs and comets | Original AS2ROM paths, scale, colour and intensity verified for 16 cases; KLMI7 turn/speed/velocity arithmetic matched for 2,000 controlled input cases with zero initial TEMPA. Normal entry, transformation, collision, scoring and departure integrated. Verify INCO20 RNG/low-byte scratch, COMSTART/BCOMSTART allocation and owner-specific UPDIF hit progression, retargeting from all sources of ship damage, full collision latches/order, explosion scale, frame phase, and ENMWAIT/COMAWAY at wave transitions; onslaught is implemented (07); full transition parity is outstanding. Live MAME comparison outstanding. |

| Paired super-saucers | SCENT5, SUPRC, EFIRE/FIRE3, MOTION edge and Y bounds, BOUNCE redirect and RSAUC3 flag clearing implemented. Isolated reference checks: 1,400 SUPRC, 1,400 Y-bound, 28 edge increments, 700 EFIRE/FIRE3. Still verify natural scheduling/POKEY random phase, slot-state retention (especially follower target/vertical velocity after separation), exact collision/shot/drawing order (original draws higher slots before SUPRC locks X), SCRFUL departure and full onslaught interaction. User approved gameplay during development; full independent MAME comparison remains outstanding. |

| Competitive fighters (08) | Source-derived independent controls, scores/reserves, opponent-shot flash and points, crippled return, reduced thrust/rotation/shot slots, ship bounce, and competitive mine parameters. Native tests only; verify COLIDE global traversal, IRQ/death/entry timing, signed BACKOUT boundary and scratch carry, EENMWAIT retarget gates, life/bonus accounting, initial and late-game allocation, original ENEMY timers and UPDIF3 counters, onslaught allocation and final GAME OVER sequencing against original execution and MAME. Build 14 corrects the entry counter, flash and proximity checks; exact initial scheduling and ETARGET remain open. Original upright vector HUD now integrated; verify HITS/reserve accounting and display timing. F2 now opens game options; Ctrl+F2 retains the development fighter-mode switch. |

| Game selection (10) | Original NAMSEL/CREDDIS panel/picture/message vectors and flashing borders; 320 complete visible-list reference comparisons passed. Native NXTSTEP/TTPLAYR credit logic and first-select lockout implemented; 9 tests. Attract, high-score entry and end flow implemented; exact transition timing and live comparison remain outstanding. |



## Native audio

Original sound programs and ordered register sequencer comparisons were completed, and the user approved live audio. Still outstanding: calibrated analogue mix and complete waveform comparison against MAME; exact interrupt phase and event ordering (native batches events before four ticks); hardware random phase of fuse crackle; any mine-specific event not yet verified; complete Windows SDL latency/pause/reset checks. The high-score sound is integrated. No ROM or recorded WAV dependency.

## Attract, scores and settings

Title and bonus vectors were verified in isolation. Native attract loops, two score screens, silent demo, four score tables, initials entry and JSON retention are implemented. Remaining checks: exact demo entry/respawn, RNG phase, smaller title cube scale, object allocation, saucer scheduling and frame timing; original GENDING/SHHIGH handoff, timeout and flashing score timing; exact initial entry/last-life accounting. F2 is an adaptation of DIP settings; it is not a hardware diagnostic implementation. Live settings panel and final bezel/resize behaviour need a physical SDL check.

## Retired placeholders

Saucer scale/colour; saucer centre blob and projectile crosses; rock-particle substitution for ship death; provisional shield outline; rock-only transition; desktop gameplay HUD; provisional fighter entry countdown. These were replaced with source-derived paths, routines or counters. Some full integration timing questions remain as listed above.

## Recommended final acceptance check

1. Start the game with `python play.py --glow --fullscreen` on the Windows test PC; toggle F10 at attract, gameplay and score entry; ensure no HUD clipping and no geometry stretch. Resize or toggle fullscreen and repeat.
2. Test all four modes and complete an onslaught. Verify partial damage, fuse, respawn, score qualification, both Shift bindings and high-score persistence.
3. Save changed F2 settings; restart; verify saved lives and bonus settings.
4. Compare a longer MAME run if strict parity is the objective. Record input, frame, mode, score, object state and audio events rather than relying only on visual similarity.
5. Before public publication review rights to the original derived tables and optional bezel. No GitHub repository has been created or pushed by this package.
