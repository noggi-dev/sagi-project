import json, threading, unittest, http.client, sys
from contextlib import closing
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sagi


class Bridge(unittest.TestCase):
    def test_loopback(self):
        api = sagi.server(sagi.Provider('openrouter', key='fake-credential'), 0)
        thread = threading.Thread(target=api.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(api.server_close)
        self.addCleanup(api.shutdown)
        c = http.client.HTTPConnection('127.0.0.1',api.server_port, timeout=5)
        c.request('GET','/')
        page = c.getresponse().read().decode()
        self.assertIn('OpenRouter',page)
        self.assertNotIn('fake-credential',page)
        self.assertIn(api.session,page)
        def post(text, **fields):
            headers = {'Origin':f'http://127.0.0.1:{api.server_port}',
                       'Content-Type':'application/json','X-Sagi':api.session,**fields}
            c.request('POST','/chat',json.dumps(text), headers)
            r = c.getresponse()
            return r.status, json.loads(r.read())
        with patch.object(sagi, 'post',return_value={'choices':[{'message':{'content':'Olá'}}]}) as send:
            self.assertEqual(post({'text':'Oi'},Origin='https://example.com')[0],403)
            self.assertEqual(post({'text':'Oi'},**{'X-Sagi':'wrong'})[0],403)
            self.assertEqual(post({'text':'Oi','model':'outro'})[0],400)
            self.assertEqual(post({'text':'x'*701})[0],400)
            send.assert_not_called()
            self.assertEqual(post({'text':'Oi'}),(200,{'answer':'Olá'}))
            self.assertEqual(send.call_args.args[1]['model'],'openrouter/free')
            send.side_effect = sagi.Unavailable('sem cota')
            self.assertEqual(post({'text':'Oi'})[0],503)
            self.assertEqual(send.call_count,2)

    def test_fresh_termux_home(self):
        import tempfile
        with tempfile.TemporaryDirectory() as home:
            path = Path(home)/'.local/share/sagi/estado.sqlite3'
            self.assertEqual(sagi.increment_startup(path), 1)

    def test_offline_local_state_persists_successful_starts_only(self):
        import sqlite3, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)/'home'
            home.mkdir()
            share = home/'.local/share'
            share.mkdir(parents=True, mode=0o755)
            share.chmod(0o755)
            path = share/'sagi/estado.sqlite3'
            for expected in (1, 2):
                api = sagi.server(sagi.Provider('offline'), 0, estado_local=path)
                try:
                    self.assertEqual(api.startup_count, expected)
                    thread = threading.Thread(target=api.serve_forever, daemon=True)
                    thread.start()
                    c = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=5)
                    for route in ('/', '/index.html'):
                        c.request('GET', route)
                        response = c.getresponse()
                        page = response.read().decode()
                        self.assertEqual(response.status, 200)
                        self.assertIn('inicializações: ' + str(expected), page)
                    c.close()
                finally:
                    api.shutdown()
                    api.server_close()
            self.assertEqual(share.stat().st_mode & 0o777, 0o755)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with closing(sqlite3.connect(path)) as db, db:
                self.assertEqual(db.execute('SELECT inicializacoes FROM estado').fetchone()[0], 2)
            disabled = sagi.server(sagi.Provider('offline'), 0)
            self.assertIsNone(disabled.startup_count)
            self.assertNotIn('inicializações:', disabled.page.decode())
            disabled.server_close()
            occupied = sagi.server(sagi.Provider('offline'), 0, estado_local=path)
            with self.assertRaises(OSError):
                sagi.server(sagi.Provider('offline'), occupied.server_port, estado_local=path)
            occupied.server_close()
            with closing(sqlite3.connect(path)) as db, db:
                self.assertEqual(db.execute('SELECT inicializacoes FROM estado').fetchone()[0], 3)
            empty = share/'sagi/empty.sqlite3'
            empty.touch(mode=0o600)
            with self.assertRaises(OSError):
                sagi.increment_startup(empty)
            foreign = share/'sagi/foreign.sqlite3'
            with closing(sqlite3.connect(foreign)) as db, db:
                db.execute('CREATE TABLE estado (id INTEGER PRIMARY KEY, inicializacoes INTEGER)')
            foreign.chmod(0o600)
            original = foreign.read_bytes()
            with self.assertRaises(OSError):
                sagi.increment_startup(foreign)
            self.assertEqual(foreign.read_bytes(), original)

    def test_offline_loopback(self):
        api = sagi.server(sagi.Provider('offline'), 0)
        thread = threading.Thread(target=api.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(api.server_close)
        self.addCleanup(api.shutdown)
        c = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=5)
        c.request('GET', '/')
        page = c.getresponse().read().decode()
        self.assertIn(json.dumps('Local · sem modelo'), page)
        with patch.object(sagi, 'post') as send, patch.object(sagi.subprocess, 'run') as run:
            c.request('POST', '/chat', json.dumps({'text': 'Oi'}), {
                'Origin': f'http://127.0.0.1:{api.server_port}',
                'Content-Type': 'application/json', 'X-Sagi': api.session})
            response = c.getresponse()
            self.assertEqual(response.status, 503)
            self.assertIn('Modo local sem modelo', json.loads(response.read())['error'])
            send.assert_not_called()
            run.assert_not_called()

    def test_ollama(self):
        with patch.object(sagi, 'post',return_value={'message':{'content':'Sagi'}}) as send:
            self.assertEqual(sagi.Provider('ollama').reply('teste'),'Sagi')
            url,params,_ = send.call_args.args
            self.assertEqual(url,'http://127.0.0.1:11434/api/chat')
            self.assertEqual(params['keep_alive'],0)
            self.assertEqual(params['options']['num_thread'],2)

    def test_codex(self):
        with patch('sagi.sys.stdin.isatty',return_value=True),patch('builtins.input',side_effect=['não','SIM']),patch('sagi.subprocess.run') as run:
            with self.assertRaises(sagi.Unavailable):
                sagi.codex('teste')
            run.assert_not_called()
            run.return_value.stdout='OK'
            self.assertEqual(sagi.codex('teste 2'),'OK')
            args=run.call_args.args[0]
            self.assertIn('read-only',args)
            self.assertIn('--ignore-user-config',args)
            self.assertNotIn('teste 2',args)
            self.assertNotIn('OPENAI_API_KEY',run.call_args.kwargs['env'])
