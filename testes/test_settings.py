import http.client
import json
import os
import sys
import tempfile
import threading
import sqlite3
from contextlib import closing
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sagi


class SettingsHTTP(unittest.TestCase):
    def setUp(self):
        self.api = sagi.server(sagi.Provider('offline'), 0)
        self.worker = threading.Thread(target=self.api.serve_forever, daemon=True)
        self.worker.start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        self.conn = http.client.HTTPConnection('127.0.0.1', self.api.server_port, timeout=5)
        self.addCleanup(self.conn.close)
        self.headers = {'Host': f'127.0.0.1:{self.api.server_port}',
                        'Origin': f'http://127.0.0.1:{self.api.server_port}',
                        'X-Sagi': self.api.session, 'Content-Type': 'application/json'}

    def request(self, method, path, body=None, headers=None, raw=None):
        self.conn.request(method, path, raw if raw is not None else
                          (None if body is None else json.dumps(body)),
                          self.headers if headers is None else headers)
        response = self.conn.getresponse()
        data = response.read()
        return response.status, json.loads(data) if response.getheader('Content-Type', '').startswith('application/json') else data.decode()

    def settings(self):
        return self.request('GET', '/settings')

    def select(self, payload):
        return self.request('POST', '/settings', payload)

    def test_settings_protected_shape_and_key_hidden(self):
        self.api.private_key = 'sensitive-private-key'
        status, data = self.settings()
        self.assertEqual(status, 200)
        self.assertEqual(set(data), {'mode', 'model', 'label', 'nvidia'})
        self.assertEqual(data['mode'], 'offline')
        self.assertIsNone(data['model'])
        self.assertEqual(data['nvidia'], {'key_configured': True, 'models': [
            {'id': sagi.NVIDIA_MODEL, 'name': 'Lightning'},
            {'id': 'nvidia/nemotron-3-nano-30b-a3b', 'name': 'Nano 30B'},
            {'id': 'nvidia/nvidia-nemotron-nano-9b-v2', 'name': 'Nano 9B'}]})
        self.assertNotIn('sensitive-private-key', json.dumps(data)+self.api.page.decode())
        page_status, page = self.request('GET', '/')
        self.assertEqual(page_status, 200)
        self.assertIn('const settingsEnabled=true;', page)
        self.assertNotIn('const settingsEnabled=false; // SAGI_SETTINGS', page)
        for headers in ({**self.headers, 'X-Sagi': 'bad'},
                        {**self.headers, 'Origin': 'http://evil.example'},
                        {**self.headers, 'Host': 'evil.example'}):
            self.assertEqual(self.request('GET', '/settings', headers=headers)[0], 403)

    def test_exact_schema_confirmation_key_validation_and_atomic_failure(self):
        original = self.api.provider
        for payload in ({'mode': 'offline', 'model': None}, {'mode': 'nvidia', 'model': sagi.NVIDIA_MODEL},
                        {'mode': 'nvidia', 'model': 'nvidia/x', 'trial_confirmed': False},
                        {'mode': 'nvidia', 'model': 'nvidia/x', 'trial_confirmed': True, 'key': 'x'},
                        {'mode': 'nvidia', 'model': 'nvidia/a;bad', 'trial_confirmed': True}):
            self.assertEqual(self.select(payload)[0], 400)
            self.assertIs(self.api.provider, original)
        status, _ = self.request('POST', '/settings', headers={**self.headers, 'Host': 'evil.test'}, body={'mode':'offline'})
        self.assertEqual(status, 403)
        for badheaders in ({**self.headers, 'Origin': 'http://evil.test'},
                           {**self.headers, 'X-Sagi': 'bad'},
                           {**self.headers, 'Content-Type': 'text/plain'}):
            self.assertEqual(self.request('POST', '/settings', body={'mode':'offline'}, headers=badheaders)[0], 403)
        self.assertEqual(self.request('POST', '/settings', raw='['*700)[0], 400)
        self.assertEqual(self.request('POST', '/settings', raw='['*3000)[0], 400)
        self.api.private_key = 'bad key'
        self.assertEqual(self.select({'mode':'nvidia','model':'nvidia/x','trial_confirmed':True})[0], 503)
        self.assertNotIn('bad key', self.select({'mode':'nvidia','model':'nvidia/x','trial_confirmed':True})[1]['error'])
        self.api.private_key = None
        self.assertEqual(self.select({'mode': 'nvidia', 'model': 'nvidia/x', 'trial_confirmed': True})[0], 503)
        self.assertIs(self.api.provider, original)
        self.api.private_key = 'synthetic-key'
        with patch.object(sagi, 'post') as send:
            status, result = self.select({'mode': 'nvidia', 'model': sagi.NVIDIA_MODEL, 'trial_confirmed': True})
            self.assertEqual(status, 200)
            self.assertEqual((result['mode'], result['model']), ('nvidia', sagi.NVIDIA_MODEL))
            send.assert_not_called()
        self.assertIn(sagi.NVIDIA_MODEL, self.api.page.decode())
        self.assertNotIn('synthetic-key', json.dumps(result)+self.api.page.decode())
        with patch.dict(sagi.os.environ, {}, clear=True), patch.object(
                sagi, 'post', return_value={'choices': [{'message': {'content': 'ok'}}]}) as send:
            self.assertEqual(self.api.provider.reply('synthetic question'), 'ok')
            send.assert_called_once()

    def test_session_key_is_write_only_and_requires_separate_activation(self):
        route = '/settings/key'
        self.api.private_key = None
        secret = 'synthetic-session-credential'
        selection = {'mode': 'nvidia', 'model': sagi.NVIDIA_MODEL, 'trial_confirmed': True}
        with patch.object(sagi, 'post') as send:
            for key in ('synthetic-first-credential', secret):
                status, data = self.request('POST', route, {'key': key})
                self.assertEqual(status, 200)
                self.assertTrue(data['nvidia']['key_configured'])
                self.assertEqual(data['mode'], 'offline')
                self.assertNotIn(key, json.dumps(data))
            self.assertEqual(self.request('GET', route)[0], 404)
            self.assertEqual(self.select(selection)[0], 200)
            for key in (None, 'synthetic-other-credential'):
                self.assertEqual(self.request('POST', route, {'key': key})[0], 409)
            for path in ('/', '/index.html', '/settings'):
                self.assertNotIn(secret, str(self.request('GET', path)))
            send.assert_not_called()
            send.return_value = {'choices': [{'message': {'content': 'simulada'}}]}
            self.assertEqual(self.request('POST', '/chat', {'text': 'teste'})[0], 200)
            self.assertEqual(send.call_args.args[2]['Authorization'], 'Bearer '+secret)
            self.select({'mode': 'offline'})
            status, data = self.request('POST', route, {'key': None})
            self.assertEqual(status, 200)
            self.assertFalse(data['nvidia']['key_configured'])
            self.assertIsNone(self.api.private_key)
            self.assertEqual(self.select(selection)[0], 503)
            send.assert_called_once()

    def test_session_key_rejects_unauthorized_invalid_and_busy_writes(self):
        route = '/settings/key'
        self.api.private_key = 'synthetic-original-credential'
        value = {'key': 'synthetic-replacement-credential'}
        for field, bad in [('Origin', 'https://invalid.test'), ('Host', 'invalid.test'),
                           ('Content-Type', 'text/plain'), ('X-Sagi', 'invalid')]:
            self.assertEqual(self.request('POST', route, value, {**self.headers, field:bad})[0], 403)
        for payload in ({}, {**value, 'mode': 'offline'}, {'key': 1}, {'key': ''},
                        {'key': 'short'}, {'key': 'a'*513}, {'key': value['key']+'\n'}):
            status, data = self.request('POST', route, payload)
            self.assertEqual(status, 400)
            self.assertNotIn(value['key'], str(data))
        with self.api.gate:
            self.assertEqual(self.request('POST', route, value)[0], 409)
        self.assertEqual(self.api.private_key, 'synthetic-original-credential')

    def test_private_key_is_server_start_snapshot(self):
        with patch.dict(os.environ, {}, clear=True):
            api = sagi.server(sagi.Provider('offline'), 0)
            worker = threading.Thread(target=api.serve_forever, daemon=True)
            worker.start()
        try:
            with patch.dict(os.environ, {'NVIDIA_API_KEY': 'added-after-start'}):
                self.assertFalse(sagi.settings_data(api.provider, api.private_key)['nvidia']['key_configured'])
                status, _ = self._post_to(api, {'mode':'nvidia', 'model':'nvidia/x', 'trial_confirmed':True})
                self.assertEqual(status, 503)
        finally:
            api.shutdown(); api.server_close()
        with patch.dict(os.environ, {'NVIDIA_API_KEY':'captured-at-start'}):
            api = sagi.server(sagi.Provider('offline'), 0)
            worker = threading.Thread(target=api.serve_forever, daemon=True)
            worker.start()
        try:
            with patch.dict(os.environ, {}, clear=True):
                self.assertTrue(sagi.settings_data(api.provider, api.private_key)['nvidia']['key_configured'])
                self.assertEqual(self._post_to(api, {'mode':'nvidia', 'model':'nvidia/x', 'trial_confirmed':True})[0], 200)
        finally:
            api.shutdown(); api.server_close()

    def _post_to(self, api, payload):
        conn = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=5)
        headers = {'Host':f'127.0.0.1:{api.server_port}', 'Origin':f'http://127.0.0.1:{api.server_port}',
                   'X-Sagi':api.session, 'Content-Type':'application/json'}
        conn.request('POST','/settings',json.dumps(payload),headers)
        response=conn.getresponse(); data=json.loads(response.read()); conn.close()
        return response.status,data

    def test_stale_chat_rejected_and_gate_blocks_settings(self):
        self.api.private_key = 'synthetic-key'
        old_label = self.api.provider.label
        self.assertEqual(self.select({'mode': 'nvidia', 'model': sagi.NVIDIA_MODEL, 'trial_confirmed': True})[0], 200)
        with patch.object(sagi, 'post') as send:
            status, result = self.request('POST', '/chat', {'text': 'hello'},
                                          {**self.headers, 'X-Sagi-Provider': old_label})
            self.assertEqual(status, 409)
            self.assertIn('alterado', result['error'])
            send.assert_not_called()
        self.assertTrue(self.api.gate.acquire(False))
        try:
            self.assertEqual(self.select({'mode': 'offline'})[0], 409)
        finally:
            self.api.gate.release()
        self.assertEqual(self.settings()[1]['mode'], 'nvidia')

    def test_offline_switch_and_chat_legacy_header(self):
        self.api.private_key = 'synthetic-key'
        self.select({'mode': 'nvidia', 'model': 'nvidia/x', 'trial_confirmed': True})
        status, data = self.select({'mode': 'offline'})
        self.assertEqual((status, data['mode'], data['model']), (200, 'offline', None))
        with patch.object(self.api.provider, 'reply', return_value='ok') as reply:
            status, data = self.request('POST', '/chat', {'text': 'hello'})
            self.assertEqual((status, data), (200, {'answer': 'ok'}))
            reply.assert_called_once_with('hello')


    def test_switching_keeps_existing_local_state_and_other_cli_provider(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(sagi.os.environ, {'NVIDIA_API_KEY':'synthetic-key'}):
            path = Path(directory)/'.local/share/sagi/estado.sqlite3'
            api = sagi.server(sagi.Provider('ollama'), 0, estado_local=path)
            thread = threading.Thread(target=api.serve_forever, daemon=True)
            thread.start()
            headers = {'Host': f'127.0.0.1:{api.server_port}', 'Origin': f'http://127.0.0.1:{api.server_port}',
                       'X-Sagi': api.session, 'Content-Type':'application/json'}
            connection = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=5)
            def request(method, route, body=None):
                connection.request(method, route, json.dumps(body) if body is not None else None, headers)
                response = connection.getresponse()
                return response.status, json.loads(response.read())
            try:
                self.assertEqual(request('GET','/settings')[1]['mode'], 'ollama')
                self.assertEqual(api.provider.model, 'qwen3:1.7b')
                self.assertTrue(api.sample_lock.acquire(timeout=6))
                api.sample_lock.release()
                with patch.object(sagi, 'post') as send:
                    self.assertEqual(request('POST','/settings',{'mode':'nvidia','model':'nvidia/custom','trial_confirmed':True})[0],200)
                    self.assertEqual(request('GET','/metrics')[0],200)
                    self.assertEqual(request('POST','/settings',{'mode':'offline'})[0],200)
                    self.assertEqual(request('GET','/metrics')[0],200)
                    send.assert_not_called()
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute('SELECT inicializacoes FROM estado').fetchone()[0],1)
                    self.assertGreater(db.execute('SELECT COUNT(*) FROM metric_samples').fetchone()[0],0)
                for route in ('/','/index.html'):
                    connection.request('GET',route,headers=headers)
                    page=connection.getresponse().read().decode()
                    self.assertIn(json.dumps(api.provider.label), page)
                    self.assertIn('const settingsEnabled=true;', page)
            finally:
                connection.close()
                api.shutdown()
                api.server_close()


if __name__ == '__main__':
    unittest.main()
