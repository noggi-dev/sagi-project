import http.client
import json
from pathlib import Path
import stat
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from companion import Link, private_address, Trial
import sagi


def wait(check, seconds=7):
    deadline = time.monotonic()+seconds
    while not check():
        if time.monotonic() > deadline:
            raise AssertionError('O estado esperado não foi alcançado')
        time.sleep(.04)


class Connection(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name)
        self.pc = Link(self.path/'pc', desktop=True, port=0)
        self.addCleanup(self.pc.close)
        self.pc.start('127.0.0.1')
        self.pad = Link(self.path/'pad', port=self.pc.port)
        self.addCleanup(self.pad.close)

    def start_pair(self):
        self.pad.start('127.0.0.1')
        wait(lambda: self.pad.snapshot()['code'] and self.pc.snapshot()['code'])
        code = self.pc.snapshot()['code']
        self.assertRegex(code, r'^\d{3} \d{3} \d{3}$')
        self.assertEqual(self.pad.snapshot()['code'], code)
        self.assertFalse(self.pad.snapshot()['paired'])
        return code

    def pair(self):
        code = self.start_pair()
        self.pc.approve(code)
        self.assertNotEqual(self.pc.snapshot()['state'], 'connected')
        self.pad.approve(code)
        wait(lambda: self.pc.snapshot()['state'] == self.pad.snapshot()['state'] == 'connected')

    def test_tls_persistence_disconnect_reconnect_revoke(self):
        self.pair()
        self.assertEqual(stat.S_IMODE(self.pad.record.stat().st_mode), 0o600)
        self.assertNotIn(self.pad.pair['token'], json.dumps(self.pad.snapshot()))
        self.pad.send_pose('thinking')
        wait(lambda: self.pc.snapshot()['pose'] == 'thinking')
        with self.assertRaises(ValueError):
            self.pad.send_pose('shell')
        with self.assertRaises(ValueError):
            self.pad.action({'action':'demo'})
        self.pad.demo()
        wait(lambda: self.pc.snapshot()['demo'] == 'pending')
        self.pc.decide('allow')
        self.assertEqual(self.pc.snapshot()['demo'], 'running')
        self.pc.stop()
        wait(lambda: self.pad.snapshot()['state'] != 'connected')
        self.assertNotEqual(self.pc.snapshot()['demo'], 'running')
        self.pc.start('127.0.0.1')
        wait(lambda: self.pc.snapshot()['state'] == self.pad.snapshot()['state'] == 'connected', 12)
        self.assertEqual(self.pc.snapshot()['demo'], 'idle')
        self.pad.stop()
        other = Link(self.path/'pad', port=self.pc.port)
        self.addCleanup(other.close)
        other.start('127.0.0.1')
        wait(lambda: other.snapshot()['state'] == 'connected')
        self.pc.stop(forget=True)
        self.assertFalse(self.pc.record.exists())
        self.pc.start('127.0.0.1')
        wait(lambda: other.snapshot()['state'] == 'rejected', 12)
        self.assertFalse(self.pc.snapshot()['paired'])
        other.stop(forget=True)
        self.assertFalse(other.record.exists())

    def test_refusal_timeout_and_wrong_code(self):
        code = self.start_pair()
        with self.assertRaises(ValueError):
            self.pc.approve(code+'0')
        self.pc.stop()
        wait(lambda: self.pad.snapshot()['state'] == 'rejected')
        self.assertFalse(self.pad.record.exists())
        self.pc.start('127.0.0.1')
        with patch('companion.PAIR_SECONDS', .4):
            self.start_pair()
            wait(lambda: not self.pad.snapshot()['code'])
            self.assertFalse(self.pc.snapshot()['paired'])
            with self.assertRaises(ValueError):
                self.pad.approve(code)

    def test_wrong_certificate_never_receives_token(self):
        self.pair()
        self.pad.stop()
        self.pc.stop()
        impostor = Link(self.path/'other', desktop=True, port=self.pc.port)
        self.addCleanup(impostor.close)
        impostor.start('127.0.0.1')
        with patch('companion.send') as send:
            self.pad.start('127.0.0.1')
            wait(lambda: self.pad.snapshot()['state'] == 'rejected')
            send.assert_not_called()
        self.assertTrue(self.pad.snapshot()['paired'])
        self.assertFalse(impostor.snapshot()['paired'])

    def test_discovery_only_suggests_private_sender(self):
        from companion import candidate, BEACON
        self.assertEqual(candidate(BEACON,'192.168.1.77'),'192.168.1.77')
        for data,host in ((b'other','192.168.1.77'),(BEACON,'8.8.8.8'),(BEACON,'127.0.0.1')):
            self.assertIsNone(candidate(data,host))
        with patch('companion.discover',return_value=['192.168.1.77']):
            result=self.pad.action({'action':'discover'})
            self.assertFalse(result['paired'])
            self.assertEqual(result['state'],'disconnected')
            self.assertEqual(result['candidates'],['192.168.1.77'])
        self.pair()
        with self.assertRaises(ValueError):
            self.pad.action({'action':'discover'})

    def test_missing_notebook(self):
        self.pc.stop()
        self.pad.start('127.0.0.1')
        wait(lambda: self.pad.snapshot()['state'] == 'unavailable')
        self.assertFalse(self.pad.snapshot()['paired'])

    def test_panel_requires_session_and_private_literal(self):
        with sagi.server(sagi.Provider('offline'), 0, link=self.pad) as api:
            threading.Thread(target=api.serve_forever, daemon=True).start()
            try:
                origin = f'http://127.0.0.1:{api.server_port}'
                headers = {'Origin': origin, 'X-Sagi': api.session, 'Content-Type': 'application/json'}
                def call(action, **extra):
                    conn = http.client.HTTPConnection('127.0.0.1', api.server_port, timeout=3)
                    conn.request('POST','/device',json.dumps(action),{**headers, **extra})
                    res = conn.getresponse()
                    res.read()
                    conn.close()
                    return res.status
                self.assertEqual(call({'action':'demo'}, Origin='https://outside.invalid'),403)
                self.assertEqual(call({'action':'demo'}, **{'X-Sagi':'bad'}),403)
                self.assertEqual(call({'action':'demo'}),400)
                for address in ('127.0.0.1','localhost','0.0.0.0','169.254.169.254','8.8.8.8','10.0.0.1:80'):
                    self.assertEqual(call({'action':'connect','address':address}),400)
                self.assertEqual(private_address('192.168.1.10'), '192.168.1.10')
            finally:
                api.shutdown()


class Permission(unittest.TestCase):
    def test_denial_expiry_stop_one_use(self):
        demo = Trial()
        for decision, state in [('deny','denied'),('allow','running')]:
            demo.request()
            demo.decide(decision)
            self.assertEqual(demo.state, state)
        demo.decide('stop')
        self.assertEqual(demo.state,'stopped')
        with self.assertRaises(ValueError):
            demo.decide('allow')
        demo.request()
        demo.deadline = 0
        with self.assertRaises(ValueError):
            demo.decide('allow')
        self.assertEqual(demo.state,'expired')
