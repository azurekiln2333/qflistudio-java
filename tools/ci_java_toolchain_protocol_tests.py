#!/usr/bin/env python3
"""Hosted-only adversarial fixtures for the frozen Java toolchain request parser.

Contract: Next revision 1 amendment 3,
`2ceb001003b4185b01544242116bb7fb0d07e1e4`, design sections 6.1 and 6.3.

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

REQUEST_BYTES_LIMIT = 65536
DIAGNOSTIC_LIMIT = 4096

SESSION_ID = '0123456789abcdef0123456789abcdef'
MANIFEST_SHA = 'a' * 64
PACKAGE_NAME = 'com.azurekiln.qfli.java.toolchain'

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

    def invoke(self, payload, compiled_abi=DEFAULT_ABI):
        if isinstance(payload, str):
            payload = payload.encode('utf-8')
        command = [self.probe]
        if compiled_abi is not None:
            command += ['--compiled-abi', compiled_abi]
        return subprocess.run(command, input=payload, capture_output=True,
                              check=False, timeout=30)

    def reject(self, payload, compiled_abi=DEFAULT_ABI):
        """Pre-accept: empty stdout, one fixed bounded diagnostic, exit 2."""
        result = self.invoke(payload, compiled_abi)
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

    def semantic(self, payload, code='bad_request', compiled_abi=DEFAULT_ABI):
        """Post-accept: a real accepted line first, then one correlated error.

        The accepted line is asserted in full because the probe now emits it
        before `read_request_fields` runs. A bare `ACCEPT` would not prove the
        correlation event carried the echoed lease.
        """
        result = self.invoke(payload, compiled_abi)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, b'')
        lines = result.stdout.decode('utf-8').splitlines()
        self.assertEqual(len(lines), 2, lines)
        self.assertEqual(lines[0], expected_accepted_line(payload))
        self.assertEqual(lines[1], 'SEMANTIC ' + code, lines)
        return result

    def accept(self, payload, compiled_abi=DEFAULT_ABI):
        result = self.invoke(payload, compiled_abi)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b'')
        lines = result.stdout.decode('utf-8').splitlines()
        self.assertEqual(len(lines), 2, lines)
        self.assertEqual(lines[0], expected_accepted_line(payload))
        self.assertEqual(lines[1].split(' ')[0], 'FIELDS', lines)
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
