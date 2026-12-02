#!/usr/bin/env python3
"""Hosted regressions for locked Java EE pack retries and cache integrity."""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import prepare_javaee_packs as packs


BODY = b'locked jar payload'
BAD_BODY = b'X' * len(BODY)


class FakeResponse:
    def __init__(self, status, body=b'', headers=None):
        self.status = status
        self.body = body
        self.headers = headers or {}

    def getheader(self, name):
        return self.headers.get(name)

    def read1(self, size):
        body, self.body = self.body[:size], self.body[size:]
        return body


class FakeConnection:
    def __init__(self, host, response):
        self.host = host
        self.response = response
        self.timeout = None
        self.sock = None
        self.closed = False
        self.requests = []

    def request(self, method, path, headers):
        self.requests.append((method, path, headers))

    def getresponse(self):
        if isinstance(self.response, Exception):
            raise self.response
        return self.response

    def close(self):
        self.closed = True


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.clock = 0.0
        self.sleeps = []
        self.connections = []
        for patch in (
                mock.patch.object(packs.time, 'monotonic', side_effect=lambda: self.clock),
                mock.patch.object(packs.time, 'sleep', side_effect=self.sleep),
                mock.patch.object(packs.random, 'uniform', return_value=0),
                mock.patch.object(packs.ssl, 'create_default_context', return_value=object())):
            patch.start()
            self.addCleanup(patch.stop)

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.clock += seconds

    def client(self, repository=None, budget=90):
        client = packs.Client(packs.Budget(budget), repository=repository, log=lambda _: None)
        self.addCleanup(client.close)
        return client

    def connection(self, host, response):
        result = FakeConnection(host, response)
        self.connections.append(result)
        return result

    def test_retry_after_seconds_controls_retry_wait(self):
        responses = [FakeResponse(429, headers={'Retry-After': '7'}),
                     FakeResponse(200, BODY)]
        client = self.client('central.example')
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=(
                lambda host, **_kwargs: self.connection(host, responses.pop(0)))):
            self.assertEqual(client.get('/locked.jar'), BODY)
        self.assertEqual(self.sleeps, [7.0])
        self.assertTrue(self.connections[0].closed)
        self.assertEqual(client.requests, 2)
        self.assertEqual(client.bytes, len(BODY))
        self.assertEqual(self.connections[0].requests[0][1], '/maven2/locked.jar')

    def test_retry_after_http_date_and_malformed_values(self):
        fixed = datetime.fromtimestamp(1_800_000_010, tz=timezone.utc)
        with mock.patch.object(packs.time, 'time', return_value=1_800_000_000), \
                mock.patch.object(packs, 'parsedate_to_datetime', return_value=fixed):
            self.assertEqual(
                packs.retry_after_seconds('Thu, 01 Jan 1970 00:01:10 GMT'), 10.0)
            self.assertEqual(
                packs.retry_after_seconds('Thu, 01 Jan 1970 00:00:10 GMT'), 0.0)
        for value in (None, '', '-1', 'nonsense'):
            with self.subTest(value=value):
                self.assertEqual(packs.retry_after_seconds(value), 0.0)

    def test_throttled_primary_falls_back_and_reuses_healthy_endpoint(self):
        def connection(host, **_kwargs):
            return self.connection(host, FakeResponse(429) if host == packs.REPOSITORY_HOST
                                   else FakeResponse(200, BODY))

        client = self.client()
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=connection):
            self.assertEqual(client.get('/first.jar'), BODY)
            # The healthy TLS connection, not the throttled primary, serves the
            # next request. Reset only the fake response body for this fixture.
            self.connections[-1].response = FakeResponse(200, BODY)
            self.assertEqual(client.get('/second.jar'), BODY)
        hosts = [item.host for item in self.connections]
        self.assertEqual(hosts, [packs.REPOSITORY_HOST] * packs.REQUEST_ATTEMPTS
                         + [packs.REPOSITORY_FALLBACK_HOSTS[0]])
        self.assertEqual(self.sleeps, [2.0, 4.0])
        self.assertEqual(len(self.connections[-1].requests), 2)

    def test_transport_failure_uses_the_same_bounded_backoff(self):
        responses = [OSError('connection reset'), FakeResponse(200, BODY)]
        client = self.client('central.example')
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=(
                lambda host, **_kwargs: self.connection(host, responses.pop(0)))):
            self.assertEqual(client.get('/locked.jar'), BODY)
        self.assertEqual(self.sleeps, [2.0])
        self.assertTrue(self.connections[0].closed)

    def test_all_endpoints_unavailable_latches_failure_for_remaining_jars(self):
        client = self.client()
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=(
                lambda host, **_kwargs: self.connection(host, FakeResponse(503)))):
            with self.assertRaisesRegex(RuntimeError, 'Maven endpoints unavailable'):
                client.get('/first.jar')
            count = len(self.connections)
            with self.assertRaisesRegex(RuntimeError, 'Maven endpoints unavailable'):
                client.get('/second.jar')
        self.assertEqual(len(self.connections), count)
        self.assertEqual(count, len(client.hosts) * packs.REQUEST_ATTEMPTS)

    def test_explicit_repository_never_falls_back(self):
        client = self.client('central.example')
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=(
                lambda host, **_kwargs: self.connection(host, FakeResponse(429)))):
            with self.assertRaisesRegex(RuntimeError, 'HTTP 429'):
                client.get('/locked.jar')
        self.assertEqual({item.host for item in self.connections}, {'central.example'})
        self.assertEqual(client.requests, packs.REQUEST_ATTEMPTS)

    def test_allow_missing_does_not_hide_rate_limit_or_network_failure(self):
        client = self.client('central.example')
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=(
                lambda host, **_kwargs: self.connection(host, FakeResponse(429)))):
            with self.assertRaisesRegex(RuntimeError, 'HTTP 429'):
                client.get('/locked.jar.sha1', allow_missing=True)

    def test_absent_sidecar_returns_none_only_after_absence_responses(self):
        client = self.client()
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=(
                lambda host, **_kwargs: self.connection(host, FakeResponse(404)))):
            self.assertIsNone(client.get('/locked.jar.sha1', allow_missing=True))
        self.assertEqual(client.requests, len(client.hosts))
        self.assertEqual(self.sleeps, [])

    def test_expired_budget_starts_no_request(self):
        client = self.client(budget=0)
        with mock.patch.object(packs.http.client, 'HTTPSConnection') as connection:
            with self.assertRaisesRegex(RuntimeError, 'time budget exhausted'):
                client.get('/locked.jar')
        connection.assert_not_called()

    def test_retry_after_beyond_budget_never_retries_early(self):
        client = self.client('central.example', budget=5)
        with mock.patch.object(packs.http.client, 'HTTPSConnection', side_effect=(
                lambda host, **_kwargs: self.connection(
                    host, FakeResponse(429, headers={'Retry-After': '10'})))):
            with self.assertRaisesRegex(RuntimeError, 'HTTP 429'):
                client.get('/locked.jar')
        self.assertEqual(client.requests, 1)
        self.assertEqual(self.sleeps, [])


class LockedPackRestoreTests(unittest.TestCase):
    def fixture(self, root, cache_body=BAD_BODY):
        record = {'file': 'example-1.0.jar', 'mavenPath': 'example/example/1.0/example-1.0.jar',
                  'sha256': hashlib.sha256(BODY).hexdigest(), 'bytes': len(BODY)}
        lock = root / 'lock.json'
        lock.write_text(json.dumps({'artifacts': [record]}), encoding='utf-8')
        cache = root / 'cache'
        cache.mkdir()
        cache_path = cache / (record['sha256'] + '.jar')
        cache_path.write_bytes(cache_body)
        return record, lock, root / 'pack', cache, cache_path

    def fetch(self, lock, directory, cache, client, verify_only=False):
        return packs.fetch_missing_from_lock(
            str(directory), str(lock), client, packs.Budget(30), verify_only,
            'spring-boot', lambda _: None, str(cache))

    def test_exact_cache_restores_without_network_and_preserves_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            record, lock, destination, cache, cache_path = self.fixture(Path(directory), BODY)
            original = lock.read_bytes()
            client = mock.Mock()
            self.assertEqual(self.fetch(lock, destination, cache, client), [])
            self.assertEqual((destination / record['file']).read_bytes(), BODY)
            self.assertEqual(cache_path.read_bytes(), BODY)
            self.assertEqual(lock.read_bytes(), original)
            client.get.assert_not_called()

    def test_same_length_cache_corruption_uses_verified_network_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            record, lock, destination, cache, cache_path = self.fixture(Path(directory))
            original = lock.read_bytes()
            client = mock.Mock()
            client.get.side_effect = [BODY, hashlib.sha1(BODY).hexdigest().encode()]
            self.assertEqual(self.fetch(lock, destination, cache, client), [])
            self.assertEqual((destination / record['file']).read_bytes(), BODY)
            self.assertEqual(cache_path.read_bytes(), BODY)
            self.assertEqual(lock.read_bytes(), original)
            self.assertEqual(client.get.call_args_list, [
                mock.call('/' + record['mavenPath']),
                mock.call('/' + record['mavenPath'] + '.sha1', allow_missing=True)])

    def test_hash_size_sidecar_and_network_failures_never_publish_bytes(self):
        cases = (
            ('same-length hash', [b'Y' * len(BODY)], 'sha256'),
            ('truncated body', [BODY[:-1]], 'bytes'),
            ('bad sidecar', [BODY, b'0' * 40], 'published sha1'),
            ('sidecar rate limit', [BODY, RuntimeError('HTTP 429')], 'HTTP 429'),
            ('all hosts unavailable', [RuntimeError('Maven endpoints unavailable')], 'unavailable'),
        )
        for name, responses, expected_error in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                record, lock, destination, cache, cache_path = self.fixture(Path(directory))
                original = lock.read_bytes()
                client = mock.Mock()
                client.get.side_effect = responses
                failures = self.fetch(lock, destination, cache, client)
                self.assertEqual(len(failures), 1)
                self.assertIn(expected_error, failures[0]['error'])
                self.assertFalse((destination / record['file']).exists())
                self.assertEqual(cache_path.read_bytes(), BAD_BODY)
                self.assertEqual(lock.read_bytes(), original)
                self.assertEqual(list(Path(directory).rglob('*.partial')), [])

    def test_verify_only_ignores_valid_cache_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            record, lock, destination, cache, cache_path = self.fixture(Path(directory), BODY)
            client = mock.Mock()
            failures = self.fetch(lock, destination, cache, client, verify_only=True)
            self.assertEqual(len(failures), 1)
            self.assertFalse(destination.exists())
            self.assertEqual(cache_path.read_bytes(), BODY)
            client.get.assert_not_called()


if __name__ == '__main__':
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('Run regression tests on GitHub Actions only; local validation is prohibited')
    unittest.main(verbosity=2)
