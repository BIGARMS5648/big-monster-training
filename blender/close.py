"""얼굴 가까이 보기: python close.py id 결과.png [텍스처크기]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import build, bake
id, out = sys.argv[1:3]; c = build.make(id); img, glow, mask = build.texture(c, int(sys.argv[3]) if len(sys.argv) > 3 else 1024, log=lambda *a: None); ob = bake.lowpoly([p for p in c.parts if p.name != 'lid'], c.J)
build.preview(ob, img, out, views=((0, 4), (35, 12), (-15, 42)), res=560, focus=(c.hc, c.R * 3.4))
