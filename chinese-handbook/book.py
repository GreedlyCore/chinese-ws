#!/usr/bin/env python3
"""Build, preview, and explicitly publish the reviewed handbook editions."""
import argparse
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent
BUILD = ROOT / 'build'
OFFLINE = BUILD / 'offline'
REVIEW = BUILD / 'review.json'


def run(command, **kwargs):
    return subprocess.run(command, cwd=WORKSPACE, check=True, **kwargs)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    files = []
    for path in ROOT.rglob('*'):
        relative = path.relative_to(ROOT)
        if any(part in {'sources', 'build', 'artifacts', 'dist', '__pycache__', '.venv'} for part in relative.parts):
            continue
        if path.is_file():
            files.append(path)
    files.extend(path for path in (WORKSPACE / 'hanzi-graph' / 'dist').rglob('*') if path.is_file())
    files.extend([WORKSPACE / 'AGENTS.md', WORKSPACE / '.github/workflows/pages.yml'])
    return {str(path.relative_to(WORKSPACE)): digest(path) for path in sorted(files)}


def artifacts():
    return {str(path.relative_to(OFFLINE)): digest(path)
            for path in sorted(OFFLINE.rglob('*')) if path.is_file()}


def build_environment():
    env = os.environ.copy()
    tool_dirs = sorted(Path('/usr/local/texlive').glob('*/bin/*'), reverse=True)
    env['PATH'] = os.pathsep.join([env.get('PATH', ''), *(str(path) for path in tool_dirs)])
    if not shutil.which('pandoc', path=env['PATH']) and shutil.which('docker', path=env['PATH']):
        tools = BUILD / 'tools'
        tools.mkdir(parents=True, exist_ok=True)
        wrapper = tools / 'pandoc'
        # This fallback uses an existing image; dependency installation stays explicit.
        wrapper.write_text('#!/bin/sh\nexec docker run --rm --pull=never -i -e HANDBOOK_GRAPH_WORDS '
                           f'-v {shlex.quote(str(WORKSPACE) + ":" + str(WORKSPACE) + ":ro")} '
                           f'-w {shlex.quote(str(WORKSPACE))} pandoc/core:3.6 "$@"\n')
        wrapper.chmod(0o755)
        env['PATH'] = str(tools) + os.pathsep + env['PATH']
    missing = [name for name in ('pandoc', 'xelatex', 'latexmk', 'pdftocairo')
               if not shutil.which(name, path=env['PATH'])]
    if missing:
        raise RuntimeError('Missing build tools: ' + ', '.join(missing) + '. See chinese-handbook/README.md.')
    return env


def build():
    BUILD.mkdir(exist_ok=True)
    before = sources()
    run([sys.executable, str(ROOT / 'web/build.py')], env=build_environment())
    # Stage the same directory layout used by GitHub Pages, including graph links.
    staging = BUILD / 'offline-next'
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(WORKSPACE / 'hanzi-graph/dist', staging)
    shutil.copytree(ROOT / 'web/dist', staging / 'handbook')
    after = sources()
    if before != after:
        raise RuntimeError('Sources changed during the build. Build again before reviewing.')
    if OFFLINE.exists():
        shutil.rmtree(OFFLINE)
    staging.rename(OFFLINE)
    REVIEW.write_text(json.dumps({'sources': after, 'artifacts': artifacts()}, ensure_ascii=False, indent=2) + '\n')
    print(f'\nPDF: {ROOT / "build/main.pdf"}\nWebpage: {OFFLINE / "handbook/index.html"}')
    print('Preview: python3 chinese-handbook/book.py preview')
    print('Local build complete. Nothing was committed, pushed, or published.')


def verify_review():
    if not REVIEW.exists():
        raise RuntimeError('Build both editions with book.py build before reviewing or publishing.')
    recorded = json.loads(REVIEW.read_text())
    if recorded['sources'] != sources() or recorded['artifacts'] != artifacts():
        raise RuntimeError('Sources or offline output changed since the build. Rebuild and review both editions again.')
    if digest(ROOT / 'build/main.pdf') != digest(OFFLINE / 'handbook/handbook.pdf'):
        raise RuntimeError('The PDF differs from the reviewed webpage download. Rebuild both editions.')


def preview(port):
    verify_review()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OFFLINE))
    with http.server.ThreadingHTTPServer(('127.0.0.1', port), handler) as server:
        print(f'Webpage: http://127.0.0.1:{server.server_port}/handbook/', flush=True)
        print(f'PDF: http://127.0.0.1:{server.server_port}/handbook/handbook.pdf', flush=True)
        print('Local preview only. Press Ctrl+C to stop.', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def publish(reviewed, dry_run):
    verify_review()
    command = ['git', 'push', 'origin', 'HEAD:main']
    dirty = run(['git', 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
    branch = run(['git', 'branch', '--show-current'], capture_output=True, text=True).stdout.strip()
    if dry_run:
        print('Would run after explicit approval: ' + shlex.join(command))
        print('GitHub Pages builds and publishes both editions from main after the push.')
        if dirty:
            print('Publication blocked until the reviewed changes are committed and the worktree is clean.')
        if branch != 'main':
            print('Publication blocked: switch to main and rebuild/review first.')
        print('Dry run only: no remote command was executed.')
        return
    if not reviewed:
        raise RuntimeError('Publication requires Anton to review both offline editions and explicitly approve. '
                           'Only then use publish --reviewed.')
    if dirty:
        raise RuntimeError('Commit the reviewed changes and resolve other worktree changes before publishing. '
                           'This command never stages or commits files automatically.')
    if branch != 'main':
        raise RuntimeError('Publish from main only. Switch to main, rebuild, and review first.')
    run(command)
    print('Push completed. GitHub Pages handles the deployment; check its workflow result.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('build', help='Build the PDF and a complete offline website; never publish')
    preview_parser = commands.add_parser('preview', help='Serve the reviewed build on localhost')
    preview_parser.add_argument('--port', type=int, default=8000)
    publish_parser = commands.add_parser('publish', help='Push reviewed, committed changes to GitHub Pages')
    publish_parser.add_argument('--reviewed', action='store_true', help='Explicit confirmation of review and approval')
    publish_parser.add_argument('--dry-run', action='store_true', help='Validate and describe publication without any push')
    args = parser.parse_args()
    try:
        if args.command == 'build':
            build()
        elif args.command == 'preview':
            preview(args.port)
        else:
            publish(args.reviewed, args.dry_run)
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
