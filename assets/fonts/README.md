# Embedded Typography — `NatalGlyphMono-Regular.ttf`

`NatalGlyphMono-Regular.ttf` is an original, crisp geometric TrueType monospaced typeface engineered specifically for **Natal Glyph Studio 20.0**.

## Technical Specifications

| Property | Value |
| --- | --- |
| **Family / Style** | `Natal Glyph Mono` / `Regular` |
| **Format** | TrueType (`glyf` outlines, SFNT `0x00010000`) |
| **Units Per Em (`unitsPerEm`)** | `1000` |
| **Fixed Advance Width (`advanceWidth`)** | `600` (`isFixedPitch = 1`, PANOSE Proportion `9`) |
| **Character Coverage** | Full Printable ASCII (`0x20`–`0x7E`, 95 codepoints + `.notdef`) |
| **Glyph Ramp Optimization** | Tuned stroke weights for volumetric glyph density (`.,:;*+x#%vyYkfJ71xil/\|<>o=~-[]!I0-9A-Za-z`) |
| **License** | MIT License (authored programmatically for Natal Glyph Studio) |

## Cross-Platform Reproducibility

Embedding `NatalGlyphMono-Regular.ttf` directly inside `assets/fonts/` guarantees identical glyph rasterization metrics across Windows, Linux, macOS, CI runners, and headless containers via `PIL.ImageFont.truetype(...)`, eliminating system font drift.
