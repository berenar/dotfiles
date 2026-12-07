---
name: mvst-letter-logo
description: Create MVST-style single-letter project logos, monograms, and favicons. Use for requests like “the same logo but a B” or “an S icon for MVST Stats”, with the white wordmark lettering and charcoal grid.
---

# MVST letter logo

Use the requested initial. If only a project name is given, use its first distinctive letter, such as S for MVST Stats. Default to a square 1024 × 1024 PNG. Honor the requested output location. For a standalone download, save in Downloads and link the PNG.

## Choose the letter

Run the renderer from this skill directory. Give it the uppercase letter and a fresh output filename, for example:

```sh
./scripts/render.sh S "$HOME/Downloads/mvst-stats-S.png"
```

M, V, S, and T come directly from the MVST wordmark. A uses the inverted wordmark V with a crossbar. B is the existing matching design. The renderer copies these finished PNGs exactly.

For a new letter, inspect `assets/M.png` for the wordmark proportions and `assets/B.png` for the treatment of curves. Draw a white glyph on transparency or use reference-based image generation to produce one. Match the cap height, angled joins into the slab serifs, stroke thickness, and open counters. The website heading font serves a different purpose. Pass the transparent glyph PNG as the first argument to the same renderer. ImageMagick trims it, fits it within 800 × 580 pixels, and centers it on the bundled grid.

## Deliver

Inspect the result at full size and as a small icon. Check the letter, serif shapes, clear openings, margins, and legibility. Return the PNG. For a requested website integration, follow the project's existing favicon entry points. If a link preview is requested, extend the grid horizontally to a 1280 × 640 canvas, preserve the letter proportions, and connect the deployed image to the page's Open Graph metadata.
