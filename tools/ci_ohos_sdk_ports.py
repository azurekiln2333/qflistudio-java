#!/usr/bin/env python3
"""Collect bounded port declarations from the already restored, selected SDK.

Run on GitHub Actions after checksum-pinned setup-ohos. This is a declaration
observer, not a TypeScript compiler, permission checker or OS implementation.
Missing fixed paths/symbols are evidence, not a fallback search. Access remains
``not_inferred`` even when an attached comment has no restriction annotation.

All source/report IO and declaration masking reuse ci_ohos_sdk_identity. Reports
use its 2 MiB input and 64 KiB output limits. No SDK discovery, download, restore,
product edit, subprocess, or dependency installation occurs here.
"""

from __future__ import annotations

import argparse
from bisect import bisect_right
import json
import os
from pathlib import Path
import re
import sys

import ci_ohos_sdk_identity as identity


SDKPortsError = identity.SDKIdentityError
SOURCE_ROOT = identity.SOURCE_ROOT
METADATA_PATH = identity.METADATA_PATH
MAX_FILE_BYTES = identity.MAX_FILE_BYTES
MAX_REPORT_BYTES = identity.MAX_REPORT_BYTES
MAX_EXCERPT_LINES = 384
MAX_EXCERPT_BYTES = 24 * 1024
MAX_MATCHES_PER_FILE = 64
MAX_OVERLOADS = 16
MAX_SIGNATURE_BYTES = 2048
MAX_DOCUMENT_LINES = 160
MAX_ANNOTATIONS_PER_MATCH = 32

# Both Want module names are observed independently. Neither is a fallback.
# The short uriPermissionManager spelling is a separate absence check, not an
# alias for the actual @ohos.application.uriPermissionManager module.
DECLARATION_PATHS = (
    '@ohos.app.ability.wantConstant.d.ts',
    '@ohos.ability.wantConstant.d.ts',
    '@ohos.file.fileuri.d.ts',
    '@ohos.file.fs.d.ts',
    '@ohos.systemDateTime.d.ts',
    '@ohos.application.uriPermissionManager.d.ts',
    '@ohos.uriPermissionManager.d.ts',
    '@ohos.fileshare.d.ts',
)
_FUNCTIONS = {
    'fileUri': ('getUriFromPath',),
    'fileIo': ('open', 'openSync', 'read', 'readSync', 'close', 'closeSync',
               'copy', 'copySync', 'copyFile', 'copyFileSync'),
    'systemDateTime': ('getUptime',),
    'uriPermissionManager': ('grantUriPermission', 'revokeUriPermission'),
    'fileShare': ('grantUriPermission', 'revokeUriPermission', 'persistPermission',
                  'revokePermission', 'activatePermission', 'deactivatePermission'),
}
_LIMITATIONS = (
    'The caller verifies and restores the SDK archive; this report hashes only selected restored files.',
    'Success means bounded declaration observation, including explicit absence. It does not mean port availability.',
    'Absence applies only to the listed fixed path and named direct scope; no alternate SDK tree is searched.',
    'Annotations and restrictions are unevaluated source ranges. Conditional dynamic/static comments are not executed.',
    'annotationAbsence describes attached local documentation only. Parent scopes are listed in context. '
    'Absent annotations never establish public status, permission eligibility or a permission-free API.',
    'Restriction excerpts include attached prose, access-related parameter/error text and explicit access tags. '
    'They are not a new interpretation of platform policy.',
    'No upstream source ancestry, compiler result, runtime grant/revoke behavior, URI accessibility, '
    'monotonic clock behavior or device execution is established.',
)
_IGNORED_TAGS = {'param', 'return', 'returns', 'throws', 'type'}
_ACCESS_TAGS = {'systemapi', 'permission', 'stagemodelonly', 'famodelonly',
                'internal', 'hide', 'testonly', 'deprecated', 'useinstead'}
_ACCESS_TEXT = re.compile(
    r'\b(?:permission|permissions|sandbox|must|only|cannot|restricted|requires?|'
    r'not\s+(?:a\s+system|supported|permitted|allowed)|system\s+application)\b', re.I)
_TAG = re.compile(r'^@([A-Za-z][A-Za-z0-9_]*)\b')


def _range(first: int, last: int) -> list[int]:
    return [first, last]


class _Evidence:
    """Observe named direct declarations using the existing masked recognizer."""

    def __init__(self, text: str, record: dict):
        self.source = identity._Source(text, record)
        self.record = record
        self.selected: set[int] = set()
        self.doc_ends = [end for _, end in self.source.docs]

    def fail(self, code: str, symbol: str = '') -> None:
        self.source.fail(code, symbol)

    def select(self, first: int, last: int, symbol: str) -> None:
        if first < 1 or last < first or last > len(self.source.lines):
            self.fail('declaration_mismatch', symbol)
        selected = self.selected | set(range(first, last + 1))
        if (len(selected) > MAX_EXCERPT_LINES
                or sum(len(self.source.lines[line - 1].encode('utf-8'))
                       for line in selected) > MAX_EXCERPT_BYTES):
            self.fail('excerpt_limit', symbol)
        self.selected = selected
        self.record['excerpts'] = [
            {'line': line, 'text': self.source.lines[line - 1]} for line in sorted(selected)
        ]

    def documentation(self, offset: int, symbol: str) -> dict:
        # Preserve ALL adjacent JSDoc blocks. In SDK declarations an older
        # block can carry a restriction while a second block supplies @since.
        index = bisect_right(self.doc_ends, offset) - 1
        blocks = []
        boundary = offset
        while index >= 0:
            start, end = self.source.docs[index]
            if self.source.code[end:boundary].strip():
                break
            blocks.append((start, end))
            boundary = start
            index -= 1
        result = {'documentation': [], 'annotations': {}, 'restrictions': [],
                  'annotationAbsence': [], 'publicStatus': 'not_inferred'}
        for start, end in reversed(blocks):
            first, last = self.source.line(start), self.source.line(end - 1)
            if last - first + 1 > MAX_DOCUMENT_LINES:
                self.fail('documentation_limit', symbol)
            result['documentation'].append(_range(first, last))
            entries = []
            for number in range(first, last + 1):
                line = self.source.lines[number - 1]
                # Clean only for recognizing tags; excerpts keep exact bytes
                # decoded as strict UTF-8, without CRLF normalization in hashes.
                clean = re.sub(r'^\s*/\*\*', '', line)
                clean = re.sub(r'\*/\s*$', '', clean)
                clean = re.sub(r'^\s*\*\s?', '', clean).strip()
                if clean:
                    entries.append((number, clean))
            groups = []
            for number, clean in entries:
                tag = _TAG.match(clean)
                if tag or not groups:
                    groups.append([tag.group(1).lower() if tag else '', [(number, clean)]])
                else:
                    groups[-1][1].append((number, clean))
            for tag, lines in groups:
                span = _range(lines[0][0], lines[-1][0])
                text = ' '.join(value for _, value in lines)
                annotation = bool(tag and tag not in _IGNORED_TAGS)
                # Keep attached prose rather than guessing which sentence is
                # an access restriction. Preserve complete wrapped tag blocks
                # for explicit access tags and permission-related errors/args.
                restriction = (not tag or tag in _ACCESS_TAGS
                               or (tag in _IGNORED_TAGS and bool(_ACCESS_TEXT.search(text)))
                               or (tag == 'throws' and bool(re.search(r'\b20[12]\b', text))))
                if annotation:
                    result['annotations'].setdefault(tag, []).append(span)
                if restriction:
                    result['restrictions'].append(span)
                if annotation or restriction:
                    self.select(*span, symbol)
        count = sum(len(spans) for spans in result['annotations'].values())
        if count > MAX_ANNOTATIONS_PER_MATCH:
            self.fail('documentation_limit', symbol)
        result['annotationAbsence'] = [
            tag for tag in ('systemapi', 'permission') if tag not in result['annotations']
        ]
        return result

    def add(self, symbol: str, kind: str, start: int, end: int,
            context: tuple[str, ...] = ()) -> None:
        if len(self.record['matches']) >= MAX_MATCHES_PER_FILE:
            self.fail('match_limit', symbol)
        signature = self.source.text[start:end]
        if len(signature.encode('utf-8')) > MAX_SIGNATURE_BYTES:
            self.fail('signature_limit', symbol)
        first, last = self.source.line(start), self.source.line(end - 1)
        item = {'symbol': symbol, 'kind': kind, 'lineStart': first, 'lineEnd': last,
                'signature': signature, 'context': list(context),
                **self.documentation(start, symbol)}
        self.select(first, last, symbol)
        self.record['matches'].append(item)

    def absent(self, symbol: str, reason: str, context: tuple[str, ...] = ()) -> None:
        self.record['absences'].append({
            'symbol': symbol, 'reason': reason, 'context': list(context),
            'publicStatus': 'not_inferred',
        })

    def scope(self, kind: str, name: str, parent=None, context: tuple[str, ...] = ()):
        symbol = '.'.join((*context, name))
        try:
            scope = self.source.scope(kind, name, parent)
        except SDKPortsError as error:
            if error.code != 'missing_declaration':
                raise
            self.absent(symbol, 'scope_missing', context)
            return None
        # The scope signature ends at its opening brace, not its entire body.
        pattern = rf'\b(?:export\s+|declare\s+)*{kind}\s+{re.escape(name)}\b[^{{}};]*\{{'
        heads = [match for match in re.finditer(pattern, self.source.code)
                 if match.end() - 1 == scope.start]
        if len(heads) != 1:
            self.fail('declaration_mismatch', symbol)
        self.add(symbol, kind, heads[0].start(), scope.start + 1, context)
        return scope

    def functions(self, scope, namespace: str, name: str) -> None:
        symbol = namespace + '.' + name
        context = (namespace,)
        if scope is None:
            self.absent(symbol, 'scope_missing', context)
            return
        source = self.source
        pattern = rf'\b(?:export\s+|declare\s+)*function\s+{re.escape(name)}\s*\('
        heads = [match for match in re.finditer(pattern, source.code)
                 if scope.start < match.start() < scope.end and source.direct(match.start(), scope)]
        # Newer fileIo declarations use explicit namespace re-exports of
        # top-level functions. A similarly named unexported global is not a port.
        exports = []
        if namespace == 'fileIo':
            export_pattern = rf'\bexport\s*\{{\s*{re.escape(name)}\s*\}}\s*;'
            exports = [match for match in re.finditer(export_pattern, source.code)
                       if scope.start < match.start() < scope.end
                       and source.direct(match.start(), scope)]
            globals_ = [match for match in re.finditer(pattern, source.code)
                        if source.direct(match.start(), None)]
            if len(exports) > 1 or (exports and heads):
                self.fail('ambiguous_declaration', symbol)
            if exports:
                heads = globals_
                self.add(symbol, 'reexport', exports[0].start(), exports[0].end(), context)
            elif globals_ and not heads:
                self.absent(symbol, 'not_reexported', context)
                return
        if not heads:
            self.absent(symbol, 'declaration_missing', context)
            return
        if len(heads) > MAX_OVERLOADS:
            self.fail('match_limit', symbol)
        for head in heads:
            opening = head.end() - 1
            closing = source.pairs[opening]
            parent = None if exports else scope
            end = self.end(head.start(), parent)
            if closing >= end or not re.fullmatch(r'\s*:\s*\S[\s\S]*;', source.code[closing + 1:end]):
                self.fail('declaration_mismatch', symbol)
            self.add(symbol, 'function', head.start(), end, context)

    def end(self, offset: int, scope) -> int:
        boundary = len(self.source.code) if scope is None else scope.end
        for match in re.finditer(';', self.source.code[offset:boundary]):
            end = offset + match.start()
            if self.source.direct(end, scope):
                return end + 1
        self.fail('declaration_mismatch')

    def member(self, scope, name: str, context: tuple[str, ...], *, field: bool = False) -> None:
        symbol = '.'.join((*context, name))
        if scope is None:
            self.absent(symbol, 'scope_missing', context)
            return
        operator = r'\s*\??\s*:' if field else r'\s*='
        heads = [match for match in re.finditer(rf'\b{re.escape(name)}{operator}', self.source.code)
                 if scope.start < match.start() < scope.end and self.source.direct(match.start(), scope)]
        if not heads:
            self.absent(symbol, 'declaration_missing', context)
            return
        if len(heads) != 1:
            self.fail('ambiguous_declaration', symbol)
        head = heads[0]
        if field:
            end = self.end(head.start(), scope)
        else:
            end = scope.end
            for match in re.finditer('[,;]', self.source.code[head.end():scope.end]):
                offset = head.end() + match.start()
                if self.source.direct(offset, scope):
                    end = offset + 1
                    break
            value = self.source.code[head.end():end].rstrip(',; \r\n\t')
            if not re.fullmatch(r'\s*(?:0[xX][0-9A-Fa-f]+|0[bB][01]+|[0-9]+)\s*', value):
                self.fail('declaration_mismatch', symbol)
        self.add(symbol, 'field' if field else 'enum_member', head.start(), end, context)


def _observe(text: str, record: dict, relative: str) -> None:
    evidence = _Evidence(text, record)
    if relative in DECLARATION_PATHS[:2]:
        namespace = evidence.scope('namespace', 'wantConstant')
        flags = (evidence.scope('enum', 'Flags', namespace, ('wantConstant',))
                 if namespace is not None else None)
        evidence.member(flags, 'FLAG_AUTH_READ_URI_PERMISSION', ('wantConstant', 'Flags'))
        return
    namespace = {
        '@ohos.file.fileuri.d.ts': 'fileUri',
        '@ohos.file.fs.d.ts': 'fileIo',
        '@ohos.systemDateTime.d.ts': 'systemDateTime',
        '@ohos.application.uriPermissionManager.d.ts': 'uriPermissionManager',
        '@ohos.uriPermissionManager.d.ts': 'uriPermissionManager',
        '@ohos.fileshare.d.ts': 'fileShare',
    }[relative]
    scope = evidence.scope('namespace', namespace)
    for name in _FUNCTIONS[namespace]:
        evidence.functions(scope, namespace, name)
    if namespace == 'systemDateTime':
        enum = (evidence.scope('enum', 'TimeType', scope, (namespace,))
                if scope is not None else None)
        evidence.member(enum, 'STARTUP', (namespace, 'TimeType'))
    elif namespace == 'fileShare':
        enum = (evidence.scope('enum', 'OperationMode', scope, (namespace,))
                if scope is not None else None)
        evidence.member(enum, 'READ_MODE', (namespace, 'OperationMode'))
        policy = (evidence.scope('interface', 'PolicyInfo', scope, (namespace,))
                  if scope is not None else None)
        for name in ('uri', 'operationMode'):
            evidence.member(policy, name, (namespace, 'PolicyInfo'), field=True)


def _publish(destination: Path, evidence: dict) -> None:
    body = json.dumps(evidence, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    if len(body) + 1 > MAX_REPORT_BYTES:
        evidence['status'] = 'failure'
        evidence['error'] = {'code': 'report_limit', 'path': '', 'symbol': ''}
        # Never publish truncated restrictions with a success status. Preserve
        # completed raw identities, and explicitly omit the incomplete evidence.
        for record in evidence['declarations']:
            record['matches'] = []
            record['excerpts'] = []
            record['evidenceOmitted'] = 'report_limit'
        identity._write(destination, evidence)
        raise SDKPortsError('report_limit')
    identity._write(destination, evidence)


def collect(sdk_home: Path, report: Path) -> dict:
    """Write schema-1 observations and return them, or retain a failure and raise.

    ``sdk_home`` is the already restored HOS_SDK_HOME, not an SDK search base.
    ``report`` must be outside that SDK and must not traverse links. Metadata is
    mandatory; missing selected declarations are explicitly scoped observations.
    Other read/parse/budget errors raise SDKPortsError. Unsafe destinations and
    non-hosted calls write nothing. Error fields never include absolute paths.
    """
    if (os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted'):
        raise SDKPortsError('hosted_only')
    try:
        destination = identity._prepare_report(report, sdk_home)
    except SDKPortsError:
        raise
    except (OSError, TypeError, ValueError):
        raise SDKPortsError('unsafe_path') from None
    evidence = {
        'schema': 1, 'status': 'failure', 'sourceRoot': SOURCE_ROOT,
        'publicStatus': 'not_inferred',
        'limits': {'fileBytes': MAX_FILE_BYTES, 'reportBytes': MAX_REPORT_BYTES,
                   'excerptLinesPerFile': MAX_EXCERPT_LINES,
                   'excerptBytesPerFile': MAX_EXCERPT_BYTES,
                   'matchesPerFile': MAX_MATCHES_PER_FILE, 'overloadsPerSymbol': MAX_OVERLOADS,
                   'signatureBytes': MAX_SIGNATURE_BYTES, 'documentLines': MAX_DOCUMENT_LINES,
                   'annotationsPerMatch': MAX_ANNOTATIONS_PER_MATCH},
        'metadata': None, 'declarations': [], 'limitations': list(_LIMITATIONS),
    }
    current = ''
    try:
        root = identity._absolute(sdk_home)
        identity._check_chain(root)
        if not root.is_dir():
            raise SDKPortsError('unsafe_path')
        current = METADATA_PATH
        raw = identity._read(root, current)
        evidence['metadata'] = identity._identity(current, raw)
        evidence['metadata']['apiVersion'] = identity._metadata(raw)
        current = SOURCE_ROOT
        identity._check_chain(root / current, relative=current)
        if not (root / current).is_dir():
            raise SDKPortsError('unsafe_path', current)
        for relative in DECLARATION_PATHS:
            current = SOURCE_ROOT + '/' + relative
            try:
                raw = identity._read(root, current)
            except SDKPortsError as error:
                if error.code != 'missing_file':
                    raise
                evidence['declarations'].append({
                    'path': current, 'status': 'absent', 'absence': 'fixed_path_missing',
                    'matches': [], 'absences': [], 'excerpts': [],
                })
                continue
            record = {**identity._identity(current, raw), 'status': 'present',
                      'matches': [], 'absences': [], 'excerpts': []}
            evidence['declarations'].append(record)
            _observe(identity._text(raw, current), record, relative)
        evidence['status'] = 'success'
    except SDKPortsError as error:
        evidence['error'] = {'code': error.code, 'path': error.path, 'symbol': error.symbol}
        _publish(destination, evidence)
        raise
    except OSError:
        error = SDKPortsError('io_error', current)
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
    except SDKPortsError as error:
        print('SDK port declaration evidence failed: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
