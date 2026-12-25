"""뽑아 둔 아이콘을 한 장으로 묶는다. python pack.py  →  src/ui/img/icons.webp, icons.json"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'ui', 'img'); D = os.environ.get('TMPD', '/tmp'); N = sorted(os.path.basename(f)[3:-4] for f in glob.glob(D + '/ic_*.npy')); C = 10; Z = 160; W = np.zeros((-(-len(N) // C) * Z, C * Z, 4), np.float32)
for i, n in enumerate(N):
    a = np.load(f'{D}/ic_{n}.npy'); a[..., :3] /= np.maximum(a[..., 3:], 1e-4); W[i // C * Z:(i // C + 1) * Z, i % C * Z:(i % C + 1) * Z] = a
a = (np.clip(W, 0, 1) * 255 + .5).astype(np.uint8)[..., [2, 1, 0, 3]]; Image.fromarray(a).save(os.path.join(R, 'icons.webp'), quality=88, method=6, alpha_quality=92); json.dump(N, open(os.path.join(R, 'icons.json'), 'w')); print(len(N), W.shape, os.path.getsize(os.path.join(R, 'icons.webp')) // 1024, 'KB')
