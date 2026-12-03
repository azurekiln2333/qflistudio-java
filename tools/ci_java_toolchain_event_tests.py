#!/usr/bin/env python3
"""Hosted-only black-box tests for the Java toolchain JSONL event writer.

The compiled C++ probe is supplied by GitHub Actions through QFLI_EVENT_PROBE.
These tests independently decode its frames with Python's incremental UTF-8
replacement decoder; they do not duplicate the writer or JSON serializer.
"""

import codecs
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SESSION_ID = '0123456789abcdef0123456789abcdef'
LEASE = {
    'packageName': 'com.azurekiln.qfli.java.toolchain',
    'longVersionCode': '1',
    'abi': 'x86_64',
    'manifestSha256': 'a' * 64,
}
RETAINED_LIMIT = 131072
FRAME_LIMIT = 65536


class EventWriterBlackBoxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get('GITHUB_ACTIONS') != 'true':
            raise RuntimeError('Run event writer tests on GitHub Actions only')
        probe = os.environ.get('QFLI_EVENT_PROBE')
        if not probe:
            raise RuntimeError('QFLI_EVENT_PROBE must name the hosted probe')
        cls.probe = str(Path(probe).resolve(strict=True))

    def invoke(self, payload=b'', *args):
        return subprocess.run(
            [self.probe, *args], input=payload, capture_output=True, check=False,
            timeout=30,
        )

    def frames(self, result, expected_code=0):
        self.assertEqual(result.returncode, expected_code, result.stderr)
        self.assertEqual(result.stderr, b'')
        self.assertLessEqual(len(result.stdout), 1048576)
        lines = result.stdout.splitlines(keepends=True)
        self.assertTrue(lines)
        self.assertTrue(all(line.endswith(b'\n') for line in lines))
        self.assertTrue(all(len(line) <= FRAME_LIMIT for line in lines))
        events = [json.loads(line[:-1].decode('utf-8', errors='strict')) for line in lines]
        self.assertLessEqual(len(events), 8192)
        self.assertEqual([event['seq'] for event in events], list(range(1, len(events) + 1)))
        for event in events:
            self.assertEqual(event['protocol'], 'qfli-toolchain/1')
            self.assertEqual(event['sessionId'], SESSION_ID)
        self.assertEqual(events[0]['event'], 'accepted')
        self.assertEqual(events[0]['lease'], LEASE)
        self.assertIn(events[-1]['event'], ('done', 'error'))
        return events

    @staticmethod
    def decoded_text(events, name):
        decoder = codecs.getincrementaldecoder('utf-8')('replace')
        pieces = []
        for event in events:
            if event['event'] == name:
                pieces.append(decoder.decode(event['text'].encode('utf-8'), final=False))
        pieces.append(decoder.decode(b'', final=True))
        return ''.join(pieces)

    def test_accepted_first_sequence_and_empty_completion(self):
        events = self.frames(self.invoke())
        self.assertEqual(events[0]['event'], 'accepted')
        self.assertEqual(events[1], {
            'protocol': 'qfli-toolchain/1', 'sessionId': SESSION_ID,
            'seq': 2, 'event': 'done', 'exitCode': 0, 'outputTruncated': False,
        })

    def test_split_utf8_and_decoded_chunks_are_bounded(self):
        text = ('A' * 4095) + '☃' + '😀' + ('Z' * 9000)
        payload = text.encode('utf-8')
        events = self.frames(self.invoke(payload, '--chunk', '1'))
        output = [event for event in events if event['event'] == 'stdout']
        self.assertGreater(len(output), 2)
        self.assertTrue(all(len(event['text'].encode('utf-8')) <= 4096 for event in output))
        self.assertEqual(self.decoded_text(events, 'stdout'), text)
        self.assertFalse(events[-1]['outputTruncated'])

    def test_invalid_utf8_matches_python_incremental_replacement(self):
        payload = b'prefix\xf0\x9f\x92middle\xe2\x28\xa1tail\xed\xa0\x80'
        decoder = codecs.getincrementaldecoder('utf-8')('replace')
        expected = decoder.decode(payload[:7], final=False)
        expected += decoder.decode(payload[7:], final=True)
        events = self.frames(self.invoke(payload, '--chunk', '2'))
        self.assertEqual(self.decoded_text(events, 'stdout'), expected)

    def test_nul_quotes_controls_and_stderr_stream(self):
        payload = b'zero\x00 quote" slash\\ tab\t cr\r lf\n end'
        events = self.frames(self.invoke(payload, '--stream', 'stderr', '--chunk', '3'))
        self.assertEqual(self.decoded_text(events, 'stderr'), payload.decode('utf-8'))
        self.assertEqual(self.decoded_text(events, 'stdout'), '')
        self.assertTrue(any(b'\\u0000' in line for line in self.invoke(payload).stdout.splitlines()))

    def test_text_retention_truncates_at_unicode_boundary_and_drains(self):
        payload = ('α' * (RETAINED_LIMIT // 2 + 17)).encode('utf-8')
        events = self.frames(self.invoke(payload, '--chunk', '97'))
        stdout = [event for event in events if event['event'] == 'stdout']
        retained = ''.join(event['text'] for event in stdout)
        self.assertEqual(len(retained.encode('utf-8')), RETAINED_LIMIT)
        self.assertEqual(events[-1]['event'], 'done')
        self.assertTrue(events[-1]['outputTruncated'])

    def test_exact_retention_budget_is_not_truncated_without_excess(self):
        events = self.frames(self.invoke(b'x' * RETAINED_LIMIT, '--chunk', '2048'))
        self.assertEqual(len(self.decoded_text(events, 'stdout')), RETAINED_LIMIT)
        self.assertFalse(events[-1]['outputTruncated'])

    def test_finish_streams_replaces_pending_bytes_at_child_boundary(self):
        events = self.frames(self.invoke(b'', '--two-children'))
        self.assertEqual(self.decoded_text(events, 'stdout'), 'first:\ufffdsecond:\ufffd')
        self.assertFalse(events[-1]['outputTruncated'])

    def test_long_error_is_utf8_clipped_and_marks_truncation(self):
        events = self.frames(self.invoke(b'', '--long-error'), 17)
        terminal = events[-1]
        self.assertEqual(terminal['event'], 'error')
        self.assertEqual(terminal['code'], 'compile_failed')
        clipped = terminal['text'].encode('utf-8')
        self.assertLessEqual(len(clipped), 8192)
        self.assertEqual(len(clipped) % 2, 0)
        self.assertTrue(terminal['outputTruncated'])

    def test_event_count_limit_preserves_terminal_slot(self):
        events = self.frames(self.invoke(b'', '--event-overflow'), 1)
        terminal = events[-1]
        self.assertEqual(terminal['event'], 'error')
        self.assertEqual(terminal['code'], 'output_limit')
        self.assertLessEqual(len(events), 8192)
        self.assertEqual(terminal['seq'], len(events))
        self.assertTrue(terminal['outputTruncated'])

    def test_nonzero_done_terminal_and_java_class_artifact(self):
        events = self.frames(self.invoke(b'compiler output', '--artifact', '--exit', '7'), 7)
        artifact = next(event for event in events if event['event'] == 'artifact')['artifact']
        self.assertEqual(artifact, {
            'id': 'Main.class', 'path': 'classes/Main.class', 'type': 'java-class',
            'size': 7, 'sha256': 'b' * 64, 'abi': 'none', 'runMode': 'vm',
        })
        self.assertEqual(events[-1]['event'], 'done')
        self.assertEqual(events[-1]['exitCode'], 7)

    def artifact_with_id(self, token, *, path='classes/Main.class', wire=None):
        selector, value = ('--artifact-id', token) if wire is None else (
            '--artifact-id-json', wire)
        result = self.invoke(b'', selector, value, '--artifact-path', path)
        events = self.frames(result)
        self.assertEqual([event['event'] for event in events],
                         ['accepted', 'artifact', 'done'])
        self.assertEqual(events[1]['artifact'], {
            'id': token, 'path': path, 'type': 'java-class',
            'size': 7, 'sha256': 'b' * 64, 'abi': 'none', 'runMode': 'vm',
        })
        canonical_id = json.dumps(token, ensure_ascii=False).encode('utf-8')
        self.assertIn(b'"id":' + canonical_id + b',"path":',
                      result.stdout.splitlines()[1])
        self.assertEqual(events[-1]['exitCode'], 0)
        self.assertFalse(events[-1]['outputTruncated'])
        return events[1]['artifact']

    def assert_artifact_rejected(self, token, *, path='classes/Main.class',
                                 expected_code=78, wire=None):
        encoded = json.dumps(token) if wire is None else wire
        result = self.invoke(b'', '--artifact-id-json', encoded, '--artifact-path', path)
        # Probe-only exit markers distinguish the production ID/path validators.
        # They are not a driver terminal or a replacement implementation.
        self.assertEqual(result.returncode, expected_code, result.stderr)
        self.assertEqual(result.stderr, b'')
        self.assertEqual(json.loads(result.stdout.decode('utf-8', errors='strict')), {
            'protocol': 'qfli-toolchain/1', 'sessionId': SESSION_ID,
            'seq': 1, 'event': 'accepted', 'lease': LEASE,
        })

    def test_a45_artifact_id_accepts_all_94_visible_ascii_characters(self):
        for codepoint in range(0x21, 0x7f):
            with self.subTest(codepoint=codepoint):
                self.artifact_with_id(chr(codepoint))

    def test_a45_artifact_id_accepts_64_decoded_characters(self):
        for token in ('x' * 64, '"' * 64, '\\' * 64, '/:' * 32,
                      '!' + 'A' * 62 + '~'):
            with self.subTest(token=token):
                self.artifact_with_id(token)
        for codepoint in (0x21, 0x22, 0x5c):
            with self.subTest(escaped_codepoint=codepoint):
                token = chr(codepoint) * 64
                wire = '"' + (f'\\u{codepoint:04x}' * 64) + '"'
                self.artifact_with_id(token, wire=wire)

    def test_a45_artifact_id_escape_spellings_have_exact_decoded_identity(self):
        vectors = (
            ('!', ('"!"', r'"\u0021"')),
            ('/', ('"/"', r'"\/"', r'"\u002f"')),
        )
        for token, spellings in vectors:
            descriptors = []
            for wire in spellings:
                with self.subTest(token=token, wire=wire):
                    descriptors.append(self.artifact_with_id(token, wire=wire))
            self.assertTrue(all(descriptor == descriptors[0] for descriptor in descriptors))

    def test_a45_artifact_ids_keep_case_and_percent_spelling_distinct(self):
        tokens = ('A', 'a', '/', '%2F', '%2f', 'class-1', 'class-64')
        descriptors = [self.artifact_with_id(token) for token in tokens]
        self.assertEqual([descriptor['id'] for descriptor in descriptors], list(tokens))
        self.assertEqual(len({descriptor['id'] for descriptor in descriptors}), len(tokens))

    def test_a45_artifact_id_rejects_empty_space_controls_and_non_ascii(self):
        invalid = ['', ' ', ' token', 'token ', 'a b', '\x7f', '\x80', 'é', '中', '😀',
                   'a\x7fb', 'a\x80b', 'validé', 'valid中']
        for codepoint in range(0x20):
            control = chr(codepoint)
            invalid.extend((control, 'a' + control + 'b', 'valid' + control))
        for token in invalid:
            with self.subTest(token=repr(token)):
                self.assert_artifact_rejected(token)

    def test_a45_artifact_id_rejects_65_decoded_characters(self):
        for token in ('x' * 65, '"' * 65, '\\' * 65):
            with self.subTest(token=token):
                self.assert_artifact_rejected(token)
        self.assert_artifact_rejected('!' * 65, wire='"' + (r'\u0021' * 65) + '"')

    def test_a45_opaque_id_does_not_replace_independent_artifact_path(self):
        path_like_ids = ('../x', '/', '\\', ':', '/tmp/Main.class', 'C:/x',
                         'classes//Main.class', 'classes/../Main.class',
                         'classes\\Main.class')
        for token in path_like_ids:
            with self.subTest(token=token):
                self.artifact_with_id(token, path='classes/Independent.class')
                self.assert_artifact_rejected(token, path=token, expected_code=79)
        for token in ('file:///x', '$(id)', '`id`', ';echo${IFS}x', 'x|y&z', '"quoted"'):
            with self.subTest(opaque_syntax=token):
                self.artifact_with_id(token, path='classes/Independent.class')

    def test_correlated_error_terminal(self):
        result = self.invoke(b'diagnostic bytes', '--error')
        events = self.frames(result, 17)
        self.assertEqual(events[-1]['event'], 'error')
        self.assertEqual(events[-1]['code'], 'compile_failed')
        self.assertEqual(events[-1]['text'], 'controlled compile failure')
        self.assertEqual(events[-1]['exitCode'], 17)

    def test_output_budget_throws_before_artifact_overflow(self):
        result = self.invoke(b'before-overflow', '--artifact-overflow')
        events = self.frames(result, 75)
        self.assertEqual(events[0]['event'], 'accepted')
        self.assertTrue(any(event['event'] == 'stdout' for event in events))
        self.assertFalse(any(event['event'] == 'artifact' for event in events))
        terminals = [event for event in events if event['event'] in ('done', 'error')]
        self.assertEqual(len(terminals), 1)
        self.assertEqual(terminals[0]['event'], 'error')
        self.assertEqual(terminals[0]['code'], 'output_limit')
        self.assertEqual(terminals[0]['exitCode'], 75)
        self.assertEqual(terminals[0]['seq'], len(events))

    def test_error_text_shares_retention_budget(self):
        events = self.frames(self.invoke(b'x' * RETAINED_LIMIT, '--error'), 17)
        self.assertEqual(events[-1]['event'], 'error')
        self.assertEqual(events[-1]['code'], 'compile_failed')
        self.assertEqual(events[-1]['text'], '')
        self.assertTrue(events[-1]['outputTruncated'])

    def test_stdout_write_failure_propagates_as_io_error(self):
        result = self.invoke(b'', '--close-stdout')
        self.assertEqual(result.returncode, 77)
        self.assertEqual(result.stdout, b'')
        self.assertEqual(result.stderr, b'')

    def test_post_terminal_operation_is_rejected(self):
        result = self.invoke(b'complete', '--post-terminal')
        events = self.frames(result, 73)
        self.assertEqual(events[-1]['event'], 'done')
        self.assertFalse(any(event['event'] == 'stdout' and event.get('text') == 'late'
                             for event in events))


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        sys.exit('Run event writer tests on GitHub Actions only')
    unittest.main()
