import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, weld, simplify, quantize } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
import fs from 'fs';
const [src, out, ratio] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(src);
const root = doc.getRoot();
const tex = root.listTextures();
// 1. remove the Khronos logo (trademark excluded from CC BY 4.0): neutral texture instead
tex[3].setImage(new Uint8Array(fs.readFileSync('../neutral_512x128.png'))).setMimeType('image/png');
// 2. smaller occlusion/ORM texture and JPEG where alpha is not needed
tex[2].setImage(new Uint8Array(fs.readFileSync('../tex2_1024.jpg'))).setMimeType('image/jpeg');
for (const i of [0, 1, 11]) tex[i].setImage(new Uint8Array(fs.readFileSync(`../tex${i}.jpg`))).setMimeType('image/jpeg');
tex[13].setImage(new Uint8Array(fs.readFileSync('../tex13.jpg'))).setMimeType('image/jpeg');
// 3. drop the steering-wheel emblem mesh (logo geometry)
root.listNodes().filter(n => n.getName() === 'InteriorSteeringEmblem').forEach(n => n.dispose());
await MeshoptSimplifier.ready;
await doc.transform(
  dedup(), prune(), weld(),
  simplify({ simplifier: MeshoptSimplifier, ratio: Number(ratio), error: 0.0008 }),
  prune(),
  quantize(),   // KHR_mesh_quantization: decoded natively by three.js, no decoder download
);
doc.getRoot().getAsset().generator = 'VeriClaim build (gltf-transform) from Khronos CarConcept, CC BY 4.0, modified';
await io.write(out, doc);
console.log('written', out, fs.statSync(out).size, 'extensionsUsed', doc.getRoot().listExtensionsUsed().map(e=>e.extensionName).join(','));
