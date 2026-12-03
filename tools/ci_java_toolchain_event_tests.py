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
