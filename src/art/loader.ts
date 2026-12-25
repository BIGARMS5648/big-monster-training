import * as THREE from 'three';
import { GLTFLoader, type GLTFLoaderPlugin, type GLTFParser } from 'three/examples/jsm/loaders/GLTFLoader.js';

/** 그림 바이트를 바로 해독한다. 기본 방식은 blob: 주소를 fetch로 다시 읽어, 보안 정책이 엄격한 곳에 올리면 막힌다. */
async function decode(bytes: ArrayBuffer, type: string): Promise<ImageBitmap | HTMLImageElement> {
  const blob = new Blob([bytes], { type }); try { return await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); } catch { /* 선택 사항을 모르는 옛 브라우저 */ }
  const im = new Image(), u = URL.createObjectURL(blob); try { im.src = u; await im.decode(); return im; } finally { URL.revokeObjectURL(u); }
}
/** 기본 WebP 확장과 같은 이름으로 등록해 그 자리를 대신한다. 우리 모델은 그림이 모두 파일 안에 있다. */
const embedded = (parser: GLTFParser): GLTFLoaderPlugin => ({
  name: 'EXT_texture_webp',
  loadTexture(i: number) {
    const j = parser.json, t = j.textures[i], src = j.images[t.extensions?.EXT_texture_webp?.source ?? t.source]; if (src?.bufferView === undefined) return null;
    return (async () => { const bytes = (await parser.getDependency('bufferView', src.bufferView)) as ArrayBuffer, tex = new THREE.Texture(await decode(bytes, src.mimeType)); tex.flipY = false; tex.name = t.name || src.name || ''; tex.needsUpdate = true; parser.associations.set(tex, { textures: i }); return tex; })();
  },
});
export const makeLoader = () => new GLTFLoader().register(embedded);
