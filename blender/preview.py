"""모델 미리보기: python preview.py id[,id] 출력폴더 [텍스처크기]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import build, bake
ids, out = sys.argv[1].split(','), sys.argv[2]; size = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
os.makedirs(out, exist_ok=True)
for id in ids:
    t = time.time(); c = build.make(id); print(id, 'parts', len(c.parts), f'{time.time() - t:.1f}s', flush=True)
    img, glow, mask = build.texture(c, size); ob = bake.lowpoly([p for p in c.parts if p.name != 'lid'], c.J); tris = sum(len(p.vertices) - 2 for p in ob.data.polygons); build.preview(ob, img, f'{out}/{id}.png'); print('  tris', tris, f'total {time.time() - t:.1f}s', flush=True)
    if len(ids) == 1:
        build.image('atlas', img, f'{out}/{id}_atlas.png')
