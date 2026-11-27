#!/usr/bin/env python3
"""Hosted old-source/current-environment Flutter evidence, not historical replay."""

import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile

import ci_app_package as ci

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '18b8c661c3681756a85bce8666fbcc280d033117'
SOURCE_PATHS = ('lib/', 'test/', 'tools/java_studio_debug_smoke.dart')
ARMS = ('current', 'old-source-current-environment')
TEST_TIMEOUT = 3600
LIMIT = ('Old application source with current manifests, lock, assets, core and SDK. '
         'Both arms use a disclosed qfli_studio_core alias to the same accepted core checkout. '
         'Not a pristine historical run, migration-causation verdict or device result. '
         'Compare dependency locks and environment identities across both arms first.')


def git(*arguments):
    return subprocess.check_output(['git', *arguments], cwd=ROOT, text=True,
                                   timeout=60).strip()


def stage(output):
    arm = os.environ['QFLI_BASELINE_ARM']
    harness = os.environ['QFLI_BASELINE_HARNESS_SHA']
    if ROOT.name != 'qflistudio-java' or git('rev-parse', 'HEAD') != harness:
        raise RuntimeError('Both arms require the exact current harness in qflistudio-java')
    if git('rev-parse', BASELINE + '^{commit}') != BASELINE:
        raise RuntimeError('The fixed pre-migration source is missing from full history')
    if (ci.CORE_COMMIT != '1ae4674a4b153701b0c3b3ff04b1a1b77a318611'
            or ci.git_head(ROOT.parent / 'qflistudio-core') != ci.CORE_COMMIT):
        raise RuntimeError('The comparison requires the accepted immutable core input')
    provenance = json.loads((output / 'provenance.json').read_text(encoding='utf-8'))
    if (provenance.get('commit') != harness or not provenance.get('dependencies_prepared')
            or not provenance.get('core', {}).get('checkout_verified')
            or not provenance.get('flutter', {}).get('tooling_overrides_verified_in_lock')):
        raise RuntimeError('Trusted current setup and prepare must finish before substitution')
    core = ROOT.parent / 'qflistudio-core'
    alias = ROOT.parent / 'qfli_studio_core'
    core_target = core.resolve(strict=True)
    if alias.exists() or alias.is_symlink():
        if not alias.is_symlink() or alias.resolve(strict=True) != core_target:
            raise RuntimeError('Refusing a conflicting historical-name core alias or path')
    else:
        alias.symlink_to(core, target_is_directory=True)
    alias_target = alias.resolve(strict=True)
    alias_commit = ci.git_head(alias)
    if alias_target != core_target or alias_commit != ci.CORE_COMMIT:
        raise RuntimeError('The historical-name alias must resolve to the accepted core checkout')
    adapter = {'path': str(alias), 'resolved_target': str(alias_target),
               'core_sha': alias_commit,
               'purpose': 'Current-environment compatibility for literal historical sibling paths'}
    protected_paths = ('pubspec.yaml', 'pubspec.lock', 'tools/ci_app_package.py',
                       'tools/ci_flutter_baseline.py')
    protected = {path: ci.digest(ROOT / path) for path in protected_paths}
    source = BASELINE if arm == ARMS[1] else harness
    objects = {path: git('rev-parse', source + ':' + path.rstrip('/'))
               for path in SOURCE_PATHS}
    if arm == ARMS[1]:
        subprocess.run(['git', 'restore', '--source=' + BASELINE, '--worktree', '--',
                        *SOURCE_PATHS], cwd=ROOT, check=True, timeout=120)
    if protected != {path: ci.digest(ROOT / path) for path in protected_paths}:
        raise RuntimeError('Source substitution changed a protected current-harness input')
    lock, evidence = ci.report_resolved_lock(ROOT / 'pubspec.lock', output / 'reports',
                                            'baseline-app-pubspec.lock')
    ci.validate_app_lock(lock)
    jdk = {}
    for name in ('java', 'javac'):
        executable = shutil.which(name)
        if not executable:
            raise RuntimeError('The hosted comparison requires ' + name + ' on PATH')
        result = subprocess.run([executable, '-version'], cwd=ROOT, capture_output=True,
                                text=True, check=False, timeout=30)
        jdk[name] = {'path': executable, 'resolved_path': str(Path(executable).resolve()),
                     'exit_code': result.returncode, 'stdout': result.stdout,
                     'stderr': result.stderr}
        if result.returncode:
            raise RuntimeError(name + ' identity command failed')
    context = {
        'schema': 1, 'arm': arm, 'harness_sha': harness, 'source_sha': source,
        'source_paths': list(SOURCE_PATHS), 'source_objects': objects,
        'compatibility_adapter': adapter,
        'protected_current_inputs_sha256': protected, 'resolved_app_lock': evidence,
        'core': provenance['core'], 'flutter': provenance['flutter'], 'jdk': jdk,
        'runner': provenance['runner'], 'run': provenance['run'],
        'application_directory': str(ROOT), 'temporary_directory': tempfile.gettempdir(),
        'canonical_temporary_directory': str(Path(tempfile.gettempdir()).resolve()),
        'java_home': os.environ.get('JAVA_HOME', ''), 'limits': LIMIT,
    }
    ci.write_json(output / 'baseline-context.json', context)
    print(json.dumps(context, indent=2, ensure_ascii=False), flush=True)


def tests(output):
    context = json.loads((output / 'baseline-context.json').read_text(encoding='utf-8'))
    if context['arm'] != os.environ['QFLI_BASELINE_ARM']:
        raise RuntimeError('The staged arm differs from the test arm')
    command = [str(Path(os.environ['QFLI_FLUTTER_ROOT']) / 'bin/flutter'),
               'test', '--no-pub', '--reporter', 'json']
    result = {'command': command, 'timeout_seconds': TEST_TIMEOUT, 'exit_code': None,
              'status': 'running', 'arm': context['arm']}
    receipt = output / 'test-result.json'
    ci.write_json(receipt, result)
    print('+ ' + ' '.join(command), flush=True)
    try:
        with (output / 'flutter-tests.json').open('wb') as log:
            process = subprocess.Popen(command, cwd=ROOT, env=ci.environment('linux'),
                                       stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            try:
                result['exit_code'] = process.wait(timeout=TEST_TIMEOUT)
                result['status'] = 'completed'
            except subprocess.TimeoutExpired:
                result.update(exit_code=124, status='timed_out')
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=30)
    except OSError as error:
        result.update(exit_code=1, status='process_error', error=ci.redact(str(error)))
    finally:
        ci.write_json(receipt, result)
    print(json.dumps(result, indent=2), flush=True)
    return result['exit_code'] if result['exit_code'] is not None else 1


def report(output):
    def read_json(name):
        path = output / name
        return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None

    context, result = read_json('baseline-context.json'), read_json('test-result.json')
    suites, names, failed = {}, {}, {}
    diagnostics = []
    done = None
    log = output / 'flutter-tests.json'
    transcript = ci.redact(log.read_text(encoding='utf-8', errors='replace')) if log.is_file() else ''
    if log.is_file():
        with log.open(encoding='utf-8', errors='replace') as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except ValueError:
                    diagnostics.append(ci.redact(line.rstrip('\n')))
                    continue  # Retain non-JSON startup/compile errors in job logs too.
                if not isinstance(event, dict):
                    continue
                kind = event.get('type')
                if kind == 'suite':
                    suite = event['suite']
                    suites[suite['id']] = suite.get('path', '')
                elif kind == 'testStart':
                    test = event['test']
                    names[test['id']] = test
                elif kind == 'error':
                    failed.setdefault(event.get('testID'), []).append({
                        'error': ci.redact(str(event.get('error', 'unknown error'))),
                        'stack_trace': ci.redact(str(event.get('stackTrace', ''))),
                    })
                elif kind == 'testDone' and event.get('result') in ('failure', 'error'):
                    failed.setdefault(event.get('testID'), [])
                elif kind == 'done':
                    done = event
    failures = []
    for test_id, errors in failed.items():
        test = names.get(test_id, {})
        failures.append({'test_id': test_id, 'suite': suites.get(test.get('suiteID'), ''),
                         'name': test.get('name', 'test process / unknown test'),
                         'errors': errors or [{'error': 'Failure without an error event',
                                               'stack_trace': ''}]})
    accepted = bool(context and result and result.get('status') == 'completed'
                    and result.get('exit_code') == 0 and done and done.get('success') is True
                    and not failures
                    and os.environ.get('BASELINE_TEST_STEP_OUTCOME') == 'success'
                    and os.environ.get('BASELINE_JOB_STATUS') == 'success')
    evidence = {'arm': os.environ['QFLI_BASELINE_ARM'], 'context': context,
                'test_result': result, 'reporter_done': done, 'failed_tests': failures,
                'non_json_diagnostics': diagnostics, 'suite_passed_in_this_arm': accepted,
                'job_status_before_report': os.environ.get('BASELINE_JOB_STATUS', ''),
                'test_step_outcome': os.environ.get('BASELINE_TEST_STEP_OUTCOME', ''),
                'limits': LIMIT}
    ci.write_json(output / 'failure-report.json', evidence)
    token = 'qfli-baseline-' + secrets.token_hex(16)
    print('::group::Complete Flutter baseline failures and identities', flush=True)
    print('::stop-commands::' + token, flush=True)
    try:
        print('QFLI_BASELINE_TRANSCRIPT_BEGIN', flush=True)
        print(transcript, end='' if transcript.endswith('\n') else '\n', flush=True)
        print('QFLI_BASELINE_TRANSCRIPT_END', flush=True)
        print('QFLI_BASELINE_REPORT_BEGIN', flush=True)
        print(json.dumps(evidence, indent=2, ensure_ascii=False), flush=True)
        print('QFLI_BASELINE_REPORT_END', flush=True)
    finally:
        print('::' + token + '::', flush=True)
        print('::endgroup::', flush=True)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
        stream.write('\n### Flutter old-source/current-environment comparison\n\n')
        stream.write(f'Arm: `{evidence["arm"]}`. Suite passed in this arm: `{accepted}`. '
                     f'Failed test identities: {len(failures)}.\n\n{LIMIT}\n')
        stream.write('Full names, errors and stack traces are in the job log markers. '
                     'Exact transcript, exit receipt, context and locks retain 14 days.\n')
    return 0 if accepted else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('stage', 'tests', 'report'))
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    if (os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch'
            or os.environ.get('RUNNER_OS') != 'Linux'):
        parser.error('Manual GitHub-hosted Linux execution only; no local validation')
    if os.environ.get('QFLI_BASELINE_ARM') not in ARMS:
        parser.error('Unknown comparison arm')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    return {'stage': stage, 'tests': tests, 'report': report}[args.command](args.output_dir)


if __name__ == '__main__':
    sys.exit(main())
