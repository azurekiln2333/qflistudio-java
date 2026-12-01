#!/usr/bin/env python3
"""Capture actual GitHub run/job/artifact metadata without downloading packages."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

from ci_native_inputs import GitHub

WORKFLOWS = {'Native OpenJDK', 'Verify OHOS artifacts', 'Cloud checks', 'Application packages'}
PLATFORMS = ('android', 'ios', 'ohos', 'linux', 'windows', 'macos')
ANDROID_ABIS = ['arm64-v8a', 'x86_64']
ANDROID_ARCHITECTURE_SCOPE = 'supported_arm64_v8a_and_x86_64_only'
ANDROID_ABI_FOLLOW_UP = ('armeabi-v7a requires a separate native, staging, application, '
                         'hosted, and device review')
SIGNING = {'android': 'debug_key_for_testing_not_store_release', 'ios': 'unsigned', 'ohos': 'unsigned',
           'linux': 'unsigned', 'windows': 'unsigned', 'macos': 'ad_hoc_not_notarized'}


def collect(api, run_id):
    run = api.json(f'/actions/runs/{run_id}')
    if run.get('name') not in WORKFLOWS:
        raise RuntimeError('Source run is not an owned CI workflow')
    if run.get('repository', {}).get('full_name') != os.environ['GITHUB_REPOSITORY']:
        raise RuntimeError('Source run belongs to another repository')
    if run.get('status') != 'completed':
        raise RuntimeError('Source run is not complete; collect evidence after its conclusion')
    jobs, page = [], 1
    while True:
        response = api.json(f'/actions/runs/{run_id}/attempts/{run["run_attempt"]}/jobs?per_page=100&page={page}')
        jobs += response['jobs']
        if len(jobs) >= response['total_count']:
            break
        if not response['jobs']:
            raise RuntimeError('Job pagination ended before total_count')
        page += 1
    artifacts = api.artifacts(run_id)
    result = {
        'schema': 1, 'observed_at': datetime.now(timezone.utc).isoformat(),
        'workflow': run['name'], 'run_id': run['id'], 'run_attempt': run['run_attempt'],
        'run_url': run['html_url'], 'head_sha': run['head_sha'], 'head_branch': run['head_branch'],
        'status': run['status'], 'conclusion': run.get('conclusion'), 'event': run['event'],
        'jobs': [{'id': job['id'], 'name': job['name'], 'status': job['status'],
                  'conclusion': job.get('conclusion'), 'url': job['html_url'],
                  'steps': [{'name': step['name'], 'conclusion': step.get('conclusion')}
                            for step in job.get('steps', [])]} for job in jobs],
        'artifacts': [{key: item.get(key) for key in (
            'id', 'name', 'size_in_bytes', 'digest', 'created_at', 'expires_at', 'expired')}
                      for item in artifacts],
        'retention': {'workflow_requested_days': 14, 'github_default_days': 90,
                      'availability': 'read_actual_expires_at_not_repository_default',
                      'fallback': 'manual_workflow_dispatch_after_expiry_or_missed_schedule'},
        'device_execution_verified': False,
        'limitations': ['API metadata only; no package bytes downloaded by evidence collector',
                        'Core baseline remains provisional; final migration is not accepted',
                        'Signing policy is declared by recipes, not cryptographically checked by this collector',
                        'Production signing and notarization are not supplied'],
    }
    if run['name'] == 'Application packages':
        platforms = {}
        for platform in PLATFORMS:
            platform_jobs = [job for job in jobs if job['name'] == f'Package / {platform}']
            # workflow_run uses the default-branch workflow SHA, while the
            # package checkout deliberately uses the triggering native SHA.
            # Bind artifact identity to this run/attempt without equating them.
            package_pattern = rf'packages-{platform}-([a-f0-9]{{40}})-{run["run_attempt"]}'
            intermediate_pattern = rf'flutter-intermediate-{platform}-([a-f0-9]{{40}})-{run["run_attempt"]}'
            packages = [item for item in artifacts if re.fullmatch(package_pattern, item['name'])]
            intermediates = [item for item in artifacts if re.fullmatch(intermediate_pattern, item['name'])]
            status = platform_jobs[0].get('conclusion') if len(platform_jobs) == 1 else 'not_selected_or_missing'
            platforms[platform] = {'job_conclusion': status, 'signing_policy': SIGNING[platform],
                                   'package_artifact_ids': [item['id'] for item in packages],
                                   'package_checkout_commits': sorted({re.fullmatch(
                                       package_pattern, item['name'])[1] for item in packages}),
                                   'intermediate_artifact_ids': [item['id'] for item in intermediates],
                                   'available': bool(packages) and all(not item.get('expired') for item in packages),
                                   'acceptance': 'pending_content_and_runtime_review'}
            if platform == 'android':
                platforms[platform].update({
                    'supported_abis': list(ANDROID_ABIS),
                    'architecture_scope': ANDROID_ARCHITECTURE_SCOPE,
                    'follow_up': ANDROID_ABI_FOLLOW_UP,
                })
        result['platforms'] = platforms
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-run', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        parser.error('Evidence collection runs only on GitHub Actions')
    if not re.fullmatch(r'[0-9]+', args.source_run):
        parser.error('Source run must be numeric')
    api = GitHub(os.environ['GITHUB_REPOSITORY'], os.environ.get('GH_TOKEN', ''))
    result = collect(api, args.source_run)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'cloud-evidence.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    lines = [f'## {result["workflow"]}: {result["conclusion"]}', '',
             f'Run [{result["run_id"]}]({result["run_url"]}), attempt {result["run_attempt"]}.',
             f'Commit: `{result["head_sha"]}`.', '',
             '| Job | Conclusion |', '| --- | --- |']
    lines += [f'| {job["name"]} | {job["conclusion"]} |' for job in result['jobs']]
    lines += ['', '| Artifact | ID | Expired | Actual expiry (UTC) | Digest |',
              '| --- | --- | --- | --- | --- |']
    lines += [f'| {item["name"]} | {item["id"]} | {item["expired"]} | '
              f'{item["expires_at"]} | `{item["digest"]}` |' for item in result['artifacts']]
    lines += ['', 'All owned artifact uploads explicitly request 14 days, not the 90-day default. '
              'Read actual expiry above. Weekly refresh may be delayed or disabled after public-repository '
              'inactivity; use manual dispatch as fallback. No package bytes or device execution were verified '
              'by this metadata collector. Android release scope is arm64-v8a and x86_64. Android content and '
              'runtime review remains pending. ARMv7 support is a separate follow-up; no three-ABI universal '
              'acceptance is claimed. Final core migration acceptance is pending.']
    text = '\n'.join(lines) + '\n'
    (args.output / 'cloud-evidence.md').write_text(text, encoding='utf-8')
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
        stream.write(text)


if __name__ == '__main__':
    main()
