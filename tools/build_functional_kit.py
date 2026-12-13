# Builds the functional test kit in dist/functional-kit/. Copyright (c) 2026 nudarofficial. MIT License, see LICENSE.
# Usage, from the repository root: python3 tools/build_functional_kit.py
# Output: humanize-tests.zip (skill/ = skills/humanize, cases/ = tests/functional/cases) and the kit files
# listed in KIT_FILES. Copy the folder to the test machine and double-click run-tests.cmd (automatic mode)
# or run-tests-named.cmd (Humanize asked for by name). Python 3 is needed on the test machine.
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT_FILES = ('run_tests.py', 'kit.py', 'kit.json', 'gemini-policy.toml', 'claude-settings.json', 'run-tests.cmd', 'run-tests-named.cmd',
             'README.md')


def build(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out / 'humanize-tests.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for name in ('plugin.json', 'icon.png'):  # Claude Code loads Humanize as this plugin (run_tests.make_plugin_dir)
            info = zipfile.ZipInfo('plugin/.claude-plugin/' + name, date_time=(2026, 12, 6, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, (ROOT / '.claude-plugin' / name).read_bytes())
        for prefix, src in (('skill', ROOT / 'skills' / 'humanize'), ('cases', ROOT / 'tests' / 'functional' / 'cases')):
            for p in sorted(src.rglob('*')):
                if p.is_file() and '__pycache__' not in p.parts:
                    info = zipfile.ZipInfo(prefix + '/' + p.relative_to(src).as_posix(), date_time=(2026, 12, 6, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info, p.read_bytes())
    for name in KIT_FILES:
        shutil.copyfile(ROOT / 'tests' / 'functional' / name, out / name)
    return out


if __name__ == '__main__':
    print(build(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'dist' / 'functional-kit'))
