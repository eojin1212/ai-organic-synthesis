"""Path resolution only. No model imports, downloads or output creation."""
import json
import os
import shutil
from importlib.util import find_spec
from pathlib import Path


def find_root(source):
    for candidate in Path(source).resolve().parents:
        if ((candidate / 'skill/synthesis-report/SKILL.md').is_file()
                and (candidate / 'results/propranolol/input.json').is_file()):
            return candidate
    raise FileNotFoundError('Project incomplete: expected skill/synthesis-report/SKILL.md and results/propranolol/input.json')


PROJECT = find_root(__file__)
CONFIG = PROJECT / '.local-paths.json'
_paths = json.loads(CONFIG.read_text(encoding='utf-8-sig')) if CONFIG.is_file() else {}


def location(key, default):
    value = Path(_paths.get(key, default)).expanduser()
    return (PROJECT / value).resolve()


WORKSPACE = location('workspace', PROJECT.parent)


def saved(path):
    """Prefer original data locally. Resolve ONLY validated copies for reading."""
    if path.is_file():
        return path
    relative = path.relative_to(PROJECT / 'results/propranolol/raw')
    copy = PROJECT / 'evidence/raw' / relative
    if copy.is_file():
        return copy
    raise FileNotFoundError(f'Missing saved input: {relative}. Check raw/ or evidence/raw/.')


def require_files(**paths):
    missing = [key for key, path in paths.items() if not path.is_file()]
    if missing:
        raise SystemExit('Missing input(s): ' + ', '.join(missing) + '. Check CLI options and .local-paths.json. No model run required for reporting.')


def require_modules(*names):
    missing = [name for name in names if find_spec(name) is None]
    if missing:
        raise SystemExit('Select the matching external Python environment. Missing: ' + ', '.join(missing) + '. See validation/portability_check.md.')


def executable(key, command):
    path = str(location(key, command)) if key in _paths else command
    result = shutil.which(path)
    if not result:
        raise SystemExit(f'Missing {command}: check PATH or set {key} in .local-paths.json.')
    return result


def font_path(bold=False):
    key = 'font_bold' if bold else 'font_regular'
    if key in _paths:
        path = location(key, '')
        require_files(**{key: path})
        return path
    names = ('malgunbd.ttf', 'NotoSansCJK-Bold.ttc', 'NanumGothicBold.ttf') if bold else (
        'malgun.ttf', 'NotoSansCJK-Regular.ttc', 'NanumGothic.ttf', 'AppleSDGothicNeo.ttc')
    folders = [Path.home() / '.local/share/fonts', Path.home() / 'Library/Fonts',
               Path('/System/Library/Fonts'), Path('/usr/share/fonts/opentype/noto'),
               Path('/usr/share/fonts/truetype/nanum')]
    if 'WINDIR' in os.environ:
        folders.insert(0, Path(os.environ['WINDIR']) / 'Fonts')
    for folder in folders:
        for name in names:
            if (folder / name).is_file():
                return folder / name
    if bold:
        return font_path()
    raise SystemExit('Korean font required for rendering only. Set font_regular in .local-paths.json.')
