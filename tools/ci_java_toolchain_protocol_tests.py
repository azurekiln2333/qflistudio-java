#!/usr/bin/env python3
"""Hosted-only adversarial fixtures for the frozen Java toolchain request parser.

Contract: Next revision 1 amendment 5,
`67b384e0be946af43796852ceb920f15ee0b5c42`, design blob
`40c81bc0e2da3c9339ecaab8c0069627d92c637a`, sections 6.1 and 6.3.
A46 package vectors come from that revision's implement.md section 10.

Every verdict below comes from the compiled probe, which calls the real
`qfli::toolchain::parse_trusted_request` and `read_request_fields`. No JSON,
path, lease or integer grammar is reimplemented here: the fixtures are raw bytes
and their expectations come from the frozen design text, so a failure means the
driver parser disagreed with the contract.

Run on GitHub-hosted runners only. The test refuses to run anywhere else and it
compiles nothing; the workflow supplies a precompiled probe through
`QFLI_PROTOCOL_PROBE`.
"""

import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

REQUEST_BYTES_LIMIT = 65536
DIAGNOSTIC_LIMIT = 4096
ANDROID_TAG = '{http://schemas.android.com/apk/res/android}'

SESSION_ID = '0123456789abcdef0123456789abcdef'
MANIFEST_SHA = 'a' * 64
PACKAGE_NAME = 'com.azurekiln.qfli.java.toolchain'
# Repository root, resolved from this file, so no fixture needs a working
# directory or environment variable to locate committed source.
REPOSITORY_ROOT = Path(__file__).resolve().parent.parent

# Every fixture states its ABI, so verdicts do not depend on the runner
# architecture. The default-overload test below derives the compiled ABI
# independently instead of assuming one.
DEFAULT_ABI = 'x86_64'
ARCH_ABIS = {'x86_64': 'x86_64', 'amd64': 'x86_64',
             'aarch64': 'arm64-v8a', 'arm64': 'arm64-v8a'}

ABSENT = object()
RAW_PREFIX = '@@QFLI_RAW:'


def base_request():
    """One request that satisfies the full closed envelope and lease."""
    return {
        'protocol': 'qfli-toolchain/1',
        'sessionId': SESSION_ID,
        'action': 'compile',
        'language': 'java',
        'projectRoot': '/data/user/0/com.azurekiln.qflistudio/session/project',
        'entry': 'src/Main.java',
        'outputDir': '/data/user/0/com.azurekiln.qflistudio/session/output',
        'assetsRoot': '/data/app/com.azurekiln.qfli.java.toolchain/assets/qfli-toolchain',
        'stdinPresent': False,
        'argv': [],
        'lease': {
            'packageName': PACKAGE_NAME,
            'longVersionCode': '1',
            'abi': 'x86_64',
            'manifestSha256': MANIFEST_SHA,
        },
    }


def render(**overrides):
    """Serialize a request whose `timeoutMs` stays an exact source token.

    `timeoutMs` is always the string sentinel `"5000"` so a caller can replace
    the quoted span with any number lexeme inside `overrides.pop('raw')`. This
    keeps `1e3`, `1000.0` and `1000.5` byte-distinct, which the contract
    requires and which no JSON encoder can express.
    """
    raw = overrides.pop('raw', {})
    document = base_request()
    document['timeoutMs'] = RAW_PREFIX + 'timeoutMs'
    replacements = {'timeoutMs': '5000'}
    for key, value in overrides.items():
        if key == 'lease':
            if value is ABSENT:
                document.pop('lease', None)
            elif isinstance(value, dict):
                merged = dict(base_request()['lease'])
                for lease_key, lease_value in value.items():
                    if lease_value is ABSENT:
                        merged.pop(lease_key, None)
                    else:
                        merged[lease_key] = lease_value
                document['lease'] = merged
            else:
                document['lease'] = value
        elif value is ABSENT:
            document.pop(key, None)
        else:
            document[key] = value
    for key, fragment in raw.items():
        document[key] = RAW_PREFIX + key
        replacements[key] = fragment if isinstance(fragment, str) else json.dumps(fragment)
    text = json.dumps(document, ensure_ascii=False, separators=(',', ':'))
    for key, value in replacements.items():
        sentinel = json.dumps(RAW_PREFIX + key, ensure_ascii=False)
        text = text.replace(sentinel, value)
    return text


def render_package_fragment(fragment, **overrides):
    """Author one raw JSON lease packageName value without repairing it."""
    marker = RAW_PREFIX + 'lease.packageName'
    payload = render(lease={'packageName': marker}, **overrides)
    return payload.replace(json.dumps(marker), fragment, 1)


def expected_package_line(payload):
    """The opt-in probe line must preserve the fixture's decoded identity."""
    return 'PACKAGE ' + json.loads(payload)['lease']['packageName']


def expected_accepted_line(payload):
    """The accepted line a driver must emit for this request.

    Derived from the fixture's own trusted fields, so it asserts that the probe
    echoed exactly the correlation envelope it validated. It is not a copy of
    the header's internals: sessionId, longVersionCode and abi come from the
    document this test sent.
    """
    if isinstance(payload, bytes):
        payload = payload.decode('utf-8')
    document = json.loads(payload)
    return 'ACCEPT %s %s %s' % (document['sessionId'],
                                document['lease']['longVersionCode'],
                                document['lease']['abi'])


class ProtocolFixture(unittest.TestCase):
    probe = ''
    diagnostic = None

    @classmethod
    def setUpClass(cls):
        if os.environ.get('GITHUB_ACTIONS') != 'true':
            raise RuntimeError('Run protocol fixtures on GitHub Actions only')
        cls.probe = str(Path(os.environ['QFLI_PROTOCOL_PROBE']).resolve(strict=True))

    def invoke(self, payload, compiled_abi=DEFAULT_ABI, *, echo_package=False):
        if isinstance(payload, str):
            payload = payload.encode('utf-8')
        command = [self.probe]
        if compiled_abi is not None:
            command += ['--compiled-abi', compiled_abi]
        if echo_package:
            command.append('--echo-package')
        return subprocess.run(command, input=payload, capture_output=True,
                              check=False, timeout=30)

    def reject(self, payload, compiled_abi=DEFAULT_ABI, *, echo_package=False):
        """Pre-accept: empty stdout, one fixed bounded diagnostic, exit 2."""
        result = self.invoke(payload, compiled_abi, echo_package=echo_package)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, b'')
        diagnostic = result.stderr
        self.assertTrue(diagnostic.endswith(b'\n'), diagnostic)
        self.assertLessEqual(len(diagnostic), DIAGNOSTIC_LIMIT)
        self.assertTrue(diagnostic.decode('utf-8'))  # must be valid UTF-8
        # Fixed and caller-independent: identical bytes for every rejection.
        if ProtocolFixture.diagnostic is None:
            ProtocolFixture.diagnostic = diagnostic
        self.assertEqual(diagnostic, ProtocolFixture.diagnostic)
        # No caller-controlled value may appear in the diagnostic.
        self.assertNotIn(SESSION_ID.encode(), diagnostic)
        self.assertNotIn(PACKAGE_NAME.encode(), diagnostic)
        return diagnostic

    def semantic(self, payload, code='bad_request', compiled_abi=DEFAULT_ABI,
                 *, echo_package=False):
        """Post-accept: a real accepted line first, then one correlated error.

        The accepted line is asserted in full because the probe emits it
        before `read_request_fields` runs. The opt-in PACKAGE line observes
        the trusted decoded package without changing the original ACCEPT line.
        """
        result = self.invoke(payload, compiled_abi, echo_package=echo_package)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, b'')
        lines = result.stdout.decode('utf-8').splitlines()
        self.assertEqual(len(lines), 3 if echo_package else 2, lines)
        self.assertEqual(lines[0], expected_accepted_line(payload))
        if echo_package:
            self.assertEqual(lines[1], expected_package_line(payload))
            self.assertEqual(result.stdout, ('\n'.join(lines) + '\n').encode('utf-8'))
        self.assertEqual(lines[-1], 'SEMANTIC ' + code, lines)
        return result

    def accept(self, payload, compiled_abi=DEFAULT_ABI, *, echo_package=False):
        result = self.invoke(payload, compiled_abi, echo_package=echo_package)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b'')
        lines = result.stdout.decode('utf-8').splitlines()
        self.assertEqual(len(lines), 3 if echo_package else 2, lines)
        self.assertEqual(lines[0], expected_accepted_line(payload))
        if echo_package:
            self.assertEqual(lines[1], expected_package_line(payload))
            self.assertEqual(result.stdout, ('\n'.join(lines) + '\n').encode('utf-8'))
        self.assertEqual(lines[-1].split(' ')[0], 'FIELDS', lines)
        return lines


class PreAcceptRejectionTests(ProtocolFixture):
    """Untrusted correlation: no stdout, no sessionId, no side effect."""

    def test_baseline_request_is_accepted(self):
        self.accept(render())

    def test_default_overload_uses_the_compiled_abi(self):
        # No --compiled-abi: the probe must fall back to the architecture it was
        # built for. The expected value comes from platform.machine(), so this
        # is an independent check and not a copy of the header's mapping.
        expected = ARCH_ABIS.get(platform.machine().lower())
        if expected is None:
            self.skipTest('No revision-1 ABI for ' + platform.machine())
        self.accept(render(lease={'abi': expected}), compiled_abi=None)
        other = 'arm64-v8a' if expected == 'x86_64' else 'x86_64'
        self.reject(render(lease={'abi': other}), compiled_abi=None)

    def test_invalid_json_syntax(self):
        for body in ('', '   ', '{', '[]', '"text"', '42', 'null', 'true',
                     '{"protocol":"qfli-toolchain/1",}',
                     '{"protocol":"qfli-toolchain/1"} trailing',
                     '{"a":1}{"b":2}', "{'protocol':'qfli-toolchain/1'}",
                     '{"protocol":qfli-toolchain/1}',
                     '{"protocol":"qfli-toolchain/1","sessionId":}',
                     '{"protocol":"qfli-toolchain/1" "sessionId":"%s"}' % SESSION_ID):
            with self.subTest(body=body):
                self.reject(body)

    def test_malformed_number_tokens(self):
        for token in ('NaN', 'Infinity', '-Infinity', '+1', '.5', '1.',
                      '01', '1e', '1e+', '--1', '0x10', '00', '- 1'):
            with self.subTest(token=token):
                self.reject(render(raw={'timeoutMs': token}))

    def test_invalid_utf8_bytes(self):
        for payload in (b'{"protocol":"\xff"}',
                        b'{"protocol":"\xc0\xaf"}',
                        b'{"protocol":"\xed\xa0\x80"}',
                        b'{"entry":"a\xf5b"}',
                        b'\xef\xbb\xbf{"protocol":"qfli-toolchain/1"}'):
            with self.subTest(payload=payload):
                self.reject(payload)

    def test_unpaired_surrogate_escapes(self):
        for fragment in ('"a\\ud800b"', '"a\\udc00b"', '"a\\ud800\\u0041b"',
                         '"\\udfff"'):
            with self.subTest(fragment=fragment):
                self.reject(render(raw={'entry': fragment}))

    def test_decoded_duplicate_keys_at_any_depth(self):
        # Byte-identical spelling and an escaped spelling that decodes to the
        # same key are both duplicates: detection is on decoded keys.
        for body in ('{"protocol":"qfli-toolchain/1","protocol":"qfli-toolchain/1"}',
                     '{"protocol":"qfli-toolchain/1","\\u0070rotocol":"qfli-toolchain/1"}',
                     '{"protocol":"qfli-toolchain/1","protoc\\u006fl":"qfli-toolchain/1"}'):
            with self.subTest(body=body):
                self.reject(body)
        duplicate_lease = render().replace(
            '"manifestSha256":"%s"' % MANIFEST_SHA,
            '"manifestSha256":"%s","manifestSha256":"%s"'
            % (MANIFEST_SHA, MANIFEST_SHA))
        self.assertNotEqual(duplicate_lease, render())
        self.reject(duplicate_lease)
        self.reject(render(raw={'options': '{"mode":"statement","mode":"script"}'}))

    def test_unknown_envelope_key(self):
        for key, value in (('stdinBytes', 4096), ('purpose', 'execute'),
                           ('generation', 1), ('sessionToken', 'b' * 64),
                           ('timeout', 5000), ('Lease', {}),
                           ('expectedReceiverBundle', PACKAGE_NAME)):
            with self.subTest(key=key):
                self.reject(render(**{key: value}))

    def test_unknown_lease_key(self):
        for key, value in (('versionCode', '1'), ('package', PACKAGE_NAME),
                           ('sessionId', SESSION_ID), ('longVersionCodex', '1')):
            with self.subTest(key=key):
                self.reject(render(lease={key: value}))

    def test_protocol_is_exact(self):
        for value in ('qfli-toolchain/2', 'QFLI-toolchain/1', 'qfli-toolchain/1 ',
                      ' qfli-toolchain/1', '', 'qfli-interop/1', 1, None, ABSENT):
            with self.subTest(value=value):
                self.reject(render(protocol=value))

    def test_session_id_is_canonical_lower_hex32(self):
        for value in ('', SESSION_ID.upper(), SESSION_ID[:-1],
                      SESSION_ID + '0', SESSION_ID.replace('0', 'g'),
                      SESSION_ID[:-1] + '-', ' ' + SESSION_ID[1:],
                      268435455, None, ABSENT):
            with self.subTest(value=value):
                self.reject(render(sessionId=value))

    def test_lease_shape_is_closed_and_typed(self):
        self.reject(render(lease=ABSENT))
        self.reject(render(lease='x86_64'))
        self.reject(render(lease=[]))
        self.reject(render(lease=None))
        for key in ('packageName', 'longVersionCode', 'abi', 'manifestSha256'):
            with self.subTest(key=key):
                self.reject(render(lease={key: ABSENT}))

    def test_long_version_code_grammar(self):
        for value in ('1', '2', '9007199254740991', '9223372036854775807'):
            with self.subTest(value=value):
                self.accept(render(lease={'longVersionCode': value}))
        for value in ('9223372036854775808',    # int64 overflow
                      '18446744073709551616',    # uint64 overflow
                      '99999999999999999999',    # 20 digits
                      '0', '00', '01', '007',    # zero and leading zero
                      '-1', '+1', ' 1', '1 ', '1.0', '1e3', '0x1', '',
                      '92233720368547758070', None, 1):
            with self.subTest(value=value):
                self.reject(render(lease={'longVersionCode': value}))

    def test_abi_is_revision_one_member(self):
        for value in ('armeabi-v7a', 'arm64', 'x86', 'X86_64', '',
                      'x86_64 ', 64, None, ABSENT):
            with self.subTest(value=value):
                self.reject(render(lease={'abi': value}))

    def test_lease_abi_must_equal_compiled_driver_abi(self):
        # Amendment 3: the other revision-1 ABI is a valid ABI and still an
        # invalid lease for this driver binary, so it fails before correlation.
        self.reject(render(lease={'abi': 'arm64-v8a'}), compiled_abi='x86_64')
        self.reject(render(lease={'abi': 'x86_64'}), compiled_abi='arm64-v8a')
        self.accept(render(lease={'abi': 'x86_64'}), compiled_abi='x86_64')
        self.accept(render(lease={'abi': 'arm64-v8a'}), compiled_abi='arm64-v8a')
        # A host that is not a revision-1 ABI cannot accept any lease.
        self.reject(render(), compiled_abi='armeabi-v7a')

    def test_package_name_grammar(self):
        for value in ('java', 'com', '.com.example', 'com.', 'com..example',
                      'com.1example', 'com.exa-mple', '', 'com.example.',
                      'a' * 256, None, ABSENT):
            with self.subTest(value=value):
                self.reject(render(lease={'packageName': value}))

    def test_manifest_sha256_is_lower_hex64(self):
        for value in ('a' * 63, 'a' * 65, 'A' * 64, 'g' * 64, '', None, ABSENT):
            with self.subTest(value=value):
                self.reject(render(lease={'manifestSha256': value}))

    def test_request_byte_ceiling(self):
        document = render()
        padded = document + ' ' * (REQUEST_BYTES_LIMIT - len(document))
        self.assertEqual(len(padded.encode()), REQUEST_BYTES_LIMIT)
        self.accept(padded)
        self.reject(padded + ' ')
        # The ceiling is bytes, so a shorter document using multi-byte UTF-8 must
        # be measured in encoded length rather than character count.
        wide = render(entry='\u00e9' * 120)
        wide_padded = wide + ' ' * (REQUEST_BYTES_LIMIT - len(wide.encode()))
        self.assertEqual(len(wide_padded.encode()), REQUEST_BYTES_LIMIT)
        self.accept(wide_padded)
        self.reject(wide_padded + ' ')

    def test_oversize_document_is_rejected_before_allocation(self):
        self.reject(render(argv=['a' * 4096] * 17))


class AmendmentFivePackageNameTests(ProtocolFixture):
    """Independent A46 vectors; catalog/installed identity belongs to Next.

    These fixtures exercise the native portable grammar and trusted decoded
    echo only. They neither install boundary-name APKs nor simulate host/Core
    expected-lease correlation, discovery, catalog or release-record checks.
    """

    def accept_package(self, payload, expected):
        lines = self.accept(payload, echo_package=True)
        # Use the authored vector, not only a value re-decoded from the request.
        self.assertEqual(lines[1], 'PACKAGE ' + expected)
        return lines

    def test_a46_minimum_case_digits_underscores_and_keyword(self):
        for value in ('a.b', 'A.B0_', 'com.Example_tool.V2', 'a.class',
                      'a.b.c', 'a.B_', 'a.b0_'):
            with self.subTest(value=value):
                self.accept_package(render(lease={'packageName': value}), value)

    def test_a46_ascii_letter_leads_and_continuations(self):
        for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz':
            value = letter + '0_.' + letter + '9_'
            with self.subTest(value=value):
                self.accept_package(render(lease={'packageName': value}), value)
        for character in '0123456789_':
            for value in ('a' + character + '.b', 'a.b' + character):
                with self.subTest(value=value):
                    self.accept_package(render(lease={'packageName': value}), value)

    def test_a46_all_eleven_frozen_extension_ids_pass_portable_syntax(self):
        # Exact section-2 fixture data, not a driver catalog or an allowlist.
        for value in (
            'com.azurekiln.qfli.cpp.toolchain',
            'com.azurekiln.qfli.dart.toolchain',
            'com.azurekiln.qfli.go.toolchain',
            'com.azurekiln.qfli.java.toolchain',
            'com.azurekiln.qfli.json.toolchain',
            'com.azurekiln.qfli.script.toolchain',
            'com.azurekiln.qfli.note.toolchain',
            'com.azurekiln.qfli.pyflow.toolchain',
            'com.azurekiln.qfli.rust.toolchain',
            'com.azurekiln.qfli.sql.toolchain',
            'com.azurekiln.qfli.web.toolchain',
        ):
            with self.subTest(value=value):
                self.accept_package(render(lease={'packageName': value}), value)

    def test_a46_decoded_boundaries_have_no_segment_or_200_byte_cap(self):
        for length, value in (
            (3, 'a.b'), (201, 'a.' + 'a' * 199),
            (222, 'a.' + 'a' * 220), (223, 'a.' + 'a' * 221),
            (223, 'a' * 221 + '.b'),
        ):
            with self.subTest(length=length, value=value):
                self.assertEqual(len(value.encode('utf-8')), length)
                self.accept_package(render(lease={'packageName': value}), value)

    def test_a46_224_and_256_bytes_reject_without_echo_or_truncation(self):
        for length, value in ((224, 'a.' + 'a' * 222),
                              (256, 'a.' + 'a' * 254)):
            with self.subTest(length=length):
                self.assertEqual(len(value.encode('utf-8')), length)
                self.reject(render(lease={'packageName': value}), echo_package=True)

    def test_a46_literal_and_escape_spellings_echo_the_same_decoded_name(self):
        baseline = self.accept_package(render(lease={'packageName': 'a.b'}), 'a.b')
        for fragment in ('"a.b"', r'"\u0061\u002eb"',
                         r'"a\u002eb"', r'"\u0061.\u0062"'):
            with self.subTest(fragment=fragment):
                payload = render_package_fragment(fragment)
                self.assertIn('"packageName":' + fragment, payload)
                self.assertEqual(self.accept_package(payload, 'a.b'), baseline)
        for key in (r'"\u0070ackageName"', r'"package\u004eame"'):
            payload = render(lease={'packageName': 'a.b'}).replace(
                '"packageName"', key, 1)
            with self.subTest(key=key):
                self.assertEqual(self.accept_package(payload, 'a.b'), baseline)

    def test_a46_unicode_escape_spelling_counts_decoded_boundary_bytes(self):
        for length, accepted in ((222, True), (223, True),
                                 (224, False), (256, False)):
            value = 'a.' + 'a' * (length - 2)
            fragment = '"' + ''.join('\\u%04x' % ord(c) for c in value) + '"'
            with self.subTest(length=length):
                self.assertEqual(len(value.encode('utf-8')), length)
                self.assertEqual(len(fragment), 6 * length + 2)
                payload = render_package_fragment(fragment)
                self.assertIn('"packageName":' + fragment, payload)
                if accepted:
                    self.accept_package(payload, value)
                else:
                    self.reject(payload, echo_package=True)

    def test_a46_missing_segments_and_platform_special_case_reject(self):
        for value in ('', 'a', 'ab', 'android', '.a', 'a.', 'a..b', '.', '..',
                      'a.b.', '.a.b', 'a...b'):
            with self.subTest(value=value):
                self.reject(render(lease={'packageName': value}), echo_package=True)

    def test_a46_every_segment_requires_an_ascii_letter_start(self):
        for value in ('1a.b', '_a.b', 'a.1b', 'a._b', 'a.$b',
                      'a.b.1c', 'a.b._c'):
            with self.subTest(value=value):
                self.reject(render(lease={'packageName': value}), echo_package=True)

    def test_a46_punctuation_and_percent_spelling_remain_invalid(self):
        for character in (
            '!', '"', '#', '$', '%', '&', "'", '(', ')', '*', '+', ',', '-',
            '/', ':', ';', '<', '=', '>', '?', '@', '[', '\\', ']', '^',
            '`', '{', '|', '}', '~',
        ):
            value = 'a.b' + character + 'c'
            with self.subTest(value=value):
                self.reject(render(lease={'packageName': value}), echo_package=True)
        for value in ('a.b-c', 'a.b+c', 'a/b', 'a\\b', 'a:b', 'a."b',
                      'a%2eb', 'a.%62', 'a.b%00', 'a.b/toolchain'):
            with self.subTest(value=value):
                self.reject(render(lease={'packageName': value}), echo_package=True)

    def test_a46_space_controls_and_del_reject_at_every_position(self):
        for character in [' '] + [chr(value) for value in range(32)] + ['\x7f']:
            for value in (character + 'a.b', 'a.' + character + 'b',
                          'a.b' + character):
                with self.subTest(value=value):
                    self.reject(render(lease={'packageName': value}), echo_package=True)
        for value in ('\r\na.b', 'a.\r\nb', 'a.b\r\n'):
            with self.subTest(value=value):
                self.reject(render(lease={'packageName': value}), echo_package=True)

    def test_a46_json_escaped_controls_and_punctuation_cannot_bypass_syntax(self):
        for fragment in (
            r'"a.b\u0000"', r'"\u0020a.b"', r'"a.\u0020b"', r'"a.b\u0020"',
            r'"a.\tb"', r'"a.b\r"', r'"a.b\n"', r'"a.b\r\n"',
            r'"a.b\u007f"', r'"a.b\/c"', r'"a.b\u002fc"',
            r'"a.b\\c"', r'"a.b\u005cc"', r'"a.b\"c"', r'"a.b\u0022c"',
        ):
            with self.subTest(fragment=fragment):
                self.reject(render_package_fragment(fragment), echo_package=True)

    def test_a46_non_ascii_literal_and_escape_spellings_reject(self):
        for value in ('\u00e9.b', 'a.\u4e2d', '\uff41.b', 'a.\uff22', 'a\uff0eb',
                      'a.b\u0080', 'a.b\u2028', 'a.b\u2029', 'a.\U0001f600',
                      'a.e\u0301', 'a.b\u00a0', 'a.b\ufeff'):
            for ensure_ascii in (False, True):
                with self.subTest(value=value, ensure_ascii=ensure_ascii):
                    fragment = json.dumps(value, ensure_ascii=ensure_ascii)
                    self.reject(render_package_fragment(fragment), echo_package=True)

    def test_a46_wrong_types_and_missing_package_reject_before_accept(self):
        for value in (None, 0, 123, 1.0, True, False, [], ['a.b'], {},
                      {'packageName': 'a.b'}, ABSENT):
            with self.subTest(value=value):
                self.reject(render(lease={'packageName': value}), echo_package=True)
        for fragment in ('1e3', '1000.0'):
            with self.subTest(fragment=fragment):
                self.reject(render_package_fragment(fragment), echo_package=True)

    def test_a46_decoded_duplicate_package_keys_reject_even_when_values_agree(self):
        baseline = render(lease={'packageName': 'a.b'})
        member = '"packageName":"a.b"'
        for key in ('"packageName"', r'"\u0070ackageName"', r'"package\u004eame"'):
            for value in ('a.b', 'a.B'):
                duplicate = member + ',' + key + ':' + json.dumps(value)
                payload = baseline.replace(member, duplicate, 1)
                with self.subTest(key=key, value=value):
                    self.assertNotEqual(payload, baseline)
                    self.reject(payload, echo_package=True)

    def test_a46_case_variants_are_distinct_and_unmodified(self):
        upper = self.accept_package(render(lease={'packageName': 'a.B'}), 'a.B')
        lower = self.accept_package(render(lease={'packageName': 'a.b'}), 'a.b')
        self.assertNotEqual(upper[1], lower[1])

    def test_a46_valid_other_package_is_echoed_without_driver_allowlist(self):
        # The envelope remains Java. Catalog membership and expected installed
        # identity are host checks, not a portable request-parser policy.
        for value in ('org.example.Unlisted_driver',
                      'com.azurekiln.qfli.sql.toolchain'):
            with self.subTest(value=value):
                self.assertNotEqual(value, PACKAGE_NAME)
                self.accept_package(render(lease={'packageName': value}), value)

    def test_a46_semantic_failures_follow_exact_package_echo(self):
        boundary = 'a.' + 'a' * 221
        escaped_boundary = '"' + ''.join('\\u%04x' % ord(c) for c in boundary) + '"'
        for value, fragment in (
            ('a.b', None), ('com.azurekiln.qfli.sql.toolchain', None),
            ('a.' + 'a' * 220, None), (boundary, None),
            (boundary, escaped_boundary),
        ):
            for overrides, code in (
                ({'action': ABSENT}, 'bad_request'),
                ({'action': 'query'}, 'unsupported_action'),
                ({'language': 'sql'}, 'unsupported_language'),
                ({'entry': '../Main.java'}, 'bad_request'),
                ({'raw': {'timeoutMs': '1000.0'}}, 'bad_request'),
            ):
                with self.subTest(value=value, fragment=fragment, overrides=overrides):
                    if fragment is None:
                        payload = render(lease={'packageName': value}, **overrides)
                    else:
                        payload = render_package_fragment(fragment, **overrides)
                    result = self.semantic(payload, code, echo_package=True)
                    expected = (expected_accepted_line(payload) + '\nPACKAGE ' +
                                value + '\nSEMANTIC ' + code + '\n')
                    self.assertEqual(result.stdout, expected.encode('utf-8'))

    def test_a46_malformed_package_precedes_semantic_validation(self):
        for value in ('a.b\n', 'a.' + 'a' * 222):
            with self.subTest(value=value):
                self.reject(render(action=ABSENT, lease={'packageName': value}),
                            echo_package=True)

    def test_a46_package_echo_is_opt_in_and_preserves_original_lines(self):
        payload = render(lease={'packageName': 'A.B0_'})
        original = self.accept(payload)
        echoed = self.accept_package(payload, 'A.B0_')
        self.assertEqual(echoed, [original[0], 'PACKAGE A.B0_', original[1]])
        original_error = self.semantic(render(action='query'), code='unsupported_action')
        echoed_error = self.semantic(render(action='query'), code='unsupported_action',
                                     echo_package=True)
        self.assertEqual(echoed_error.stdout, original_error.stdout.replace(
            b'\nSEMANTIC ', b'\nPACKAGE ' + PACKAGE_NAME.encode() + b'\nSEMANTIC ', 1))


class SemanticErrorTests(ProtocolFixture):
    """Trusted envelope and lease, then a correlated failure."""

    def test_missing_or_wrong_type_semantic_fields(self):
        for field in ('action', 'language', 'projectRoot', 'entry', 'outputDir',
                      'assetsRoot', 'timeoutMs', 'stdinPresent', 'argv'):
            with self.subTest(field=field):
                self.semantic(render(**{field: ABSENT}))
        for field in ('action', 'language'):
            self.semantic(render(**{field: 1}))
        self.semantic(render(argv={}))
        self.semantic(render(outputDir=[]))
        self.semantic(render(projectRoot=True))

    def test_timeout_fraction_and_exponent_tokens_are_semantic(self):
        # Valid JSON number tokens reach the semantic layer unchanged; authority
        # is the lexical token, never a rounded double.
        for token in ('1000.5', '1000.0', '1e3', '1E3', '1e+3', '1e-3',
                      '120000.0', '12e4'):
            with self.subTest(token=token):
                self.semantic(render(raw={'timeoutMs': token}), 'bad_request')

    def test_timeout_range(self):
        for token in ('999', '0', '-1', '120001', '999999999',
                      '9999999999999999999', '-0'):
            with self.subTest(token=token):
                self.semantic(render(raw={'timeoutMs': token}), 'bad_request')
        for token in ('1000', '120000', '5000'):
            with self.subTest(token=token):
                self.accept(render(raw={'timeoutMs': token}))

    def test_action_and_language_enums(self):
        for value in ('analyze', 'validate', 'format', 'query', 'preview'):
            with self.subTest(value=value):
                self.semantic(render(action=value), 'unsupported_action')
        for value in ('build', 'Compile', '', 'run '):
            with self.subTest(value=value):
                self.semantic(render(action=value), 'bad_request')
        for value in ('kotlin', 'Java', ''):
            with self.subTest(value=value):
                self.semantic(render(language=value), 'unsupported_language')
        for value in ('compile', 'run'):
            with self.subTest(value=value):
                self.accept(render(action=value))

    def test_stdin_present_is_a_json_boolean(self):
        for value in ('true', 'false', 1, 0, None, [], {}):
            with self.subTest(value=value):
                self.semantic(render(stdinPresent=value), 'bad_request')
        self.accept(render(stdinPresent=True))
        self.accept(render(stdinPresent=False))

    def test_escaped_nul_in_entry_is_semantic(self):
        # Amendment 3: valid JSON escaped U+0000 survives syntax parsing and is a
        # correlated path fault, not a pre-accept rejection.
        for fragment in ('"src/\\u0000Main.java"', '"\\u0000"',
                         '"src/Main\\u0000.java"', '"Main.java\\u0000"'):
            with self.subTest(fragment=fragment):
                self.semantic(render(raw={'entry': fragment}), 'bad_request')

    def test_raw_control_byte_in_string_is_pre_accept(self):
        # The contrast to the escaped NUL: a literal control byte is bad JSON.
        self.reject(b'{"protocol":"qfli-toolchain/1","sessionId":"%s",'
                    b'"entry":"src/\x00Main.java"}'
                    % SESSION_ID.encode())

    def test_escaped_nul_in_argv_is_semantic(self):
        self.semantic(render(raw={'argv': '["\\u0000"]'}), 'bad_request')
        self.semantic(render(raw={'argv': '["ok","a\\u0000b"]'}), 'bad_request')
        self.accept(render(argv=['ok', 'a b']))

    def test_entry_is_a_canonical_relative_path(self):
        for value in ('', '/src/Main.java', 'C:/src/Main.java',
                      'C:src/Main.java', 'src\\Main.java', 'src/Main.java/',
                      './src/Main.java', '../Main.java', 'src/./Main.java',
                      'src/../Main.java', 'src//Main.java', '/',
                      'src/Main:java', 'src/\tMain.java', 'src/\u007fMain.java',
                      'src/\u0001Main.java', 'src/Main.java\u0000'):
            with self.subTest(value=value):
                self.semantic(render(entry=value), 'bad_request')
        for value in ('Main.java', 'src/Main.java', 'a/b/c/Main.java',
                      'src/\u4f60\u597d.java', 'src/\u00e9.java'):
            with self.subTest(value=value):
                self.accept(render(entry=value))

    def test_entry_byte_ceiling_is_240_utf8_bytes(self):
        self.accept(render(entry='a' * 240))
        self.semantic(render(entry='a' * 241), 'bad_request')
        # Two-byte characters prove the budget counts bytes, not characters.
        self.accept(render(entry='\u00e9' * 120))
        self.semantic(render(entry='\u00e9' * 121), 'bad_request')
        # Four-byte characters keep counting bytes: 60 is exactly 240, 61 is 244.
        self.accept(render(entry='\U0001F600' * 60))
        self.semantic(render(entry='\U0001F600' * 61), 'bad_request')

    def test_entry_component_ceiling_is_64(self):
        # Both paths are exactly 240 bytes, so only the component count differs.
        path_64 = '/'.join(['aab'] * 49 + ['ab'] * 15)
        path_65 = '/'.join(['aab'] * 46 + ['ab'] * 19)
        self.assertEqual(len(path_64), 240)
        self.assertEqual(len(path_65), 240)
        self.assertEqual(len(path_64.split('/')), 64)
        self.assertEqual(len(path_65.split('/')), 65)
        self.accept(render(entry=path_64))
        self.semantic(render(entry=path_65), 'bad_request')

    def test_absolute_roots_are_canonical(self):
        for field in ('projectRoot', 'outputDir', 'assetsRoot'):
            for value in ('relative/path', '', '/', '/a/../b', '/a//b',
                          '/a/b/', 'C:/a', '/a\\b', '/a:b'):
                with self.subTest(field=field, value=value):
                    self.semantic(render(**{field: value}), 'bad_request')

    def test_escaped_nul_in_absolute_roots_is_semantic(self):
        # projectRoot has its own NUL branch ahead of the canonical-path check
        # (`request.hpp`: `find('\0')` then `is_canonical_absolute_path`), so a
        # NUL there is a distinct semantic fault. outputDir and assetsRoot have
        # no separate branch and reach the shared forbidden-byte rule. Both are
        # correlated bad_request after accepted, never a pre-accept rejection.
        for field in ('projectRoot', 'outputDir', 'assetsRoot'):
            for value in ('"/data/\\u0000project"', '"/\\u0000"',
                          '"/data/project\\u0000"', '"/\\u0000data/project"'):
                with self.subTest(field=field, value=value):
                    self.semantic(render(raw={field: value}), 'bad_request')
        # The same escape spelled by JSON escapes and by a surrogate-free literal
        # stays semantic; only the raw control byte is bad JSON.
        self.semantic(render(raw={'projectRoot': '"/data/\\u0000"'}), 'bad_request')

    def test_escaped_nul_in_absolute_roots_stays_distinct_from_path_rules(self):
        # A NUL-bearing absolute root must keep the NUL fault even when the rest
        # of the path is otherwise valid, so the two rules cannot stand in for
        # each other. A plain violation of a different rule stays that rule.
        self.semantic(render(raw={'projectRoot': '"/data/project\\u0000/src"'}), 'bad_request')
        self.semantic(render(projectRoot='/data/../project'), 'bad_request')
        self.semantic(render(raw={'projectRoot': '"/data/..\\u0000"'}), 'bad_request')
        # An accepted absolute root proves the NUL case above is the only fault.
        self.accept(render())

    def test_argv_shape_rules(self):
        self.semantic(render(argv=[1]), 'bad_request')
        self.semantic(render(argv=['ok', None]), 'bad_request')
        self.semantic(render(argv=[[]]), 'bad_request')
        self.semantic(render(argv='x'), 'bad_request')

    def test_argv_budget_codes(self):
        # Count, per-item and aggregate ceilings are budget faults, so they use
        # payload_too_large; amendment 3 keeps only NUL as bad_request.
        self.semantic(render(argv=['a'] * 65), 'payload_too_large')
        self.semantic(render(argv=['a' * 4097]), 'payload_too_large')
        self.semantic(render(argv=['a' * 4096, 'b' * 4096, 'c' * 4096,
                                   'd' * 4096, 'e']), 'payload_too_large')
        self.accept(render(argv=['a'] * 64))
        self.accept(render(argv=['a' * 4096]))
        self.accept(render(argv=['a' * 4096] * 4))

    def test_unknown_option_keys_are_semantic(self):
        self.semantic(render(options={'mode': 'statement'}), 'bad_request')
        self.semantic(render(options={'anything': 1}), 'bad_request')
        self.semantic(render(options=[]), 'bad_request')
        self.semantic(render(options='x'), 'bad_request')
        self.accept(render(options={}))


class AcceptedRequestTests(ProtocolFixture):
    """The correlated accept path itself."""

    def test_accepted_echoes_the_trusted_lease(self):
        request = render(lease={'longVersionCode': '9223372036854775807'})
        self.assertEqual(expected_accepted_line(request).split(' ')[2],
                         '9223372036854775807')
        lines = self.accept(request)
        echoed = lines[0].split(' ')
        self.assertEqual(echoed[1], SESSION_ID)
        self.assertEqual(echoed[2], '9223372036854775807')
        self.assertEqual(echoed[3], 'x86_64')

    def test_accepted_lease_names_the_permission_free_extension_manifest(self):
        # The trusted lease the driver accepts carries the installed extension
        # identity. It is compared with the committed manifest and its Gradle
        # identity, so a renamed or component-bearing package input cannot
        # coexist with an accepted lease. No SDK tool or Gradle build runs.
        lease = base_request()['lease']
        self.assertEqual(lease['packageName'], PACKAGE_NAME)
        self.assertEqual(lease['abi'], 'x86_64')
        self.assertEqual(lease['longVersionCode'], '1')
        self.assertRegex(lease['manifestSha256'], r'^[0-9a-f]{64}$')
        manifest = (REPOSITORY_ROOT / 'android/toolchain/src/main/AndroidManifest.xml')
        root = ET.parse(manifest).getroot()
        self.assertEqual(root.tag, 'manifest')
        self.assertEqual(list(root.attrib), [])
        self.assertEqual([child.tag for child in root], ['application'])
        application = root[0]
        self.assertEqual(application.attrib[ANDROID_TAG + 'hasCode'], 'false')
        self.assertEqual(set(application.attrib), {ANDROID_TAG + 'hasCode',
                                                  ANDROID_TAG + 'extractNativeLibs'})
        for child in application:
            self.assertEqual(child.tag, 'meta-data')
            self.assertTrue(child.attrib[ANDROID_TAG + 'name']
                            .startswith('com.azurekiln.qfli.toolchain.'))
        gradle = (REPOSITORY_ROOT / 'android/toolchain/build.gradle.kts').read_text(
            encoding='utf-8')
        self.assertEqual(gradle.count('applicationId = "%s"' % PACKAGE_NAME), 1)
        self.assertEqual(gradle.count('versionCode = 1'), 1)

    def test_fields_are_reported_after_correlation(self):
        lines = self.accept(render(action='run', raw={'timeoutMs': '120000'},
                                   stdinPresent=True, argv=['a', 'b']))
        self.assertEqual(lines[1], 'FIELDS run 120000 true 2')

    def test_optional_options_may_be_absent(self):
        lines = self.accept(render())
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[1], 'FIELDS compile 5000 false 0')

    def test_accept_is_deterministic(self):
        payload = render()
        self.assertEqual(self.accept(payload), self.accept(payload))

    def test_rejection_precedes_any_field_validation(self):
        # A bad lease plus a missing action still reports untrusted correlation,
        # never a semantic field fault.
        self.reject(render(action=ABSENT, lease={'longVersionCode': '0'}))


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        sys.exit('Run protocol fixtures on GitHub Actions only')
    unittest.main()
