"""blender-agent-skills 플러그인의 도구를 같은 블렌더 세션에서 부른다."""
import glob, importlib, os, sys

ROOT = os.environ.get('BLENDER_SKILLS') or next(iter(sorted(glob.glob(os.path.expanduser('~/.claude/plugins/cache/blender-agent-skills/blender-agent-skills/*/skills')), reverse=True)), '')


def tool(name):
    hit = glob.glob(os.path.join(ROOT, '*', 'scripts', name + '.py'))
    if not hit:
        raise RuntimeError(f'플러그인 도구 {name}이(가) 없습니다. blender-agent-skills를 설치하거나 BLENDER_SKILLS를 지정하세요.')
    d = os.path.dirname(hit[0])
    if d not in sys.path:
        sys.path.insert(0, d)
    return importlib.import_module(name)


def run(name, **kw):
    r = tool(name).run(**kw)
    if not r.get('ok', True):
        raise RuntimeError(f'{name}: {r}')
    return r
