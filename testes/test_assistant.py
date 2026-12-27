import http.client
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
            result = json.loads(r.read())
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
