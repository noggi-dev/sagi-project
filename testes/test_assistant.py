import http.client
import io
import json
import os
import subprocess
import sys
import time
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sagi


class Assistant(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)/'private'/'estado.sqlite3'
        with patch.dict(os.environ, GROQ_API_KEY='synthetic-private-groq', GEMINI_API_KEY='synthetic-private-gemini',
                        OPENROUTER_API_KEY='synthetic-private-router'):
            self.api = sagi.server(sagi.Provider('offline'), 0, self.state)
        threading.Thread(target=self.api.serve_forever, daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)

    def request(self, path, data=None, code=200, label=None):
        host = '127.0.0.1:'+str(self.api.server_port)
        h = {'Origin':'http://'+host, 'X-Sagi':self.api.session,'Content-Type':'application/json',
             'X-Sagi-Provider': label or self.api.provider.label}
        c = http.client.HTTPConnection(host,timeout=5)
        try:
            c.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),h)
            r = c.getresponse()
            raw = r.read()
            result = json.loads(raw) if r.getheader('Content-Type', '').startswith('application/json') else raw.decode()
            self.assertEqual(r.status,code,result)
            self.assertNotIn('synthetic-private',json.dumps(result))
            return result
        finally:
            c.close()

    def test_multiple_models_gate_and_remove(self):
        for mode, model, host in [('groq','test-v1','api.groq.com'),('gemini','gemini-test','generativelanguage.googleapis.com'),('openrouter','vendor/model:free','openrouter.ai')]:
            config={'mode':mode,'model':model}
            with patch.object(sagi,'post',return_value={'choices':[{'message':{'content':'simulado'}}]}) as send:
                self.request('/profiles',dict(config,action='add'))
                self.request('/settings',dict(config,trial_confirmed=False),400)
                self.request('/settings',dict(config,trial_confirmed=True))
                send.assert_not_called()
                self.request('/profiles',dict(config,action='remove'),409)
                data=self.request('/profiles',{'action':'test'})
                self.assertTrue(data['status']['ok'])
                self.assertGreaterEqual(data['status']['ms'],0)
                self.assertIn(host,send.call_args.args[0])
                self.assertEqual(send.call_args.args[1]['model'],model)
                self.assertEqual(send.call_args.args[1]['messages'][0]['content'],sagi.PERSONA)
                self.assertNotIn('synthetic-private',self.api.page.decode())
                self.request('/settings',{'mode':'offline'})
                self.request('/profiles',dict(config,action='remove'))
                send.assert_called_once()

    def test_paid_and_untrusted_models_blocked(self):
        with patch.object(sagi,'post') as send:
            for mode,model in [('openai','gpt-test'),('openrouter','vendor/paid'),('groq','https://elsewhere'),('gemini','../bad'),('ollama','model:cloud')]:
                self.request('/settings',{'mode':mode,'model':model,'trial_confirmed':True},400)
            self.request('/profiles',{'action':'test'},400)
            send.assert_not_called()

    def test_credentials_rejected_before_saving_or_applying_models(self):
        secret = 'synthetic-private-nvidia'
        self.request('/settings/key', {'key':secret})
        secrets = [secret, *self.api.keys.values()]
        original = self.api.provider
        page = self.api.page
        with patch.object(sagi, 'post') as send:
            for secret in secrets:
                for mode in ('groq','gemini','openrouter','nvidia'):
                    for model in (secret, 'prefix-'+secret+'-suffix', 'vendor/'+secret,
                                  'vendor/'+secret+':free', 'nvidia/'+secret):
                        with self.subTest(mode=mode,model=model):
                            self.request('/profiles', {'action':'add','mode':mode,'model':model},400)
                            self.request('/settings', {'mode':mode,'model':model,'trial_confirmed':True},400)
                            self.assertIs(self.api.provider, original)
                            self.assertEqual(self.api.page, page)
                            for path in ('/profiles','/settings','/','/index.html'):
                                self.assertNotIn(secret, json.dumps(self.request(path)))
                            self.assertNotIn(secret, self.api.page.decode())
            send.assert_not_called()
        self.assertFalse(any(self.api.profiles.values()))

    def test_unconfigured_credential_prefixes_rejected_in_models(self):
        secrets = ('nvapi-unconfigured', 'gsk_unconfigured', 'AIzaUnconfigured',
                   'sk-unconfigured', 'sk-or-unconfigured', 'SK-OR-unconfigured')
        for secret in secrets:
            for mode, model in (('groq',secret),('gemini','prefix-'+secret+'-suffix'),
                                ('openrouter','vendor/'+secret+':free'),('nvidia','nvidia/'+secret)):
                with self.subTest(mode=mode,model=model):
                    for path, body in (('/profiles', {'action':'add','mode':mode,'model':model}),
                                       ('/settings', {'mode':mode,'model':model,'trial_confirmed':True})):
                        self.assertNotIn(secret, json.dumps(self.request(path,body,400)))
                    for path in ('/profiles','/settings','/','/index.html'):
                        self.assertNotIn(secret, json.dumps(self.request(path)))
                    self.assertNotIn(secret, self.api.page.decode())
        self.assertEqual(self.api.provider.mode, 'offline')
        self.assertFalse(any(self.api.profiles.values()))

    def test_key_replacement_cannot_reclassify_saved_or_applied_model_as_secret(self):
        original = self.api.private_key
        secret = 'synthetic-future-credential'
        for model in (secret, 'prefix-'+secret+'-suffix'):
            config = {'mode':'groq','model':model}
            self.request('/profiles', dict(config,action='add'))
            self.request('/settings/key', {'key':secret},400)
            self.assertEqual(self.api.private_key, original)
            self.request('/profiles', dict(config,action='remove'))
            self.request('/settings', dict(config,trial_confirmed=True))
            self.request('/settings/key', {'key':secret},400)
            self.assertEqual(self.api.private_key, original)
            self.request('/settings', {'mode':'offline'})
        self.request('/settings/key', {'key':secret})
        self.assertEqual(self.api.private_key, secret)
        for path in ('/profiles','/settings','/','/index.html'):
            self.assertNotIn(secret, json.dumps(self.request(path)))
        self.assertNotIn(secret, self.api.page.decode())

    def test_model_validation_blocks_environment_and_explicit_credentials(self):
        for mode, model in (('groq','llama-3.3-70b-versatile'),('gemini','gemini-2.0-flash'),
                            ('gemini','models/gemini-2.0-flash'),('openrouter','vendor/model:free'),
                            ('nvidia',sagi.NVIDIA_MODEL),('ollama',sagi.MODELS[0])):
            self.assertEqual(sagi.validate_model(mode,model), model)
        secret = 'synthetic-explicit-credential'
        with self.assertRaises(ValueError) as error:
            sagi.Provider('groq', 'prefix-'+secret+'-suffix', key=secret)
        self.assertNotIn(secret, str(error.exception))
        for variable in ('GROQ_API_KEY','GEMINI_API_KEY','OPENROUTER_API_KEY','NVIDIA_API_KEY'):
            with patch.dict(os.environ, {variable:secret}):
                with self.assertRaises(ValueError) as error:
                    sagi.validate_model('gemini', 'prefix-'+secret+'-suffix')
                self.assertNotIn(secret, str(error.exception))
        for secret in ('sk-or-unconfigured', 'synthetic-cli-credential'):
            stderr = io.StringIO()
            with patch.dict(os.environ, {'OPENROUTER_API_KEY':'synthetic-router-credential',
                                         'GROQ_API_KEY':secret}), patch.object(
                    sys, 'argv', ['sagi.py','openrouter','--modelo','vendor/'+secret+':free']), patch(
                    'sys.stderr', stderr), patch.object(sagi, 'server') as serve:
                with self.assertRaises(SystemExit) as error:
                    sagi.main()
                self.assertEqual(error.exception.code, 2)
                self.assertNotIn(secret, stderr.getvalue())
                serve.assert_not_called()

    def test_no_implicit_fallback(self):
        self.request('/settings',{'mode':'groq','model':'model','trial_confirmed':True})
        with patch.object(sagi,'post',side_effect=sagi.Unavailable('Limite atingido.')) as send:
            self.request('/chat',{'text':'teste'},503)
            self.request('/chat',{'text':'teste','local_retry':True},400)
            self.request('/profiles',{'action':'fallback','enabled':True})
            self.request('/chat',{'text':'teste'},503)
            self.assertEqual(send.call_count,2)
            self.assertFalse(self.request('/profiles')['status']['ok'])
        with patch.object(sagi,'post',return_value={'message':{'content':'local'}}) as send:
            self.request('/chat',{'text':'teste','local_retry':True})
            self.assertEqual(send.call_args.args[0],sagi.LOCAL)
            self.assertEqual(self.api.provider.mode,'groq')

    def test_private_memory_revision_and_context(self):
        import sqlite3
        from contextlib import closing
        data={'action':'add','kind':'preferência','text':'Prefiro respostas concisas em português.'}
        row=self.request('/memory',data)['items'][0]
        path=self.state.with_name('memoria.sqlite3')
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        self.assertEqual(self.request('/memory',{'action':'search','query':'PORTUGUÊS'})['items'][0],row)
        self.assertEqual(self.request('/memory',{'action':'export'})['items'],[row])
        for text in ('senha: abc','token = xxx','nvapi-'+'a'*42,'synthetic-private-groq'):
            self.request('/memory',dict(data,text=text),400)
        self.request('/settings',{'mode':'gemini','model':'gemini-test','trial_confirmed':True})
        ref={'id':row['id'],'revision':row['revision']}
        with patch.object(sagi,'post',return_value={'choices':[{'message':{'content':'simulado'}}]}) as send:
            self.request('/chat',{'text':'olá'})
            self.assertNotIn(row['text'],str(send.call_args))
            self.request('/chat',{'text':'olá','memory':ref})
            self.assertIn(row['text'],send.call_args.args[1]['messages'][-1]['content'])
            self.assertEqual(send.call_args.args[1]['messages'][0]['content'],sagi.PERSONA)
            edit={**ref,'action':'edit','text':'Prefiro listas.'}
            current=self.request('/memory',edit)['items'][0]
            self.request('/memory',edit,409)
            self.request('/chat',{'text':'olá','memory':ref},409)
            self.assertEqual(send.call_count,2)
        self.request('/memory',{**ref,'action':'delete'},409)
        self.request('/memory',{**ref,'revision':current['revision'],'action':'delete'})
        self.assertFalse(self.request('/memory',{'action':'export'})['items'])
        with closing(sqlite3.connect(self.state)) as db:
            self.assertFalse(db.execute("select 1 from sqlite_master where name='notes'").fetchone())

    def test_history_only_metadata_after_opt_in(self):
        self.request('/chat',{'text':'teste secreto'},503)
        self.assertFalse(self.request('/memory',{'action':'export'})['items'])
        self.request('/memory',{'action':'logging','enabled':True})
        self.request('/chat',{'text':'pergunta com credencial'},503)
        self.request('/memory',{'action':'logging','enabled':False})
        self.request('/chat',{'text':'outro'},503)
        rows=self.request('/memory',{'action':'export'})['items']
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['result'],'falhou')
        self.assertNotIn('credencial',str(rows))
        self.assertEqual(rows[0]['source'],'sistema')
        self.request('/memory',{'action':'edit','id':rows[0]['id'],'revision':1,'text':'concluído'},400)

    def test_no_foreign_memory_overwrite(self):
        target=self.state.with_name('memoria.sqlite3'); target.symlink_to(self.state)
        self.request('/memory',{'action':'export'},503)
        self.assertTrue(target.is_symlink())

    def test_sandbox_one_shot_and_real_history(self):
        self.request('/memory',{'action':'logging','enabled':True})
        action={'action':'propose','tool':'sample'}
        proposal=self.request('/tools', action)
        self.assertFalse(self.request('/memory',{'action':'export'})['items'])
        approval={'action':'allow','ticket':proposal['ticket']}
        self.request('/tools',{**approval,'path':'/etc'},400)
        self.request('/tools',{**approval,'action':'deny'})
        self.request('/tools',approval,409)
        proposal=self.request('/tools',action)
        with patch('sagi.elapsed_clock',return_value=10**12):
            self.request('/tools',dict(approval,ticket=proposal['ticket']),409)
        proposal=self.request('/tools',action)
        approved=dict(approval,ticket=proposal['ticket'])
        result=self.request('/tools',approved)
        self.assertIn('exemplo.txt',result['result'])
        self.assertEqual(set(result),{'result'})
        self.request('/tools',approved,409)
        rows=self.request('/memory',{'action':'export'})['items']
        self.assertEqual([i['result'] for i in rows],['executada','expirada','recusada'])
        self.assertNotIn('Conteúdo do exemplo',str(rows))

    def test_proposal_cannot_execute_or_grant_remote_access(self):
        self.request('/settings',{'mode':'groq','model':'test','trial_confirmed':True})
        body={'action':'suggest','text':'leia o exemplo'}
        with patch.object(sagi,'post',return_value={'choices':[{'message':{'content':'sample; delete'}}]}):
            self.request('/tools',body,400)
        with patch.object(sagi,'post',return_value={'choices':[{'message':{'content':'sample'}}]}):
            proposal=self.request('/tools',body)
        self.assertIn('ticket',proposal)
        self.assertNotIn('result',proposal)
        self.request('/tools',{'action':'propose','tool':'shell'},400)
        self.request('/tools',{'action':'propose','tool':'draft'},409)

    def test_revoked_session_cannot_dispatch_old_draft(self):
        from unittest.mock import Mock
        peer=Mock(lock=threading.RLock())
        peer.snapshot.return_value={'state':'connected'}
        self.api.link=peer
        offer=self.request('/tools',{'action':'propose','tool':'draft'})
        peer.channel=object()
        self.request('/tools',{'action':'allow','ticket':offer['ticket']},409)
        peer.demo.assert_not_called()

    def test_expired_search_preview_clears_without_request_and_preserves_newer_ticket(self):
        peer = Mock(lock=threading.RLock())
        peer.snapshot.return_value = {'state':'connected'}
        self.api.link = peer
        self.request('/memory', {'action':'logging', 'enabled':True})
        query = 'termo sintético expirado'
        body = {'action':'propose', 'tool':'search', 'query':query}
        self.request('/tools', body)
        first = self.api.pending_tool
        self.request('/tools', body)
        latest = self.api.pending_tool
        self.api.shutdown()
        self.api.pending_tool = first
        with patch.object(sagi, 'elapsed_clock', return_value=first[2]), patch.object(
                sagi, 'scheduled_sample') as sample:
            with self.api.gate:
                self.api.service_actions()
                self.assertIs(self.api.pending_tool, first)
            def replace_ticket(blocking):
                self.assertFalse(blocking)
                self.api.pending_tool = latest
                return True
            with patch.object(self.api, 'gate') as gate:
                gate.acquire.side_effect = replace_ticket
                self.api.service_actions()
                gate.release.assert_called_once_with()
            self.assertIs(self.api.pending_tool, latest)
            sample.assert_not_called()
        with patch.object(sagi, 'elapsed_clock', return_value=latest[2]-.001):
            self.api.service_actions()
            self.assertIs(self.api.pending_tool, latest)
        with patch.object(sagi, 'elapsed_clock', return_value=latest[2]):
            self.api.service_actions()
            self.api.service_actions()
        self.assertIsNone(self.api.pending_tool)
        rows = self.api.memory.request({'action':'export'}, [])['items']
        self.assertEqual([row['result'] for row in rows], ['expirada'])
        for value in (query, first[0], latest[0]):
            self.assertNotIn(value, json.dumps(rows))
            self.assertNotIn(value.encode(), self.api.memory.path.read_bytes())
        peer.demo.assert_not_called()

    def test_notebook_preview_expires_without_local_state_or_metrics(self):
        peer = Mock()
        with sagi.server(sagi.Provider('offline'), 0, link=peer) as api:
            api.pending_tool = ('ticket', 'search', 10, object(), 'termo sintético expirado')
            with patch.object(sagi, 'elapsed_clock', return_value=10), patch.object(
                    sagi, 'scheduled_sample') as sample:
                api.service_actions()
                self.assertIsNone(api.pending_tool)
                sample.assert_not_called()
            peer.demo.assert_not_called()


class NotebookTools(unittest.TestCase):
    request = Assistant.request
    tools = ('browser', 'search', 'editor', 'calculator', 'notes', 'draft')
    query = 'termo sintético reservado α'

    def setUp(self):
        from companion import Link
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        self.state = folder/'private'/'estado.sqlite3'
        self.pc = Link(folder/'pc', desktop=True, port=0)
        self.addCleanup(self.pc.close)
        self.pad = Link(folder/'pad', port=0)
        self.addCleanup(self.pad.close)
        with patch.dict(os.environ, GROQ_API_KEY='synthetic-private-groq', GEMINI_API_KEY='synthetic-private-gemini',
                        OPENROUTER_API_KEY='synthetic-private-router', NVIDIA_API_KEY='synthetic-private-nvidia'):
            self.api = sagi.server(sagi.Provider('offline'), 0, self.state, self.pad)
        threading.Thread(target=self.api.serve_forever, daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        self.pc.launch = Mock(return_value=True)

    def wait(self, check):
        deadline = time.monotonic()+8
        while not check():
            if time.monotonic() >= deadline:
                self.fail('O estado esperado não foi alcançado')
            time.sleep(.04)

    def connect(self):
        self.pc.start('127.0.0.1')
        self.pad.port = self.pc.port
        self.pad.start('127.0.0.1')
        self.wait(lambda: self.pc.snapshot()['code'] and self.pad.snapshot()['code'])
        code = self.pc.snapshot()['code']
        self.pc.approve(code)
        self.pad.approve(code)
        self.wait(lambda: self.pc.snapshot()['state'] == self.pad.snapshot()['state'] == 'connected')

    def propose(self, tool, code=200):
        body = {'action':'propose', 'tool':tool}
        if tool == 'search':
            body['query'] = self.query
        return self.request('/tools', body, code)

    def test_notebook_explicit_approval_and_results_all_tools(self):
        self.connect()
        self.request('/memory', {'action':'logging', 'enabled':True})
        identifiers = set()
        with patch.object(sagi, 'invoke') as model:
            for tool in (*self.tools, 'search'):
                with self.subTest(tool=tool):
                    offer = self.propose(tool)
                    self.assertEqual(offer['device'], 'notebook')
                    self.assertIn('aprovação no notebook', offer['scope'])
                    if tool == 'search':
                        self.assertIn(self.query, offer['scope'])
                        self.assertIn('DuckDuckGo', offer['scope'])
                    if tool == 'notes':
                        self.assertIn('Gnote', offer['scope'])
                        self.assertIn('sem ler', offer['scope'])
                    self.pc.launch.assert_not_called()
                    identifiers.add(offer['ticket'])
                    approval = {'action':'allow', 'ticket':offer['ticket']}
                    previous_id = self.request('/device')['request_id']
                    result = self.request('/tools', approval)
                    self.assertIn('Aguarde autorização', result['result'])
                    self.assertRegex(result['request_id'], r'^[a-f0-9]{32}$')
                    self.assertEqual(result['request_id'], self.request('/device')['request_id'])
                    self.assertNotEqual(result['request_id'], previous_id)
                    self.assertNotIn(result['request_id'], identifiers)
                    identifiers.add(result['request_id'])
                    self.request('/tools', approval, 409)
                    self.wait(lambda: self.pc.snapshot()['demo'] == 'pending')
                    preview = self.pc.snapshot()
                    self.assertEqual(preview['tool'], tool)
                    self.assertEqual(preview['query'], self.query if tool == 'search' else '')
                    self.assertNotIn('query', self.request('/device'))
                    self.pc.launch.assert_not_called()
                    self.pc.decide('allow', request_id=preview['request_id'])
                    expected = 'running' if tool == 'draft' else 'dispatched'
                    self.wait(lambda: self.request('/device')['demo'] == expected)
                    if tool == 'draft':
                        self.pc.launch.assert_not_called()
                        self.pc.decide('stop', request_id=preview['request_id'])
                        self.wait(lambda: self.pad.snapshot()['demo'] == 'stopped')
                    else:
                        self.pc.launch.assert_called_once_with(tool, self.query if tool == 'search' else '')
                    self.pc.launch.reset_mock()
            model.assert_not_called()
        rows = self.request('/memory', {'action':'export'})['items']
        self.assertNotIn(self.query, json.dumps(rows))
        stored = self.api.memory.path.read_bytes()
        self.assertNotIn(self.query.encode(), stored)
        for identifier in identifiers:
            self.assertNotIn(identifier, json.dumps(rows))
            self.assertNotIn(identifier.encode(), stored)
        self.assertFalse(any('http' in row['text'] for row in rows))
        for name in ('Navegador', 'Busca web', 'Editor', 'Calculadora', 'Gnote', 'Rascunho'):
            self.assertTrue(any(name in row['text'] for row in rows), name)
        self.assertTrue(any('encaminhado' in row['result'] for row in rows))

    def test_validation_suggest_gate_and_single_use_permissions(self):
        self.connect()
        for tool in self.tools:
            if tool != 'search':
                self.request('/tools', {'action':'propose', 'tool':tool, 'query':''}, 400)
        for body in ({'action':'propose', 'tool':'search'},
                     {'action':'propose', 'tool':'search', 'query':self.query, 'device':'notebook'},
                     {'action':'propose', 'tool':'shell'}):
            self.request('/tools', body, 400)
        for query in ('', ' space', 'space ', 'a\nb', 'a\u200bb', 'a\u034fb', 'a'*161,
                      '界'*107, '\ud800', 3, None):
            self.request('/tools', {'action':'propose', 'tool':'search', 'query':query}, 400)
        for query in ('a', 'á'*160, '界'*106):
            self.request('/tools', {'action':'propose', 'tool':'search', 'query':query})
        self.request('/settings', {'mode':'groq','model':'test','trial_confirmed':True})
        for tool in self.tools:
            if tool == 'draft':
                continue
            with patch.object(sagi, 'invoke', return_value=tool):
                self.request('/tools', {'action':'suggest', 'text':'ação sintética'}, 400)
            self.assertIsNone(self.api.pending_tool)
        first = self.propose('search')
        second = self.propose('notes')
        self.request('/tools', {'action':'allow', 'ticket':first['ticket']}, 409)
        with self.api.gate:
            self.request('/tools', {'action':'allow', 'ticket':second['ticket']}, 409)
        self.request('/tools', {'action':'allow', 'ticket':second['ticket'], 'query':self.query}, 400)
        denied = self.request('/tools', {'action':'deny', 'ticket':second['ticket']})
        self.assertEqual(set(denied), {'result'})
        self.request('/tools', {'action':'allow', 'ticket':second['ticket']}, 409)
        offer = self.propose('search')
        with patch.object(sagi, 'elapsed_clock', return_value=10**12):
            self.request('/tools', {'action':'allow', 'ticket':offer['ticket']}, 409)
        self.pc.launch.assert_not_called()

    def test_http_session_and_channel_revocation(self):
        self.connect()
        host = '127.0.0.1:'+str(self.api.server_port)
        headers = {'Origin':'http://'+host, 'X-Sagi':self.api.session,
                   'Content-Type':'application/json', 'X-Sagi-Provider':self.api.provider.label}
        offer = self.propose('search')
        approval = {'action':'allow', 'ticket':offer['ticket']}
        for replacement in ({'Origin':'https://outside.invalid'}, {'X-Sagi':'bad'},
                            {'Content-Type':'text/plain'}, {'Host':'outside.invalid'}):
            c = http.client.HTTPConnection(host, timeout=5)
            try:
                c.request('POST', '/tools', json.dumps(approval), {**headers, **replacement})
                response = c.getresponse()
                self.assertEqual(response.status, 403, response.read())
            finally:
                c.close()
        self.request('/tools', approval, 409, label='outdated provider')
        self.pc.launch.assert_not_called()
        channel = self.pad.channel
        self.pad.stop()
        self.pad.start('127.0.0.1')
        self.wait(lambda: self.pad.snapshot()['state'] == 'connected')
        self.assertIsNot(self.pad.channel, channel)
        self.request('/tools', approval, 409)
        self.request('/tools', approval, 409)
        self.pc.launch.assert_not_called()

    def test_private_history_offline_denied_failure_and_observed_states(self):
        for tool in self.tools:
            self.propose(tool, 409)
        self.assertFalse(self.request('/memory', {'action':'export'})['items'])
        self.request('/memory', {'action':'logging', 'enabled':True})
        for tool in self.tools:
            self.propose(tool, 409)
        rows = self.request('/memory', {'action':'export'})['items']
        self.assertEqual(len(rows), len(self.tools))
        self.assertTrue(all(row['result'] == 'desconectado' for row in rows))
        self.connect()
        for tool in self.tools:
            offer = self.propose(tool)
            self.request('/tools', {'action':'deny', 'ticket':offer['ticket']})
        for tool, decision, outcome in (('search', 'deny', 'denied'), ('notes', 'allow', 'failed')):
            self.pc.launch.return_value = False
            offer = self.propose(tool)
            self.request('/tools', {'action':'allow', 'ticket':offer['ticket']})
            self.wait(lambda: self.pc.snapshot()['demo'] == 'pending')
            self.pc.decide(decision, request_id=self.pc.snapshot()['request_id'])
            self.wait(lambda: self.pad.snapshot()['demo'] == outcome)
        self.api.link.on_trial('done', 'draft')
        self.api.link.on_trial('expired', 'calculator')
        rows = self.request('/memory', {'action':'export'})['items']
        self.assertTrue(any(row['result'] == 'recusada' for row in rows))
        self.assertTrue(any(row['result'] == 'recusado' for row in rows))
        self.assertTrue(any('falhou' in row['result'] for row in rows))
        self.assertTrue(any(row['result'] == 'concluído na janela' for row in rows))
        self.assertTrue(any(row['result'] == 'expirado' for row in rows))
        self.assertNotIn(self.query, json.dumps(rows))
        self.assertNotIn(self.query.encode(), self.api.memory.path.read_bytes())

    def test_dispatch_error_does_not_claim_no_action_or_retry(self):
        self.connect()
        self.request('/memory', {'action':'logging', 'enabled':True})
        offer = self.propose('search')
        original = self.pad.demo
        def lost_after_send(*args, **kwargs):
            original(*args, **kwargs)
            raise OSError(self.query)
        with patch.object(self.pad, 'demo', side_effect=lost_after_send) as dispatch:
            result = self.request('/tools', {'action':'allow', 'ticket':offer['ticket']}, 409)
            self.request('/tools', {'action':'allow', 'ticket':offer['ticket']}, 409)
            dispatch.assert_called_once()
        self.assertNotIn(self.query, json.dumps(result))
        self.assertNotIn('request_id', result)
        self.assertIn('não confirmado', result['error'])
        self.assertNotIn('Nenhuma ação', result['error'])
        self.assertNotIn('nada aconteceu', result['error'].lower())
        self.assertNotIn(self.query, json.dumps(self.request('/memory', {'action':'export'})))
        self.pc.launch.assert_not_called()

    def test_isolated_import_and_standalone_mode(self):
        code = '''import http.client, importlib.util, json, threading
from pathlib import Path
spec = importlib.util.spec_from_file_location('sagi', %r)
sagi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sagi)
with sagi.server(sagi.Provider('offline'), 0) as api:
    threading.Thread(target=api.serve_forever, daemon=True).start()
    host = '127.0.0.1:'+str(api.server_port)
    headers = {'Origin':'http://'+host, 'X-Sagi':api.session,
               'Content-Type':'application/json', 'X-Sagi-Provider':api.provider.label}
    assert 'companion' not in __import__('sys').modules
    for body, expected in (({'action':'propose','tool':'sample'}, 200),
                           ({'action':'propose','tool':'search','query':'sintético'}, 409)):
        connection = http.client.HTTPConnection(host, timeout=5)
        connection.request('POST','/tools',json.dumps(body),headers)
        response = connection.getresponse()
        assert response.status == expected, (response.status, response.read())
        response.read()
        connection.close()
    api.shutdown()
print('standalone isolado: OK')
''' % str(sagi.ROOT/'sagi.py')
        result = subprocess.run([sys.executable, '-I', '-B', '-c', code], cwd=self.state.parent,
                                text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('standalone isolado: OK', result.stdout)
