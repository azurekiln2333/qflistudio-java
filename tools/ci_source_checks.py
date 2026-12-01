#!/usr/bin/env python3
"""Source-only checks and failed-test reporting, executed on GitHub Actions."""

import argparse
import ast
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
RECOVERY_ROOT = '.trellis/tasks/11-26-github-cloud-migration/research/recovered-source/'
RECOVERY_DISPOSITION = ROOT / (RECOVERY_ROOT + 'disposition.csv')
NEW_CURATED_NOTES = {
    RECOVERY_ROOT + 'direct/content-import-acceptance.md',
    RECOVERY_ROOT + 'direct/startup-acceptance.md',
}


def historical_payload_paths():
    """Return only exact inert payload paths from the reviewed disposition ledger."""
    if not RECOVERY_DISPOSITION.is_file():
        return set()
    with RECOVERY_DISPOSITION.open('r', encoding='utf-8', newline='') as stream:
        rows = csv.DictReader(stream)
        paths = set()
        for row in rows:
            destination = (row.get('recoveryDestination') or '').replace('\\', '/')
            if (row.get('disposition') == 'private-original-curated'
                    or not destination.startswith(RECOVERY_ROOT)
                    or destination in NEW_CURATED_NOTES):
                continue
            paths.add(destination)
        return paths


def diff_base():
    """Return a usable push base, or None for the bounded HEAD fallback."""
    base = os.environ.get('CHECK_BASE', '').strip()
    if not base or set(base) == {'0'}:
        return None
    result = subprocess.run(
        ['git', 'rev-parse', '--verify', f'{base}^{{commit}}'],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        check=False,
    )
    return base if result.returncode == 0 else None


def diff_paths():
    """List changed paths across the push, with a safe shallow/fresh-HEAD fallback."""
    base = diff_base()
    if base:
        command = ['git', 'diff', '--name-only', '--diff-filter=ACMR', '-z', base, 'HEAD']
    else:
        command = ['git', 'diff-tree', '--root', '--no-commit-id', '--name-only',
                   '--diff-filter=ACMR', '-r', '-z', 'HEAD']
    return [ROOT / item for item in subprocess.check_output(
        command, cwd=ROOT).decode('utf-8').split('\0') if item]


def changed_files():
    return diff_paths()


def check_diff_whitespace():
    """Check the push range, excluding only exact historical payload paths."""
    base = diff_base()
    historical = historical_payload_paths()
    changed = diff_paths()
    for path in changed:
        relative = path.relative_to(ROOT).as_posix()
        if relative in historical:
            continue
        if base:
            command = ['git', 'diff', '--check', '--diff-filter=ACMR', base, 'HEAD', '--', relative]
        else:
            command = ['git', 'diff-tree', '--root', '--no-commit-id', '--check',
                       '--diff-filter=ACMR', '-r', 'HEAD', '--', relative]
        subprocess.run(command, cwd=ROOT, check=True)


def is_historical_payload(path):
    """Match only ledger-listed payloads, never archive documentation or ledgers."""
    try:
        relative = path.relative_to(ROOT).as_posix()
    except ValueError:
        return False
    return relative in historical_payload_paths()


def tracked_files():
    return [ROOT / item for item in subprocess.check_output(
        ['git', 'ls-files', '-z'], cwd=ROOT).decode('utf-8').split('\0') if item]


def check():
    files = tracked_files()
    check_diff_whitespace()
    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        python_source = (relative.startswith(('tools/ci_', 'native/openjdk/', 'scripts/', '.codex/hooks/'))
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
    linter = ROOT / 'scripts/ste-lint-zh.py'
    subprocess.run([sys.executable, str(linter), '--selftest'], cwd=ROOT, check=True)
    # User READMEs use Chinese-smooth mode. Keep them covered on every source
    # run, including changes to the linter itself. English README is not input.
    readmes = {ROOT / 'docs/README.zh-CN.md', ROOT / 'docs/README.zh-TW.md'}
    for path in sorted(set(changed_files()) | readmes):
        if (path.is_file() and path.suffix == '.md'
                and path != ROOT / 'README.md'
                and not is_historical_payload(path)
                and re.search(r'[\u3400-\u9fff]', path.read_text(encoding='utf-8'))):
            options = ['--mode', 'smooth'] if path in readmes else []
            if path == ROOT / 'AGENTS.md':
                # The user requires the collaboration policy verbatim. Its
                # distinct check/verification terms cannot be normalized.
                # Keep all structure/length/marketing rules active.
                options = ['--mode', 'smooth']
            subprocess.run([sys.executable, str(linter), *options, str(path)],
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
