# Vendored third-party files

## anime.esm.min.js

- Package: `animejs` (https://animejs.com)
- Version: **v4.2.2**
- License: MIT © Julian Garnier
- Source: jsDelivr bundle of `animejs@4.2.2` (`https://cdn.jsdelivr.net/npm/animejs@4.2.2/+esm`)
- SHA-256 checksum of the committed file:

```
8ef9922fcc6e8bef477d2a5295d21ca455db8b0c3a39dfb678337c760227eb6b  anime.esm.min.js
```

Vendored so the app runs fully offline with a strict CSP (`script-src 'self'`).
No other third-party runtime dependencies exist.

## Self-hosted fonts (`frontend/fonts/`)

Lucide-style SVG icons are embedded in `frontend/js/icons.js` (MIT, see below).
Fonts: latin subsets from `@fontsource`, SIL OFL 1.1 (licence files alongside).

| File | SHA-256 |
|---|---|
| PlusJakartaSans-400.woff2 | 221a4135d06a4b33abbd535e9a0da4e565d19545ddd9267c4e678a916d54d9b6 |
| PlusJakartaSans-500.woff2 | bad081c8dbc15aed6c5e4cde5461914f7b3bdc295b7a7aed177e4beddb79bffa |
| PlusJakartaSans-600.woff2 | 8872bb5c9111df9bd3162c2394aee6354d782b13408a4dd5bbf65c48207206e6 |
| PlusJakartaSans-700.woff2 | 2050755bf475817c96ac7d914c7f07cc3c2d11ff4b3fb4747b8d41de584aad17 |
| PlusJakartaSans-800.woff2 | 5f301a8ef9c266c8b596e6793d3cc826daeff9849c5af035f5386439137955ad |
| JetBrainsMono-400.woff2  | 14425ba9c695763c1547f48a206b7aa60350a33ae23de09f0407877f3fcd89eb |
| JetBrainsMono-700.woff2  | d0d4e818808f2a0ba39b2b09d1989366f63494e295f003c7ef436697378507e8 |

Icons in `frontend/js/icons.js`: Lucide v0.4xx path data, MIT license
© Lucide contributors — https://lucide.dev. Icons are inlined as SVG
elements (no network fetch) with `currentColor` strokes.
