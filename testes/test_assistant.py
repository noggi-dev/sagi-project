import http.client
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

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
        self.assertIn('exemplo.txt',self.request('/tools',approved)['result'])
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
