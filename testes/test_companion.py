import http.client
import io
import socket

import companion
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

    def test_authenticated_reconnect_updates_private_address_atomically(self):
        self.pair()
        self.pad.stop()
        old = dict(self.pad.pair, address='192.168.1.70')
        self.pad.pair = old
        self.pad.record.write_text(json.dumps(old))
        original = self.pad.record.read_bytes()
        connect = socket.create_connection
        entered, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        authenticate = self.pad.authenticate
        def delayed(channel, stream):
            entered.set()
            if not release.wait(3):
                raise TimeoutError('synthetic')
            authenticate(channel, stream)
        def loopback(address, **kwargs):
            self.assertEqual(address, ('192.168.1.71', self.pc.port))
            return connect(('127.0.0.1', self.pc.port), **kwargs)
        with patch('companion.socket.create_connection', side_effect=loopback), \
                patch.object(self.pad, 'authenticate', side_effect=delayed):
            self.pad.start('192.168.1.71')
            wait(entered.is_set)
            self.assertEqual(self.pad.record.read_bytes(), original)
            self.assertEqual(self.pad.pair, old)
            release.set()
            wait(lambda: self.pad.snapshot()['state'] == 'connected')
            updated = dict(old, address='192.168.1.71')
            self.assertEqual(self.pad.pair, updated)
            self.assertEqual(json.loads(self.pad.record.read_text()), updated)
            self.assertEqual(stat.S_IMODE(self.pad.record.stat().st_mode), 0o600)
            self.assertEqual(sorted(p.name for p in self.pad.folder.iterdir()), ['peer.json'])
            reopened = Link(self.path/'pad', port=self.pc.port)
            self.addCleanup(reopened.close)
            self.assertEqual(reopened.address, updated['address'])
            self.pad.stop()

    def test_rejected_reconnect_does_not_replace_private_address(self):
        self.pair()
        self.pad.stop()
        old = dict(self.pad.pair, address='192.168.1.70')
        self.pad.pair = old
        self.pad.record.write_text(json.dumps(old))
        original = self.pad.record.read_bytes()
        self.pc.stop(forget=True)
        self.pc.start('127.0.0.1')
        connect = socket.create_connection
        with patch('companion.socket.create_connection', side_effect=lambda _, **kw: connect(
                ('127.0.0.1', self.pc.port), **kw)):
            self.pad.start('192.168.1.71')
            wait(lambda: self.pad.snapshot()['state'] == 'rejected')
        self.assertEqual(self.pad.record.read_bytes(), original)
        self.assertEqual(self.pad.pair, old)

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
    def test_tablet_rejects_state_revival_without_new_request(self):
        with tempfile.TemporaryDirectory() as root:
            pad = Link(Path(root)/'pad')
            self.addCleanup(pad.close)
            pad.state = 'connected'
            pad.wire_id = 'a'*32
            pad.extended = True
            cases = [('draft', state, target)
                     for state in ('denied', 'expired', 'stopped', 'done', 'failed')
                     for target in ('pending', 'running', 'done') if state != target]
            cases += [('browser', state, target)
                      for state in ('denied', 'expired', 'failed', 'dispatched')
                      for target in ('pending', 'dispatched') if state != target]
            cases += [('draft', 'idle', 'done'), ('draft', 'idle', 'pending'),
                      ('draft', 'running', 'pending'), ('draft', 'running', 'denied'),
                      ('browser', 'idle', 'dispatched')]
            for tool, current, target in cases:
                with self.subTest(tool=tool, current=current, target=target):
                    pad.halt.clear()
                    pad.state, pad.tool, pad.trial.state = 'connected', tool, current
                    response = {'demo':target, 'tool':tool, 'request_id':pad.wire_id}
                    with patch('companion.send'), patch('companion.receive', return_value=response), \
                            patch.object(pad.changed, 'wait', side_effect=lambda _: pad.halt.set()):
                        with self.assertRaises(ValueError):
                            pad.exchange(io.BytesIO())
                    self.assertEqual(pad.trial.state, current)
                    self.assertEqual(pad.state, 'rejected')

    def test_private_record_replacement_preserves_previous_on_failure(self):
        with tempfile.TemporaryDirectory() as root:
            pad = Link(Path(root)/'pad')
            self.addCleanup(pad.close)
            pad.address = '192.168.1.70'
            pad.save('a'*64, 'b'*43)
            original, pair = pad.record.read_bytes(), dict(pad.pair)
            pad.address = '192.168.1.71'
            with patch('companion.os.replace', side_effect=OSError('synthetic')):
                with self.assertRaises(OSError):
                    pad.save(pair['pin'], pair['token'], replace=True)
            self.assertEqual(pad.record.read_bytes(), original)
            self.assertEqual(pad.pair, pair)
            self.assertEqual(sorted(p.name for p in pad.folder.iterdir()), ['peer.json'])
            target = Path(root)/'other.json'
            target.write_bytes(original)
            pad.record.unlink()
            pad.record.symlink_to(target)
            with self.assertRaises(OSError):
                pad.save(pair['pin'], pair['token'], replace=True)
            self.assertEqual(target.read_bytes(), original)
            pad.record.unlink()
            pad.record.write_bytes(original)
            pad.record.chmod(0o644)
            with self.assertRaises(OSError):
                pad.save(pair['pin'], pair['token'], replace=True)
            self.assertEqual(pad.record.read_bytes(), original)
            pad.record.chmod(0o600)
            altered = dict(pair, address='192.168.1.72')
            pad.record.write_text(json.dumps(altered))
            with self.assertRaises(OSError):
                pad.save(pair['pin'], pair['token'], replace=True)
            self.assertEqual(json.loads(pad.record.read_text()), altered)
            self.assertEqual(pad.pair, pair)

    def test_transition_publishes_committed_state_once(self):
        observed = []
        trial = Trial(lambda state: observed.append((state, trial.state)))
        with patch('companion.time.monotonic', return_value=100):
            trial.request()
            trial.decide('allow')
            trial.tick()
        with patch('companion.time.monotonic', return_value=106):
            trial.tick()
            trial.tick()
            trial.request()
        with patch('companion.time.monotonic', return_value=137):
            with self.assertRaises(ValueError):
                trial.decide('allow')
            trial.tick()
        self.assertEqual(observed, [(state, state) for state in
                                   ('pending', 'running', 'done', 'pending', 'expired')])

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


class Notebook(unittest.TestCase):
    setUp = Connection.setUp
    start_pair = Connection.start_pair
    pair = Connection.pair

    def request(self, tool='search', query='termo sintético'):
        self.pad.demo(tool, query)
        wait(lambda: self.pc.snapshot()['demo'] == 'pending')
        return self.pc.snapshot()['request_id']

    def test_notes_requires_exact_approval_and_reports_launch_failure(self):
        self.pair()
        calls, history = [], []
        self.pad.on_trial = lambda state, tool: history.append((state, tool))
        self.pc.launch = lambda *args: calls.append(args) or True
        for decision, launched, terminal in [('deny', True, 'denied'),
                                              ('allow', True, 'dispatched'),
                                              ('allow', False, 'failed')]:
            self.pc.launch = lambda *args: calls.append(args) or launched
            identifier = self.request('notes', '')
            self.assertNotIn('query', self.pad.snapshot())
            before = len(calls)
            with self.assertRaises(ValueError):
                self.pc.decide('allow')
            self.assertEqual(len(calls), before)
            self.pc.decide(decision, request_id=identifier)
            wait(lambda: self.pad.snapshot()['demo'] == terminal)
            self.assertIn((terminal, 'notes'), history)
            with self.assertRaises(ValueError):
                self.pc.decide('allow', request_id=identifier)
        self.assertEqual(calls, [('notes', ''), ('notes', '')])
        with self.assertRaises(ValueError):
            self.pad.demo('notes', 'documento')

    def test_final_state_inside_launch_cannot_become_success(self):
        self.pair()
        history = []
        self.pc.on_trial = lambda state, tool: history.append((state, tool))
        identifier = self.request('browser', '')
        def launch(*_):
            self.pc.trial.transition('failed')
            return True
        self.pc.launch = launch
        self.pc.decide('allow', request_id=identifier)
        self.assertEqual(self.pc.snapshot()['demo'], 'failed')
        self.assertEqual(history, [('pending', 'browser'), ('failed', 'browser')])

    def test_allow_exact_request_and_no_query_in_tablet_or_history(self):
        self.pair()
        calls, history = [], []
        self.pc.launch = lambda tool, query: calls.append((tool, query, threading.current_thread())) or True
        self.pad.on_trial = lambda state, tool: history.append((state, tool))
        request_id = self.request()
        self.assertEqual(self.pc.snapshot()['query'], 'termo sintético')
        self.assertNotIn('query', self.pad.snapshot())
        for identifier in (None, 'old'):
            with self.assertRaises(ValueError):
                self.pc.decide('allow', request_id=identifier)
        self.assertFalse(calls)
        self.pc.decide('allow', request_id=request_id)
        wait(lambda: self.pad.snapshot()['demo'] == 'dispatched')
        self.assertEqual(calls, [('search', 'termo sintético', threading.current_thread())])
        self.assertNotIn('query', self.pc.snapshot())
        with self.assertRaises(ValueError):
            self.pc.decide('allow', request_id=request_id)
        self.assertIn(('dispatched', 'search'), history)
        self.assertNotIn('termo sintético', str(history))
        self.pc.trial.started = 0
        self.assertEqual(self.pc.snapshot()['demo'], 'dispatched')

    def test_validation_before_transport(self):
        from companion import check_action, send, receive
        for tool in ('browser', 'editor', 'calculator', 'notes', 'draft'):
            check_action(tool, '')
            with self.assertRaises(ValueError):
                check_action(tool, 'argument')
        for query in ('a', 'a'*160, 'é'*160):
            check_action('search', query)
        for tool, query in [('shell',''), ([],''), ('search',None), ('search',''),
                            ('search',' x'), ('search','x '), ('search','a'*161),
                            ('search','界'*107), ('search','x\n'), ('search','x\x00'),
                            ('search','x\u202e'), ('search','x\u200b'), ('search','x\u034f'),
                            ('search','x\ufe0f'), ('search','x\u180b'), ('search','x\u17b4'),
                            ('search','x\ud800')]:
            with self.subTest(tool=tool, query=repr(query)), self.assertRaises(ValueError):
                check_action(tool, query)
        with self.assertRaises(ValueError):
            send(io.BytesIO(), {'pose':'idle', 'demo':'x'*1024})
        for raw in (b'{"demo":true,"demo":false}\n', b'{"demo":NaN}\n',
                    b'{"demo":"x"} trailing\n', b'{"demo":"\\u202e"}\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                receive(io.BytesIO(raw))
        self.pair()
        with self.assertRaises(ValueError):
            self.pad.demo('search', 'bad\nquery')
        self.assertEqual(self.pc.snapshot()['demo'], 'idle')

    def test_consecutive_deny_error_missing_launch_and_stale_confirmation(self):
        self.pair()
        history, pc_history, calls = [], [], []
        self.pad.on_trial = lambda state, tool: history.append((state, tool))
        self.pc.on_trial = lambda state, tool: pc_history.append((state, tool))
        old = None
        cases = [('browser', 'deny', None, 'denied'),
                 ('editor', 'allow', None, 'failed'),
                 ('calculator', 'allow', lambda *_: False, 'failed'),
                 ('search', 'allow', lambda *_: (_ for _ in ()).throw(RuntimeError('synthetic')), 'failed'),
                 ('browser', 'allow', lambda *args: calls.append(args) or True, 'dispatched')]
        for tool, decision, launch, terminal in cases:
            self.pc.launch = launch
            identifier = self.request(tool, 'termo sintético' if tool == 'search' else '')
            if old:
                with self.assertRaises(ValueError):
                    self.pc.decide('allow', request_id=old)
                self.assertEqual(self.pc.snapshot()['demo'], 'pending')
            self.pc.decide(decision, request_id=identifier)
            wait(lambda: self.pad.snapshot()['demo'] == terminal)
            self.assertIn((terminal, tool), history)
            self.assertIn((terminal, tool), pc_history)
            with self.assertRaises(ValueError):
                self.pc.decide(decision, request_id=identifier)
            old = identifier
        self.assertEqual(calls, [('browser', '')])
        expected = [(state, tool) for tool, _, _, terminal in cases for state in ('pending', terminal)]
        self.assertEqual(history, expected)
        self.assertEqual(pc_history, expected)

    def test_expiry_consumption_and_reentrant_callback(self):
        self.pair()
        calls = []
        self.pc.launch = lambda *args: calls.append(args) or True
        identifier = self.request('editor', '')
        with self.pc.lock:
            self.pc.trial.deadline = 0
        with self.assertRaises(ValueError):
            self.pc.decide('allow', request_id=identifier)
        self.assertEqual(self.pc.snapshot()['demo'], 'expired')
        wait(lambda: self.pad.snapshot()['demo'] == 'expired')
        self.assertFalse(calls)
        identifier = self.request('calculator', '')
        def launch(tool, query):
            with self.assertRaises(ValueError):
                self.pc.decide('allow', request_id=identifier)
            calls.append((tool, query))
            return True
        self.pc.launch = launch
        self.pc.decide('allow', request_id=identifier)
        wait(lambda: self.pad.snapshot()['demo'] == 'dispatched')
        self.assertEqual(calls, [('calculator', '')])

    def test_pending_disconnect_reconnect_and_revocation_never_replay(self):
        self.pair()
        calls, history = [], []
        self.pc.launch = lambda *args: calls.append(args) or True
        self.pad.on_trial = lambda state, tool: history.append((state, tool))
        identifier = self.request()
        self.pc.stop()
        wait(lambda: self.pad.snapshot()['demo'] == 'failed')
        self.assertNotIn('query', self.pc.snapshot())
        self.assertIn(('failed', 'search'), history)
        self.pc.start('127.0.0.1')
        wait(lambda: self.pc.snapshot()['state'] == self.pad.snapshot()['state'] == 'connected', 12)
        self.assertEqual(self.pc.snapshot()['demo'], 'idle')
        self.assertFalse(calls)
        newer = self.request('browser', '')
        self.assertNotEqual(identifier, newer)
        with self.assertRaises(ValueError):
            self.pc.decide('allow', request_id=identifier)
        self.pc.stop(forget=True)
        wait(lambda: self.pad.snapshot()['demo'] == 'failed')
        self.pc.start('127.0.0.1')
        wait(lambda: self.pad.snapshot()['state'] == 'rejected', 12)
        self.assertFalse(self.pc.snapshot()['paired'])
        self.assertFalse(calls)

    def test_disconnect_inside_launch_cannot_report_success(self):
        self.pair()
        identifier = self.request('browser', '')
        def launch(*_):
            self.pc.stop(forget=True)
            return True
        self.pc.launch = launch
        self.pc.decide('allow', request_id=identifier)
        self.assertEqual(self.pc.snapshot()['demo'], 'failed')
        wait(lambda: self.pad.snapshot()['demo'] == 'failed')

    def test_send_then_drop_fails_without_repeating(self):
        self.pair()
        calls, history = [], []
        self.pc.launch = lambda *args: calls.append(args) or True
        self.pad.on_trial = lambda state, tool: history.append((state, tool))
        real_send = companion.send
        sent = threading.Event()
        def drop(stream, message):
            real_send(stream, message)
            if threading.current_thread() is self.pad.worker and isinstance(message.get('demo'), dict):
                sent.set()
                self.pad.channel.shutdown(socket.SHUT_RDWR)
                raise ConnectionError('synthetic')
        with patch('companion.send', side_effect=drop):
            self.pad.demo('search', 'termo sintético')
            wait(sent.is_set)
            wait(lambda: self.pad.snapshot()['demo'] == 'failed')
        wait(lambda: self.pc.snapshot()['state'] == self.pad.snapshot()['state'] == 'connected', 12)
        self.assertEqual(self.pc.snapshot()['demo'], 'idle')
        self.assertFalse(calls)
        self.assertNotIn(('dispatched', 'search'), history)
        self.assertIn(('failed', 'search'), history)

    def raw_channel(self):
        channel = self.pad.ctx.wrap_socket(socket.create_connection(('127.0.0.1', self.pc.port), timeout=3))
        self.addCleanup(channel.close)
        stream = channel.makefile('rwb', buffering=0)
        self.addCleanup(stream.close)
        companion.send(stream, {'token': self.pad.pair['token']})
        self.assertEqual(companion.receive(stream), {'accepted': True})
        wait(lambda: self.pc.snapshot()['state'] == 'connected')
        return stream

    def test_invalid_tls_envelopes_never_act_or_change_pose(self):
        self.pair()
        self.pad.stop()
        wait(lambda: self.pc.snapshot()['state'] == 'listening')
        calls = []
        self.pc.launch = lambda *args: calls.append(args) or True
        base = {'tool':'search', 'query':'termo sintético', 'request_id':'a'*32}
        envelopes = [
            {'pose':'thinking', 'demo':1},
            {'pose':'thinking', 'demo':'true'},
            {'pose':'thinking', 'demo':None},
            {'pose':'thinking', 'demo':True, 'extra':True},
            {'pose':[], 'demo':True},
            {'pose':'thinking', 'demo':dict(base, query='bad\nquery')},
            {'pose':'thinking', 'demo':dict(base, query='bad\u202equery')},
            {'pose':'thinking', 'demo':dict(base, query='界'*107)},
            {'pose':'thinking', 'demo':dict(base, request_id=1)},
            {'pose':'thinking', 'demo':dict(base, tool='shell')},
            {'pose':'thinking', 'demo':dict(base, extra=True)},
        ]
        for envelope in envelopes:
            with self.subTest(envelope=envelope):
                stream = self.raw_channel()
                stream.write(json.dumps(envelope).encode()+b'\n')
                self.assertEqual(stream.readline(), b'')
                stream.close()
                wait(lambda: self.pc.snapshot()['state'] == 'listening')
                self.assertEqual(self.pc.snapshot()['demo'], 'idle')
                self.assertEqual(self.pc.snapshot()['pose'], 'idle')
        self.assertFalse(calls)

    def test_wire_duplicate_fails_closed(self):
        self.pair()
        self.pad.stop()
        wait(lambda: self.pc.snapshot()['state'] == 'listening')
        stream = self.raw_channel()
        envelope = {'pose':'idle', 'demo':{'tool':'browser', 'query':'', 'request_id':'a'*32}}
        companion.send(stream, envelope)
        self.assertEqual(companion.receive(stream)['demo'], 'pending')
        identifier = self.pc.snapshot()['request_id']
        self.pc.decide('deny', request_id=identifier)
        companion.send(stream, {'pose':'idle', 'demo':False})
        self.assertEqual(companion.receive(stream)['demo'], 'denied')
        companion.send(stream, envelope)
        self.assertEqual(stream.readline(), b'')
        wait(lambda: self.pc.snapshot()['state'] == 'listening')
        self.assertEqual(self.pc.snapshot()['demo'], 'denied')

    def test_old_notebook_rejects_new_action_without_launch(self):
        def old_exchange(stream):
            while not self.pc.halt.is_set():
                companion.receive(stream)
                companion.send(stream, {'demo':'idle'})
        self.pc.exchange = old_exchange
        self.pair()
        calls = []
        self.pc.launch = lambda *args: calls.append(args) or True
        self.pad.demo('browser', '')
        wait(lambda: self.pad.snapshot()['state'] == 'rejected')
        self.assertEqual(self.pad.snapshot()['demo'], 'failed')
        self.assertFalse(calls)

    def test_draft_legacy_wire_and_history_callback(self):
        self.pair()
        history, envelopes = [], []
        self.pad.on_trial = lambda state, tool: history.append((state, tool))
        real_send = companion.send
        def capture(stream, message):
            envelopes.append((threading.current_thread(), dict(message)))
            real_send(stream, message)
        with patch('companion.send', side_effect=capture):
            self.pad.demo()
            wait(lambda: self.pc.snapshot()['demo'] == 'pending')
            self.pc.decide('deny')
            wait(lambda: self.pad.snapshot()['demo'] == 'denied')
            self.pad.demo()
            wait(lambda: self.pc.snapshot()['demo'] == 'pending')
            self.pc.decide('allow')
            wait(lambda: self.pad.snapshot()['demo'] == 'running')
            with self.pc.lock:
                self.pc.trial.started = time.monotonic()-6
            wait(lambda: self.pad.snapshot()['demo'] == 'done')
        self.assertEqual(history, [(state, 'draft') for state in
                                  ('pending', 'denied', 'pending', 'running', 'done')])
        requests = [message for thread, message in envelopes if thread is self.pad.worker]
        replies = [message for thread, message in envelopes if thread is self.pc.worker]
        self.assertTrue(any(message['demo'] is True for message in requests))
        self.assertTrue(all(set(message) == {'pose', 'demo'} and type(message['demo']) is bool
                            for message in requests))
        self.assertTrue(replies)
        self.assertTrue(all(set(message) == {'demo'} for message in replies))


    def test_unicode_limit_and_partial_serialization(self):
        self.pair()
        calls = []
        self.pc.launch = lambda *args: calls.append(args) or True
        identifier = self.request('search', 'é'*160)
        self.pc.decide('allow', request_id=identifier)
        wait(lambda: self.pad.snapshot()['demo'] == 'dispatched')
        self.assertEqual(calls, [('search', 'é'*160)])
        class Partial(io.BytesIO):
            def write(self, data):
                return super().write(data[:3])
        stream = Partial()
        companion.send(stream, {'value':'é'*160})
        stream.seek(0)
        self.assertEqual(companion.receive(stream), {'value':'é'*160})
        boundary = io.BytesIO()
        companion.send(boundary, {'x':'a'*1014})
        self.assertEqual(len(boundary.getvalue()), companion.MAX_ENVELOPE)
        with self.assertRaises(ValueError):
            companion.send(io.BytesIO(), {'x':'a'*1015})
        with self.assertRaises(ValueError):
            companion.receive(io.BytesIO(b'{"x":"'+b'a'*1024+b'"}\n'))

    def test_new_request_during_inflight_legacy_poll(self):
        self.pair()
        entered, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        real_receive = companion.receive
        def delayed(stream):
            if threading.current_thread() is self.pad.worker and not entered.is_set():
                entered.set()
                if not release.wait(3):
                    raise TimeoutError('synthetic')
            return real_receive(stream)
        with patch('companion.receive', side_effect=delayed):
            self.pad.send_pose('thinking')
            wait(entered.is_set)
            self.pad.demo('browser', '')
            release.set()
            wait(lambda: self.pc.snapshot()['demo'] == 'pending')
            self.assertEqual(self.pad.snapshot()['state'], 'connected')
            identifier = self.pc.snapshot()['request_id']
            self.pc.decide('deny', request_id=identifier)
            wait(lambda: self.pad.snapshot()['demo'] == 'denied')

    def test_network_transition_cannot_launch(self):
        self.pair()
        calls, blocked = [], threading.Event()
        self.pc.launch = lambda *args: calls.append(args) or True
        def history(state, tool):
            if state == 'pending':
                try:
                    self.pc.decide('allow', request_id=self.pc.request_id)
                except ValueError:
                    blocked.set()
        self.pc.on_trial = history
        identifier = self.request('editor', '')
        self.assertTrue(blocked.is_set())
        self.assertFalse(calls)
        self.pc.decide('allow', request_id=identifier)
        wait(lambda: self.pad.snapshot()['demo'] == 'dispatched')
        self.assertEqual(calls, [('editor', '')])
