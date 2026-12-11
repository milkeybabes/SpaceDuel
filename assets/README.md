# Optional cabinet artwork

The selected single bezel was supplied as `Bezel - The Bezel Project.webp` (1920×1080 RGBA). It is used unchanged as `assets/bezel.webp` in the private playable package. The Bezel Project is credited by the supplied filename; the individual creator and redistribution terms have not been verified. This is not an assertion that the artwork is licensed for public redistribution.

The GitHub source candidate omits the bezel image. To enable it locally, copy your supplied original image to this directory under the name `bezel.webp`. No other image is necessary. The game falls back gracefully to the 4:3 display without it. The safe opening `(290, 37, 1340, 1005)` is fully transparent in the supplied 1920×1080 image. Substituting a different bezel without updating the opening will give incorrect alignment.

## Original arcade materials

The native code contains vector and sound data derived from the historical Atari assembly source, referenced at <https://github.com/historicalsource/space-duel>. The original assembly archive, assembled ROMs/PROM, 6502 interpreter, generated instruction translation and recorded WAVs are not distributed in this package. Attribution is not a substitute for permission. Original game name, artwork, and sounds belong to their respective rights holders. Check their applicable terms and the permissions for the derived material before any public upload. The POKEY implementation cites the relevant MAME source in `pokey_audio.py`; MAME's POKEY source is identified there as BSD-3-Clause. No blanket project license is supplied, as the applicable rights and intended license have not been established.
