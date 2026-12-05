#!/usr/bin/env python3
"""Observe the complete fixed URI-permission facade in the selected OHOS SDK.

Run after checksum-pinned setup-ohos on a GitHub-hosted runner. Read only the
existing SDK metadata and one fixed facade. Imports and exports remain exact
source text: no import target, neighboring SDK tree or network is followed.
This establishes file contents, not public eligibility or grant/revoke behavior.

Path checks, bounded reads, strict UTF-8, raw identities and report writes reuse
ci_ohos_sdk_identity. Its 2 MiB read ceiling is retained; a facade over 4 KiB
is rejected before decoding or publishing its text.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

import ci_ohos_sdk_identity as identity


SDKUriFacadeError = identity.SDKIdentityError
SOURCE_ROOT = identity.SOURCE_ROOT
METADATA_PATH = identity.METADATA_PATH
FACADE_PATH = SOURCE_ROOT + '/@ohos.application.uriPermissionManager.d.ts'
MAX_FACADE_BYTES = 4096
MAX_REPORT_BYTES = identity.MAX_REPORT_BYTES

_LIMITATIONS = (
    'The caller verifies and restores the SDK archive; this probe reads only the two fixed SDK files.',
    'Success establishes a complete facade observation or explicit fixed-path absence, not API availability.',
    'Numbered line text preserves original line endings; concatenating it reconstructs the strict UTF-8 source.',
    'Import/export text is not parsed or followed. No nested target or alternate SDK module is inferred.',
    'No upstream source ancestry, compiler result, public eligibility, permission verification, '
    'grant/revoke behavior, URI accessibility or device execution is established.',
)


def _publish(destination: Path, evidence: dict) -> None:
    body = (json.dumps(evidence, ensure_ascii=False, sort_keys=True,
                       separators=(',', ':')) + '\n').encode('utf-8')
    if len(body) > MAX_REPORT_BYTES:
        # A dense sequence of short lines can exceed the report budget despite
        # fitting the facade byte limit. Never label truncated text complete.
        error = SDKUriFacadeError('report_limit')
        evidence['status'] = 'failure'
        evidence['error'] = {'code': error.code, 'path': '', 'symbol': ''}
        facade = evidence['facade']
        if facade is not None:
            facade['complete'] = False
            facade['lines'] = []
            facade['evidenceOmitted'] = 'report_limit'
        identity._write(destination, evidence)
        raise error
    identity._write(destination, evidence)


def collect(sdk_home: Path, report: Path) -> dict:
    """Retain schema-1 evidence at a safe destination, or retain failure and raise.

    ``sdk_home`` is the already restored HOS_SDK_HOME, not a discovery base.
    ``report`` must be outside that SDK and must not traverse links. Missing
    facade paths are observations; missing/invalid metadata and unsafe sources
    fail. Non-hosted calls and unsafe destinations leave existing bytes intact.
    All reported paths are fixed SDK-relative paths, never host paths.
    """
    if (os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted'):
        raise SDKUriFacadeError('hosted_only')
    try:
        destination = identity._prepare_report(report, sdk_home)
    except SDKUriFacadeError:
        raise
    except (OSError, TypeError, ValueError):
        raise SDKUriFacadeError('unsafe_path') from None
    evidence = {
        'schema': 1, 'status': 'failure', 'sourceRoot': SOURCE_ROOT,
        'publicStatus': 'not_inferred',
        'limits': {'safeReadBytes': identity.MAX_FILE_BYTES,
                   'facadeBytes': MAX_FACADE_BYTES, 'reportBytes': MAX_REPORT_BYTES},
        'metadata': None, 'facade': None, 'limitations': list(_LIMITATIONS),
    }
    current = ''
    try:
        root = identity._absolute(sdk_home)
        identity._check_chain(root)
        if not root.is_dir():
            raise SDKUriFacadeError('unsafe_path')
        current = METADATA_PATH
        raw = identity._read(root, current)
        evidence['metadata'] = identity._identity(current, raw)
        evidence['metadata']['apiVersion'] = identity._metadata(raw)
        current = FACADE_PATH
        try:
            raw = identity._read(root, current)
        except SDKUriFacadeError as error:
            if error.code != 'missing_file':
                raise
            evidence['facade'] = {
                'path': current, 'status': 'absent', 'absence': 'fixed_path_missing',
                'complete': False, 'lines': [],
            }
        else:
            facade = {**identity._identity(current, raw), 'status': 'present',
                      'complete': False, 'lines': []}
            evidence['facade'] = facade
            if len(raw) > MAX_FACADE_BYTES:
                raise SDKUriFacadeError('source_too_large', current)
            source = identity._text(raw, current)
            facade['lines'] = [{'line': number, 'text': text}
                               for number, text in enumerate(source.splitlines(keepends=True), 1)]
            facade['complete'] = True
        evidence['status'] = 'success'
    except SDKUriFacadeError as error:
        evidence['error'] = {'code': error.code, 'path': error.path, 'symbol': error.symbol}
        _publish(destination, evidence)
        raise
    except OSError:
        error = SDKUriFacadeError('io_error', current)
        evidence['error'] = {'code': error.code, 'path': error.path, 'symbol': error.symbol}
        _publish(destination, evidence)
        raise error from None
    _publish(destination, evidence)
    return evidence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk-home', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    arguments = parser.parse_args(argv)
    try:
        collect(arguments.sdk_home, arguments.report)
    except SDKUriFacadeError as error:
        print('SDK URI facade evidence failed: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
