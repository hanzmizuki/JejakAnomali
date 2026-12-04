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

## jsQR (`jsqr/`) — QR decoding

- Package: `jsqr@1.4.0` from registry.npmjs.org, file `dist/jsQR.js`
- License: Apache-2.0 (`jsqr/LICENSE`)
- Loaded on demand by `js/qr.js`; runs in the browser, images are never uploaded.

## Tesseract.js (`tesseract/`) — screenshot OCR

- Packages from registry.npmjs.org: `tesseract.js@5.1.1` (`dist/tesseract.min.js`, `dist/worker.min.js`),
  `tesseract.js-core@5.1.1` (LSTM-only cores: `tesseract-core-lstm.wasm.js`, `tesseract-core-simd-lstm.wasm.js`),
  `@tesseract.js-data/eng@1.0.0` and `@tesseract.js-data/msa@1.0.0` (`4.0.0_best_int` traineddata).
- License: Apache-2.0 (`tesseract/LICENSE.md`); language data Apache-2.0 (tesseract-ocr/tessdata).
- Loaded on demand by `js/ocr.js`. Needs CSP `script-src 'wasm-unsafe-eval'`, `worker-src 'self'`, `connect-src data:`.

| File | SHA-256 |
|---|---|
| jsqr/jsQR.js | bc40c8a15196236b2314db0856f72ca0b49980cd5413b8c852a7349f5fee0859 |
| tesseract/tesseract.min.js | a8e29918d098b2b06e1012bdaeffb4aec0445c5d5654709023e0bd1f442a80e8 |
| tesseract/worker.min.js | aca1229639fc9907d86f96e825955a2b7c5716d17f3bc3acd71f9c7ab66181fc |
| tesseract/core/tesseract-core-lstm.wasm.js | 8f04aa0cc81e7bde33f80e92fa01a7a665f0b4884d098acf5de9c7104a11dfaa |
| tesseract/core/tesseract-core-simd-lstm.wasm.js | ce20eda9533cbed1e6c2b4276fbae1e0adc61b6754b5513084be601787b457cf |
| tesseract/lang/eng.traineddata.gz | 45b4cb346724ac1774f1c36f42f182b887bcdb28ebe63e6fff90ac41f3fcff91 |
| tesseract/lang/msa.traineddata.gz | 35ae490b99462d04cf4e2a7985d98f0ba5e10ca62adb13aeda070c6f1783f097 |