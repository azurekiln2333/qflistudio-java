#!/usr/bin/env python3
"""Source-only checks and failed-test reporting, executed on GitHub Actions."""

import argparse
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def tracked_files():
    return [ROOT / item for item in subprocess.check_output(
        ['git', 'ls-files', '-z'], cwd=ROOT).decode('utf-8').split('\0') if item]


def changed_files():
    base = os.environ.get('CHECK_BASE', '')
    if base and set(base) != {'0'}:
        command = ['git', 'diff', '--name-only', '--diff-filter=ACMR', '-z', base, 'HEAD']
    else:
        command = ['git', 'diff-tree', '--root', '--no-commit-id', '--name-only',
                   '--diff-filter=ACMR', '-r', '-z', 'HEAD']
    return [ROOT / item for item in subprocess.check_output(command, cwd=ROOT).decode(
        'utf-8').split('\0') if item]


def check():
    files = tracked_files()
    subprocess.run(['git', 'show', '--format=', '--check', 'HEAD'], cwd=ROOT, check=True)
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        python_source = (relative.startswith(('tools/ci_', 'native/openjdk/', 'scripts/'))
                         or relative == 'tools/prepare_javaee_packs.py')
        if python_source and path.suffix == '.py':
            ast.parse(path.read_text(encoding='utf-8-sig'), filename=relative)
        if relative.startswith('native/openjdk/') and path.suffix == '.sh':
            subprocess.run(['bash', '-n', str(path)], cwd=ROOT, check=True)
        if relative.startswith('.github/workflows/') and path.suffix in ('.yml', '.yaml'):
            for line in path.read_text(encoding='utf-8').splitlines():
                match = re.search(r'\buses:\s*(\S+)', line)
                if match and not re.fullmatch(r'[^\s@]+@[a-f0-9]{40}', match[1]):
                    raise RuntimeError(f'{relative}: action is not pinned by full SHA: {match[1]}')
    # Lint only changed Chinese Markdown. Existing unrelated authored documents
    # are not rewritten by the packaging peer. A failure remains a real gate.
    for path in changed_files():
        if path.is_file() and path.suffix == '.md' and re.search(
                r'[\u3400-\u9fff]', path.read_text(encoding='utf-8')):
            subprocess.run([sys.executable, str(ROOT / 'scripts/ste-lint-zh.py'), str(path)],
                           cwd=ROOT, check=True)
    print('Cloud source checks completed; no compilation or device result is implied.')


def report_tests(log):
    tests, suites, failures = {}, {}, []
    for line in Path(log).read_text(encoding='utf-8', errors='replace').splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        kind = item.get('type')
        if kind == 'suite':
            suites[item['suite']['id']] = item['suite'].get('path', '')
        elif kind == 'testStart':
            test = item['test']
            tests[test['id']] = suites.get(test.get('suiteID'), '') + ': ' + test.get('name', '')
        elif kind == 'error':
            failures.append(tests.get(item.get('testID'), 'test process') + '\n' +
                            str(item.get('error', 'unknown error')))
    for message in failures[:20]:
        message = message[:3000].replace('%', '%25').replace('\r', '').replace('\n', '%0A')
        print('::error title=Flutter test failure::' + message)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
        stream.write(f'\nFlutter test JSON reported {len(failures)} error events. '
                     'Use the job conclusion and retained full report for acceptance.\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check', 'report-tests'))
    parser.add_argument('--log')
    args = parser.parse_args()
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        parser.error('Run checks on GitHub Actions only; local validation is prohibited')
    if args.command == 'check':
        check()
    else:
        report_tests(args.log)


if __name__ == '__main__':
    main()
