#!/usr/bin/env python3
"""Observe bounded in-memory inflate declarations in the restored OHOS SDK.

Run after checksum-pinned setup-ohos. The fixed zlib module, BasicServicesKit
export and SDK metadata are read without discovery, download or execution.
Success includes scoped absences; the selected-SDK tests separately require
the real memory-inflate primitives. No ZIP parser, stage or device is run.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import sys

import ci_ohos_sdk_identity as identity
import ci_ohos_sdk_ports as ports


SDKZipProbeError = identity.SDKIdentityError
SOURCE_ROOT = 'default/openharmony/ets'
METADATA_PATH = identity.METADATA_PATH
ZLIB_PATH = SOURCE_ROOT + '/api/@ohos.zlib.d.ts'
KIT_PATH = SOURCE_ROOT + '/kits/@kit.BasicServicesKit.d.ts'
DECLARATION_PATHS = (ZLIB_PATH, KIT_PATH)
MAX_FILE_BYTES = identity.MAX_FILE_BYTES
MAX_REPORT_BYTES = identity.MAX_REPORT_BYTES
MAX_SIGNATURE_BYTES = ports.MAX_SIGNATURE_BYTES
MAX_OVERLOADS = ports.MAX_OVERLOADS
MAX_MATCHES_PER_FILE = ports.MAX_MATCHES_PER_FILE
MAX_EXCERPT_LINES = ports.MAX_EXCERPT_LINES
MAX_EXCERPT_BYTES = ports.MAX_EXCERPT_BYTES

_METHODS = ('inflateInit2', 'inflate', 'getZStream', 'inflateEnd')
_FIELDS = ('nextIn', 'availableIn', 'totalIn', 'nextOut', 'availableOut', 'totalOut')
_ENUMS = {'ReturnStatus': ('OK', 'STREAM_END', 'NEED_DICT', 'BUF_ERROR'),
          'CompressFlushMode': ('NO_FLUSH', 'FINISH')}
_LIMITATIONS = (
    'The caller verifies the restored SDK archive. Only the listed fixed files are read and hashed.',
    'Success means bounded declaration observation, including scoped absence, not API or ZIP-stage acceptance.',
    'Attached annotations and parent-scope context are unevaluated source ranges. Conditional declarations are not executed.',
    'Absent restrictions never establish public status, permission eligibility or a permission-free API.',
    'No compiler result, native buffer behavior, raw-DEFLATE execution, cancellation, I/O quiescence or device execution is established.',
)


class _ZipEvidence(ports._Evidence):
    """Add direct object members to the existing immutable source recognizer."""

    def object_scope(self, name: str, parent, context: tuple[str, ...]):
        symbol = '.'.join((*context, name))
        if parent is None:
            self.absent(symbol, 'scope_missing', context)
            return None
        try:
            scope = self.source.scope(('class', 'interface'), name, parent)
        except SDKZipProbeError as error:
            if error.code != 'missing_declaration':
                raise
            self.absent(symbol, 'scope_missing', context)
            return None
        pattern = rf'\b(?:export\s+|declare\s+|abstract\s+)*(class|interface)\s+{re.escape(name)}\b[^{{}};]*\{{'
        heads = [match for match in re.finditer(pattern, self.source.code)
                 if match.end() - 1 == scope.start]
        if len(heads) != 1:
            self.fail('declaration_mismatch', symbol)
        self.add(symbol, heads[0].group(1), heads[0].start(), scope.start + 1, context)
        return scope

    def methods(self, scope, name: str) -> None:
        context = ('zlib', 'Zip')
        symbol = '.'.join((*context, name))
        if scope is None:
            self.absent(symbol, 'scope_missing', context)
            return
        source = self.source
        pattern = rf'\b(?:(?:public|static|abstract|declare)\s+)*{re.escape(name)}\s*\??\s*\('
        heads = [match for match in re.finditer(pattern, source.code)
                 if scope.start < match.start() < scope.end and source.direct(match.start(), scope)]
        if not heads:
            self.absent(symbol, 'declaration_missing', context)
            return
        if len(heads) > MAX_OVERLOADS:
            self.fail('match_limit', symbol)
        for head in heads:
            opening = head.end() - 1
            closing = source.pairs[opening]
            end = self.end(head.start(), scope)
            if closing >= end or not re.fullmatch(r'\s*:\s*\S[\s\S]*;', source.code[closing + 1:end]):
                self.fail('declaration_mismatch', symbol)
            self.add(symbol, 'method', head.start(), end, context)
            if name == 'inflateInit2':
                # Keep the documented windowBits modes as source evidence.
                for first, last in self.record['matches'][-1]['documentation']:
                    self.select(first, last, symbol)

    def stream_field(self, scope, name: str) -> None:
        context = ('zlib', 'ZStream')
        symbol = '.'.join((*context, name))
        if scope is None:
            self.absent(symbol, 'scope_missing', context)
            return
        try:
            values = self.source.properties(scope, name, symbol, MAX_OVERLOADS)
        except SDKZipProbeError as error:
            if error.code != 'missing_declaration':
                raise
            self.absent(symbol, 'declaration_missing', context)
            return
        for start, end, type_name, optional in values:
            self.add(symbol, 'field', start, end, context)
            self.record['matches'][-1].update({'observedType': type_name, 'optional': optional})

    def enum_member(self, scope, enum: str, name: str) -> None:
        context = ('zlib', enum)
        symbol = '.'.join((*context, name))
        if scope is None:
            self.absent(symbol, 'scope_missing', context)
            return
        source = self.source
        heads = [match for match in re.finditer(rf'\b{re.escape(name)}\s*=', source.code)
                 if scope.start < match.start() < scope.end and source.direct(match.start(), scope)]
        if not heads:
            self.absent(symbol, 'declaration_missing', context)
            return
        if len(heads) != 1:
            self.fail('ambiguous_declaration', symbol)
        head = heads[0]
        end = scope.end
        for match in re.finditer('[,;]', source.code[head.end():scope.end]):
            offset = head.end() + match.start()
            if source.direct(offset, scope):
                end = offset + 1
                break
        value = source.code[head.end():end].rstrip(',; \r\n\t').strip()
        if not re.fullmatch(r'-?(?:0[xX][0-9A-Fa-f]{1,16}|0[bB][01]{1,64}|[0-9]{1,20})', value):
            self.fail('declaration_mismatch', symbol)
        self.add(symbol, 'enum_member', head.start(), end, context)
        unsigned = value.lstrip('-').lower()
        base = 16 if unsigned.startswith('0x') else 2 if unsigned.startswith('0b') else 10
        self.record['matches'][-1]['numericValue'] = int(value, base)


def _zlib(text: str, record: dict) -> None:
    evidence = _ZipEvidence(text, record)
    namespace = evidence.scope('namespace', 'zlib')
    evidence.functions(namespace, 'zlib', 'createZipSync')
    zip_scope = evidence.object_scope('Zip', namespace, ('zlib',))
    for name in _METHODS:
        evidence.methods(zip_scope, name)
    stream = evidence.object_scope('ZStream', namespace, ('zlib',))
    for name in _FIELDS:
        evidence.stream_field(stream, name)
    for name, members in _ENUMS.items():
        scope = evidence.scope('enum', name, namespace, ('zlib',)) if namespace is not None else None
        if namespace is None:
            evidence.absent('zlib.' + name, 'scope_missing', ('zlib',))
        for member in members:
            evidence.enum_member(scope, name, member)
    exports = [match for match in re.finditer(r'\bexport\s+default\s+zlib\s*;', evidence.source.code)
               if evidence.source.direct(match.start(), None)]
    if len(exports) > 1:
        evidence.fail('ambiguous_declaration', 'zlib.defaultExport')
    if exports:
        evidence.add('zlib.defaultExport', 'default_export', exports[0].start(), exports[0].end())
    else:
        evidence.absent('zlib.defaultExport', 'declaration_missing')


def _kit(text: str, record: dict) -> None:
    evidence = _ZipEvidence(text, record)
    source = evidence.source
    # The module literal is inspected only after the masked code proves this
    # is an actual top-level export, not a comment, string or nested decoy.
    pattern = r'\bexport\s*\{\s*default\s+as\s+zlib\s*\}\s*from\s*([\"\'])@ohos\.zlib\1\s*;'
    heads = [match for match in re.finditer(pattern, source.text)
             if source.code[match.start():match.start() + 6] == 'export'
             and source.direct(match.start(), None) and source.direct(match.end() - 1, None)]
    symbol = 'BasicServicesKit.zlib'
    if len(heads) > 1:
        evidence.fail('ambiguous_declaration', symbol)
    imports = []
    for head in re.finditer(r'\bimport\b', source.code):
        if not source.direct(head.start(), None):
            continue
        end = evidence.end(head.start(), None)
        code = source.code[head.start():end]
        # Only lexical local zlib bindings can supply the grouped export.
        # Unknown named/namespace/combined import forms never become aliases.
        if not re.search(r'\bzlib\b', code):
            continue
        signature = source.text[head.start():end]
        if not re.fullmatch(r"import\s+zlib\s+from\s*([\"'])@ohos\.zlib\1\s*;", signature):
            evidence.fail('ambiguous_declaration', symbol)
        imports.append((head.start(), end))
    if len(imports) > MAX_OVERLOADS:
        evidence.fail('match_limit', symbol)
    # Same-origin conditional imports are observed independently. A competing
    # local declaration prevents attributing any grouped export to that import.
    shadow = r'\b(?:function\s*\*?\s*|(?:class|interface|namespace|enum|type)\s+)zlib\b'
    if any(source.direct(match.start(), None) for match in re.finditer(shadow, source.code)):
        evidence.fail('ambiguous_declaration', symbol)
    for head in re.finditer(r'\b(?:const|let|var)\b', source.code):
        if (source.direct(head.start(), None)
                and re.search(r'\bzlib\b', source.code[head.start():evidence.end(head.start(), None)])):
            evidence.fail('ambiguous_declaration', symbol)
    groups = []
    module_exports = []
    for head in re.finditer(r'\bexport\s*\{', source.code):
        if not source.direct(head.start(), None):
            continue
        opening = head.end() - 1
        closing = source.pairs[opening]
        end = evidence.end(head.start(), None)
        # This branch links local imports only. Direct module re-exports above
        # have their own exact source-module proof and are never guessed here.
        module_reexport = source.code[closing + 1:end].strip() != ';'
        selected = []
        for item in source.code[opening + 1:closing].split(','):
            item = item.strip()
            if not item:
                continue
            binding = re.fullmatch(r'([A-Za-z_$][A-Za-z0-9_$]*)(?:\s+as\s+([A-Za-z_$][A-Za-z0-9_$]*))?', item)
            if binding is None:
                if re.search(r'\bzlib\b', item):
                    evidence.fail('declaration_mismatch', symbol)
                continue
            local, exported = binding.group(1), binding.group(2) or binding.group(1)
            if exported == 'zlib':
                if not module_reexport and local != 'zlib':
                    evidence.fail('declaration_mismatch', symbol)
                selected.append(local)
        if len(selected) > 1:
            evidence.fail('ambiguous_declaration', symbol)
        if selected:
            if module_reexport:
                module_exports.append(head.start())
            else:
                groups.append((head.start(), end))
    if len(groups) > MAX_OVERLOADS or len(module_exports) > MAX_OVERLOADS:
        evidence.fail('match_limit', symbol)
    known_exports = {head.start() for head in heads}
    if (heads or groups) and any(start not in known_exports for start in module_exports):
        evidence.fail('ambiguous_declaration', symbol)
    if heads and (imports or groups):
        evidence.fail('ambiguous_declaration', symbol)
    if heads:
        evidence.add(symbol, 'reexport', heads[0].start(), heads[0].end())
        record['matches'][-1].update({
            'moduleSpecifier': '@ohos.zlib', 'importedName': 'default',
            'exportedName': 'zlib', 'bindingForm': 'direct_reexport',
        })
        return
    linked = []
    for start, end in groups:
        preceding = [entry for entry in imports if entry[0] < start]
        if not preceding:
            evidence.absent(symbol, 'default_import_missing')
            return
        linked.append((start, end, preceding[-1]))
    for start, end in imports:
        evidence.add('BasicServicesKit.zlibImport', 'import', start, end)
        record['matches'][-1].update({
            'moduleSpecifier': '@ohos.zlib', 'importedName': 'default', 'localName': 'zlib',
        })
    for start, end, (import_start, import_end) in linked:
        evidence.add(symbol, 'reexport', start, end)
        record['matches'][-1].update({
            'moduleSpecifier': '@ohos.zlib', 'importedName': 'default',
            'localName': 'zlib', 'exportedName': 'zlib',
            'bindingForm': 'default_import_grouped_export',
            'importLineStart': source.line(import_start),
            'importLineEnd': source.line(import_end - 1), 'sameBindingIdentity': True,
        })
    if not linked:
        evidence.absent(symbol, 'exact_reexport_missing')


def collect(sdk_home: Path, report: Path) -> dict:
    """Write bounded observations or a partial failure report and raise.

    Metadata and the selected ETS root are mandatory. Missing fixed files or
    named direct declarations are explicit scoped absence, never substitutes.
    Unsafe report destinations and non-hosted calls preserve existing bytes.
    Source/report path and bounded IO checks are shared with the SDK probes.
    """
    if (os.environ.get('GITHUB_ACTIONS') != 'true'
            or os.environ.get('RUNNER_ENVIRONMENT') != 'github-hosted'):
        raise SDKZipProbeError('hosted_only')
    try:
        destination = identity._prepare_report(report, sdk_home)
    except SDKZipProbeError:
        raise
    except (OSError, TypeError, ValueError):
        raise SDKZipProbeError('unsafe_path') from None
    evidence = {
        'schema': 1, 'status': 'failure', 'sourceRoot': SOURCE_ROOT,
        'publicStatus': 'not_inferred',
        'limits': {'fileBytes': MAX_FILE_BYTES, 'reportBytes': MAX_REPORT_BYTES,
                   'excerptLinesPerFile': MAX_EXCERPT_LINES, 'excerptBytesPerFile': MAX_EXCERPT_BYTES,
                   'matchesPerFile': MAX_MATCHES_PER_FILE, 'overloadsPerSymbol': MAX_OVERLOADS,
                   'signatureBytes': MAX_SIGNATURE_BYTES, 'documentLines': ports.MAX_DOCUMENT_LINES,
                   'annotationsPerMatch': ports.MAX_ANNOTATIONS_PER_MATCH},
        'metadata': None, 'declarations': [], 'limitations': list(_LIMITATIONS),
    }
    current = ''
    try:
        root = identity._absolute(sdk_home)
        identity._check_chain(root)
        if not root.is_dir():
            raise SDKZipProbeError('unsafe_path')
        current = METADATA_PATH
        raw = identity._read(root, current)
        evidence['metadata'] = identity._identity(current, raw)
        evidence['metadata']['apiVersion'] = identity._metadata(raw)
        current = SOURCE_ROOT
        identity._check_chain(root / current, relative=current)
        if not (root / current).is_dir():
            raise SDKZipProbeError('unsafe_path', current)
        for current in DECLARATION_PATHS:
            try:
                raw = identity._read(root, current)
            except SDKZipProbeError as error:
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
            observe = _zlib if current == ZLIB_PATH else _kit
            observe(identity._text(raw, current), record)
        evidence['status'] = 'success'
    except SDKZipProbeError as error:
        evidence['error'] = {'code': error.code, 'path': error.path, 'symbol': error.symbol}
        ports._publish(destination, evidence)
        raise
    except OSError:
        error = SDKZipProbeError('io_error', current)
        evidence['error'] = {'code': error.code, 'path': error.path, 'symbol': error.symbol}
        ports._publish(destination, evidence)
        raise error from None
    ports._publish(destination, evidence)
    return evidence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk-home', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    arguments = parser.parse_args(argv)
    try:
        collect(arguments.sdk_home, arguments.report)
    except SDKZipProbeError as error:
        print('SDK ZIP declaration evidence failed: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
