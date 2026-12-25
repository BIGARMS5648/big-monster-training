"""게임에 쓰인 글자만 담은 글꼴을 만든다. python3 tools/fonts.py <@fontsource가 설치된 node_modules>
Hahmlet, IBM Plex Sans KR 모두 SIL Open Font License 1.1."""
import glob, os, sys
from fontTools import subset
from fontTools.ttLib import TTFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); src = sys.argv[1]
text = set(''.join(open(f, encoding='utf8').read() for f in glob.glob(R + '/src/**/*.ts', recursive=True) + glob.glob(R + '/src/**/*.css', recursive=True) + [R + '/index.html'] if os.path.exists(f)))
text |= set('가나다라마바사아자차카타파하을를이가은는와과로으점번째층단계등급명예확인취소') | set(map(chr, range(32, 127)))
for fam, w in (('hahmlet', 700), ('ibm-plex-sans-kr', 500), ('ibm-plex-sans-kr', 700)):
    for part in ('korean', 'latin'):
        f = TTFont(f'{src}/@fontsource/{fam}/files/{fam}-{part}-{w}-normal.woff2'); cmap = set(f.getBestCmap()); keep = [ord(c) for c in text if ord(c) in cmap]
        if part == 'latin':
            keep = [c for c in keep if c < 0x3000]
        else:
            keep = [c for c in keep if c >= 0x2000]
        o = subset.Options(flavor='woff2', layout_features=['kern', 'liga', 'tnum', 'lnum']); s = subset.Subsetter(o); s.populate(unicodes=keep); s.subset(f); out = f'{R}/public/ui/{fam.split("-")[0]}{w}-{part}.woff2'; f.flavor = 'woff2'; f.save(out); print(os.path.basename(out), len(keep), '자', os.path.getsize(out) // 1024, 'KB')
