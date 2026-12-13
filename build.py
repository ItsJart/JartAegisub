"""Build a separate Aegisub 3.4.2 with Jart's two comment-removal buttons."""
from pathlib import Path
import argparse, os, shutil, subprocess, sys, sysconfig, re

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'Aegisub-v3.4.2'
BUILD = SRC / 'build-jart'
OUT = ROOT / 'output'
FLAGS = ['-Ddefault_library=static', '--buildtype=release',
         '--force-fallback-for=zlib,harfbuzz,freetype2,fribidi,libpng,ffms2',
         '-Dfreetype2:harfbuzz=disabled', '-Dharfbuzz:freetype=disabled',
         '-Dharfbuzz:cairo=disabled', '-Dharfbuzz:glib=disabled',
         '-Dharfbuzz:gobject=disabled', '-Dharfbuzz:tests=disabled',
         '-Dharfbuzz:docs=disabled', '-Dfribidi:tests=false',
         '-Dfribidi:docs=false', '-Dlibass:fontconfig=disabled']

def run(*cmd, cwd=ROOT):
    print('>', subprocess.list2cmdline([str(x) for x in cmd]), flush=True)
    subprocess.run([str(x) for x in cmd], cwd=cwd, check=True)

def pin_ffms2(source):
    # v3.4.2 follows FFMS2 HEAD, which now requires FFmpeg 7.1.
    # Release 5.0 explicitly supports the bundled FFmpeg 6.1.
    wrap = source / 'subprojects/ffms2.wrap'
    text = wrap.read_text(encoding='utf-8')
    pattern = r'(?m)^revision\s*=[ \t]*(?:head|5\.0)[ \t]*$'
    text, count = re.subn(pattern, 'revision = 5.0', text)
    if count != 1 or 'https://github.com/FFMS/ffms2.git' not in text:
        raise SystemExit('Unexpected FFMS2 wrap; refusing to change it.')
    # A previous local Meson run may already have fetched the wrong revision.
    # Do not silently overwrite or remove a user checkout.
    checkout = source / 'subprojects/ffms2'
    if checkout.exists():
        tag = subprocess.run(['git', 'describe', '--tags', '--exact-match', 'HEAD'],
                             cwd=checkout, text=True, capture_output=True)
        if tag.returncode or tag.stdout.strip() != '5.0':
            raise SystemExit('Existing FFMS2 checkout is not 5.0. Rename '
                             'subprojects/ffms2 and build-jart in Aegisub-v3.4.2, '
                             'then run again. A new GitHub runner does not need this.')
    wrap.write_text(text, encoding='utf-8')
    print('FFMS2 pinned to release 5.0 (FFmpeg 6.1 compatible)', flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--portable', action='store_true', help='also build portable ZIP; needs packaging tools')
    a = ap.parse_args()
    if os.name != 'nt':
        raise SystemExit('Run on Windows x64, or use the supplied GitHub Actions workflow.')
    if not shutil.which('git'):
        raise SystemExit('Git for Windows is required (https://git-scm.com/download/win).')
    if not SRC.exists():
        run('git', 'clone', '--branch', 'v3.4.2', '--recursive', 'https://github.com/TypesettingTools/Aegisub.git', SRC)
    # Never patch an arbitrary checkout or modify a local installed executable.
    head = subprocess.check_output(['git','rev-parse','HEAD'], cwd=SRC, text=True).strip()
    tag = subprocess.check_output(['git','rev-parse','v3.4.2^{commit}'], cwd=SRC, text=True).strip()
    if head != tag:
        raise SystemExit('Source checkout is not the expected v3.4.2 tag.')
    run('git', 'submodule', 'update', '--init', '--recursive', cwd=SRC)
    marker = 'edit/jart/remove_comments'
    files = [SRC/'src/command/edit.cpp', SRC/'src/libresrc/default_toolbar.json', SRC/'src/subs_edit_box.cpp']
    counts = [f.read_text(encoding='utf-8').count(marker) for f in files]
    header = SRC/'src/command/jart_remove_inline_comments.h'
    if counts == [0,0,0] and not header.exists():
        run(sys.executable, ROOT/'source_patch/apply_source_patch.py', SRC)
    elif counts != [1,1,1] or not header.exists() or header.read_bytes() != (ROOT/'source_patch/jart_remove_inline_comments.h').read_bytes():
        raise SystemExit('Partial or different source patch detected. Use a fresh checkout.')
    pin_ffms2(SRC)
    # wxWidgets in Aegisub v3.4.2 requires legacy CMake policy compatibility.
    run(sys.executable, '-m', 'pip', 'install', 'meson==1.12.1', 'ninja==1.13.2', 'cmake==3.31.10')
    os.environ['PATH'] = sysconfig.get_path('scripts') + os.pathsep + os.environ.get('PATH', '')
    run('cmake', '--version')
    # Meson --vsenv locates an installed MSVC developer environment.
    meson = [sys.executable, '-m', 'mesonbuild.mesonmain']
    if not (BUILD/'build.ninja').exists():
        run(*meson, 'setup', BUILD, SRC, '--vsenv', *FLAGS)
    run(*meson, 'compile', '-C', BUILD)
    exe = BUILD/'aegisub.exe'
    if not exe.is_file():
        raise SystemExit('Compilation finished without the expected aegisub.exe.')
    OUT.mkdir(exist_ok=True)
    shutil.copy2(exe, OUT/'Aegisub_Jart_Edition.exe')
    if a.portable:
        # Upstream portable script needs installer-deps prepared by win-installer.
        run(*meson, 'compile', '-C', BUILD, 'win-installer')
        run(*meson, 'compile', '-C', BUILD, 'win-portable')
        portable = BUILD/'aegisub-portable-64.zip'
        if not portable.is_file():
            raise SystemExit('Expected portable archive was not generated.')
        shutil.copy2(portable, OUT/'Aegisub_Jart_portable.zip')
    print('Build output:', OUT, flush=True)

if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as e:
        raise SystemExit(f'Build stopped: command failed with exit code {e.returncode}.')
