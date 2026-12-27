import json
import http.client
import sqlite3
import tempfile
import time
import urllib.error
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sagi


class NvidiaProvider(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {'NVIDIA_API_KEY': 'private-test-key',
                                          'NVIDIA_TRIAL_CONFIRMED': '1'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_payload_and_answer(self):
        expected = {'choices': [{'message': {'content': 'Olá'}}]}
        with patch.object(sagi, 'post', return_value=expected) as send:
            provider = sagi.Provider('nvidia')
            self.assertEqual(provider.reply('pergunta'), 'Olá')
        url, payload, headers = send.call_args.args
        self.assertEqual(url, 'https://integrate.api.nvidia.com/v1/chat/completions')
        self.assertEqual(payload['model'], 'nvidia/nemotron-3.5-lightning-30b-a3b')
        self.assertEqual(payload['messages'][0]['content'], sagi.PERSONA)
        self.assertEqual(payload['messages'][1], {'role': 'user', 'content': 'pergunta'})
        self.assertEqual(payload['max_tokens'], 320)
        self.assertFalse(payload['stream'])
        self.assertEqual(payload['chat_template_kwargs'], {'enable_thinking': False})
        self.assertEqual(headers['Authorization'], 'Bearer private-test-key')
        self.assertEqual(send.call_args.kwargs['timeout'], 30)

    def test_gates_and_key(self):
        for variable, value, message in (('NVIDIA_TRIAL_CONFIRMED', None, 'Confirme'),
                                         ('NVIDIA_TRIAL_CONFIRMED', '0', 'Confirme'),
                                         ('NVIDIA_API_KEY', None, 'Chave')):
            with patch.dict(os.environ, clear=False):
                if value is None:
                    os.environ.pop(variable, None)
                else:
                    os.environ[variable] = value
                with patch.object(sagi, 'post') as send:
                    with self.assertRaisesRegex(sagi.Unavailable, message):
                        sagi.Provider('nvidia').reply('teste')
                    send.assert_not_called()

    def test_strict_model_id(self):
        for bad in ('x', 'nvidia/a b', 'nvidia/a\'"<>', 'nvidia/' + 'a' * 123,
                    'nvidia/a;alert(1)', 'nvidia/../x'):
            with self.subTest(model=bad), self.assertRaises(ValueError):
                sagi.Provider('nvidia', bad)
        self.assertEqual(sagi.Provider('ollama').model, 'qwen3:1.7b')
        self.assertEqual(sagi.Provider('openrouter').model, 'openrouter/free')
        for key in ('', ' key', 'key\nsecret', 'key\x7f'):
            with self.subTest(key=repr(key)), self.assertRaises(ValueError):
                sagi.Provider('nvidia', key=key)

    def test_upstream_errors_are_safe_and_do_not_fallback(self):
        cases = ((401, 'chave'), (403, 'Acesso'), (410, r'HTTP 410.*lightning.*painel'),
                 (429, 'Limite'), (503, 'HTTP 503'))
        for code, expected in cases:
            error = urllib.error.HTTPError(sagi.NVIDIA, code, 'private upstream body', {}, None)
            with self.subTest(code=code), patch.object(sagi.urllib.request, 'build_opener') as opener, \
                    patch.object(sagi, 'codex') as codex:
                opener.return_value.open.side_effect = error
                with self.assertRaisesRegex(sagi.Unavailable, expected) as caught:
                    sagi.Provider('nvidia').reply('teste')
                opener.return_value.open.assert_called_once()
                self.assertEqual(opener.return_value.open.call_args.kwargs['timeout'], 30)
                self.assertEqual(opener.return_value.open.call_args.args[0].full_url, sagi.NVIDIA)
                self.assertNotIn('private upstream body', str(caught.exception))
                self.assertNotIn('private-test-key', str(caught.exception))
                codex.assert_not_called()

    def test_timeout_network_and_malformed(self):
        for failure in (TimeoutError(), urllib.error.URLError(TimeoutError()),
                        urllib.error.URLError('secret detail'), OSError('secret detail')):
            with self.subTest(failure=type(failure).__name__), \
                    patch.object(sagi.urllib.request, 'build_opener') as opener:
                opener.return_value.open.side_effect = failure
                with self.assertRaises(sagi.Unavailable) as caught:
                    sagi.Provider('nvidia').reply('teste')
                self.assertNotIn('secret detail', str(caught.exception))
                expected = 'Tempo' if isinstance(failure, TimeoutError) or (
                    isinstance(failure, urllib.error.URLError) and
                    isinstance(failure.reason, TimeoutError)) else 'rede'
                self.assertIn(expected, str(caught.exception))
        for data in (b'{broken', b'{}', b'{"choices": []}',
                     b'{"choices": [{"message": {"content": ""}}]}',
                     b'{"choices": [{"message": {"content": 42}}]}'):
            with self.subTest(data=data), patch.object(sagi.urllib.request, 'build_opener') as opener:
                response = opener.return_value.open.return_value
                response.__enter__.return_value.read.return_value = data
                with self.assertRaises(sagi.Unavailable):
                    sagi.Provider('nvidia').reply('teste')
                opener.return_value.open.assert_called_once()

    def test_key_consistency_cli_and_private_frontend(self):
        provider = sagi.Provider('nvidia', key='passed-key')
        with patch.dict(os.environ, {'NVIDIA_API_KEY': 'env-key'}), \
                patch.object(sagi, 'post', return_value={'choices': [{'message': {'content': 'ok'}}]}) as send:
            provider.reply('teste')
            self.assertEqual(send.call_args.args[2]['Authorization'], 'Bearer passed-key')
        for env, argv, expected in (({'NVIDIA_API_KEY': 'k'}, ['sagi.py', 'nvidia'], 'NVIDIA_TRIAL'),
                                    ({'NVIDIA_TRIAL_CONFIRMED': '1'}, ['sagi.py', 'nvidia'], 'NVIDIA_API_KEY'),
                                    ({'NVIDIA_API_KEY': 'k', 'NVIDIA_TRIAL_CONFIRMED': '1'},
                                     ['sagi.py', 'nvidia', '--modelo', 'nvidia/bad;script'], 'Modelo NVIDIA')):
            import contextlib
            import io
            with self.subTest(argv=argv), patch.dict(os.environ, env, clear=True), \
                    patch.object(sys, 'argv', argv), contextlib.redirect_stderr(io.StringIO()) as stderr, \
                    self.assertRaises(SystemExit) as caught:
                sagi.main()
            self.assertEqual(caught.exception.code, 2)
            self.assertIn(expected, stderr.getvalue())
        with patch.dict(os.environ, {'NVIDIA_API_KEY': 'k', 'NVIDIA_TRIAL_CONFIRMED': '1'}), \
                patch.object(sys, 'argv', ['sagi.py', 'nvidia', '--modelo', 'nvidia/custom-v1']), \
                patch.object(sagi, 'server') as server:
            server.return_value.__enter__.return_value = server.return_value
            with patch.object(server.return_value, 'serve_forever', side_effect=KeyboardInterrupt):
                sagi.main()
            self.assertEqual(server.call_args.args[0].model, 'nvidia/custom-v1')
            self.assertNotIn('k', server.call_args.args[0].label)
            self.assertEqual(server.call_args.args[0].key, 'k')

    def test_cli_state_flag_independent_of_mode(self):
        with patch.object(sys, 'argv', ['sagi.py', 'nvidia', '--estado-local']), \
                patch.object(sagi, 'server') as server:
            server.return_value.__enter__.return_value = server.return_value
            with patch.object(server.return_value, 'serve_forever', side_effect=KeyboardInterrupt):
                sagi.main()
            self.assertEqual(server.call_args.kwargs['estado_local'],
                             Path.home()/'.local/share/sagi/estado.sqlite3')

    def test_service_gate_blocks_parallel_request(self):
        import threading
        entered = threading.Event()
        release = threading.Event()
        def delayed(*args, **kwargs):
            entered.set()
            release.wait(2)
            return {'choices': [{'message': {'content': 'ok'}}]}
        api = sagi.server(sagi.Provider('nvidia'), 0)
        worker = threading.Thread(target=api.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(api.server_close)
        self.addCleanup(api.shutdown)
        try:
            headers = {'Origin': f'http://127.0.0.1:{api.server_port}', 'X-Sagi': api.session,
                       'Content-Type': 'application/json'}
            with patch.object(sagi, 'post', side_effect=delayed) as send:
                first = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=5)
                first.request('POST', '/chat', json.dumps({'text': 'uma'}), headers)
                self.assertTrue(entered.wait(1))
                second = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=5)
                second.request('POST', '/chat', json.dumps({'text': 'duas'}), headers)
                rejected = second.getresponse()
                self.assertEqual(rejected.status, 409)
                rejected.read()
                release.set()
                accepted = first.getresponse()
                self.assertEqual(accepted.status, 200)
                accepted.read()
                self.assertEqual(send.call_count, 1)
                first.close(); second.close()
        finally:
            release.set()

    def test_nvidia_and_metrics_keep_state_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'.local/share/sagi/estado.sqlite3'
            provider = sagi.Provider('nvidia')
            with patch.object(sagi, 'post', return_value={'choices': [{'message': {'content': 'ok'}}]}) as send:
                api = sagi.server(provider, 0, estado_local=path)
                self.assertNotIn('private-test-key', api.page.decode())
                worker = __import__('threading').Thread(target=api.serve_forever, daemon=True)
                worker.start()
                try:
                    self.assertTrue(api.sample_lock.acquire(timeout=6))
                    api.sample_lock.release()
                    conn = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=5)
                    headers = {'Origin': f'http://127.0.0.1:{api.server_port}',
                               'X-Sagi': api.session, 'Content-Type': 'application/json'}
                    conn.request('GET', '/metrics', headers={'X-Sagi': api.session})
                    response = conn.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertTrue(json.loads(response.read())['samples'])
                    conn.request('POST', '/chat', json.dumps({'text': 'somente pergunta'}), headers)
                    response = conn.getresponse()
                    self.assertEqual((response.status, json.loads(response.read())), (200, {'answer': 'ok'}))
                    conn.close()
                    sent = json.dumps(send.call_args.args[1], ensure_ascii=False)
                    self.assertNotIn('metric_samples', sent)
                    self.assertNotIn('estado.sqlite3', sent)
                    self.assertNotIn('private-test-key', sent)
                finally:
                    api.shutdown(); api.server_close(); worker.join(timeout=2)
            restarted = sagi.server(sagi.Provider('nvidia'), 0, estado_local=path)
            try:
                self.assertEqual(restarted.startup_count, 2)
            finally:
                restarted.server_close()


if __name__ == '__main__':
    unittest.main()
