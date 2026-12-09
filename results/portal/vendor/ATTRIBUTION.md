# Third-party assets of the review portal (vendored, loaded locally, no network)

| file | origin | licence | changes |
|---|---|---|---|
| `carconcept-glb.js` | "Car Concept" by the Khronos Group, [glTF-Sample-Assets/Models/CarConcept](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept) (itself derived from a public-domain model by Unity Fan) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — Khronos logos and trademarks are excluded from the licence | **Modified**: Khronos logo texture replaced by a neutral texture and steering-wheel emblem removed; geometry deduplicated, welded, simplified (meshoptimizer) and quantized (`KHR_mesh_quantization`); textures resized / re-encoded to JPEG; embedded as base64 so the page works from `file://`. Build script: `tools/car3d/optimize.mjs`. |
| `model-viewer-umd.min.js` | Google `@google/model-viewer` 4.3.1 (UMD build, bundles three.js, MIT) | Apache-2.0 (`LICENSE-model-viewer.txt`) | unchanged |

The 3D model is a generic illustration: it does not represent the vehicle of any claim. Part states shown on it
come only from the EvidenceStore (`vericlaim/portal.py:damage_parts`).

## Fonts (embedded in `index.html` as data URIs; the files and licences are kept in `fonts/`)

| file | family | source | licence |
|---|---|---|---|
| `fonts/unbounded-latin-wght-normal.woff2` | Unbounded (variable, latin subset) | npm `@fontsource-variable/unbounded@5.2.8` (Fontsource packaging of the Google Fonts release) | SIL Open Font License 1.1 (`fonts/LICENSE-unbounded.txt`) |
| `fonts/inter-latin-wght-normal.woff2` | Inter (variable, latin subset) | npm `@fontsource-variable/inter@5.2.8` | SIL Open Font License 1.1 (`fonts/LICENSE-inter.txt`) |
| `fonts/jetbrains-mono-latin-wght-normal.woff2` | JetBrains Mono (variable, latin subset) | npm `@fontsource-variable/jetbrains-mono@5.2.8` | SIL Open Font License 1.1 (`fonts/LICENSE-jetbrains-mono.txt`) |

These files were downloaded from the npm registry for this project; nothing was taken from the design mock-up files.
Note: the Unbounded file is byte-identical to the public Google Fonts release (same upstream file, same OFL licence);
it was downloaded here from the npm registry, independently of any design file.
