# Rebuilding the 3D model used by the review portal

Source: Khronos Group, glTF-Sample-Assets, `Models/CarConcept/glTF-Binary/CarConcept.glb`, licence CC BY 4.0
(Khronos logos and trademarks excluded; see `CarConcept-LICENSE.md`).

Modifications (hence "modifié" in every attribution):
1. the Khronos logo texture is replaced by a neutral 512x128 texture and the `InteriorSteeringEmblem` mesh is removed;
2. textures: the 2048 px occlusion/ORM map is resized to 1024 px, normal and other RGB maps are re-encoded to JPEG;
3. geometry: `dedup`, `prune`, `weld`, `simplify` (meshoptimizer, ratio 0.5) and `quantize` (`KHR_mesh_quantization`,
   decoded natively by three.js: no Draco / meshopt / KTX2 decoder, hence no CDN download at runtime);
4. the GLB is embedded as base64 in `results/portal/vendor/carconcept-glb.js` (browsers block `fetch()` of local files).

Steps (Node 22, run outside the repository): prepare the replacement images with Pillow (neutral texture, resized /
JPEG maps), then `npm install @gltf-transform/cli@4.1.1 @gltf-transform/core@4.1.1 @gltf-transform/extensions@4.1.1
@gltf-transform/functions@4.1.1 meshoptimizer` and `node optimize.mjs CarConcept.glb car_final.glb 0.5`.
