import os
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import memory


class Memory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)/'estado.sqlite3'
        self.memory = memory.Memory(self.state)

    def request(self, **body):
        return self.memory.request(body, ())

    def event(self, tool='browser', outcome='opened'):
        return self.request(action='browser', tool=tool, outcome=outcome)

    def rows(self):
        return self.request(action='export')['items']

    def test_disabled_browser_and_record_never_open_or_create_database(self):
        with patch.object(self.memory, 'open', side_effect=AssertionError('sem consentimento')):
            self.assertEqual(self.event(), {'logging':False, 'failed':False})
            self.memory.record('local', 'Atividade', 'falhou')
        self.assertFalse(self.memory.path.exists())
        self.assertFalse(self.state.exists())

    def test_browser_uses_record_without_nested_lock(self):
        self.request(action='logging', enabled=True)
        result = []
        errors = []

        def request():
            try:
                result.append(self.event())
            except Exception as error:
                errors.append(error)

        thread = threading.Thread(target=request, daemon=True)
        with patch.object(self.memory, 'record', wraps=self.memory.record) as record:
            thread.start()
            thread.join(2)
            self.assertFalse(thread.is_alive(), 'Memory.request bloqueou em record')
            record.assert_called_once()
        self.assertEqual(errors, [])
        self.assertEqual(result, [{'logging':True, 'failed':False}])
        row = self.rows()[0]
        self.assertEqual((row['kind'], row['source'], row['device']), ('atividade', 'sistema', 'local'))
        self.assertIn('relatado pelo navegador', row['text'])
        self.assertIn('carregamento e resposta não verificados', row['result'])
        self.assertEqual(self.memory.path.stat().st_mode & 0o777, 0o600)

    def test_all_valid_browser_outcomes_are_fixed_metadata(self):
        self.request(action='logging', enabled=True)
        expected = []
        for tool in ('browser', 'search', 'page', 'files'):
            outcomes = ('found', 'empty', 'partial', 'failed', 'denied') if tool=='files' else (
                'opened', 'failed', 'denied')
            if tool in ('search', 'page'):
                outcomes += ('offline',)
            for outcome in outcomes:
                self.assertEqual(self.event(tool, outcome), {'logging':True, 'failed':False})
                expected.append((memory.BROWSER_TOOLS[tool]+' · relatado pelo navegador',
                                 memory.BROWSER_RESULTS[outcome]))
        rows = self.rows()
        self.assertEqual([(row['text'], row['result']) for row in rows], expected[::-1])
        with self.memory.open() as db:
            self.assertEqual(db.execute('PRAGMA application_id').fetchone()[0], memory.APP)
            columns = [row['name'] for row in db.execute('PRAGMA table_info(notes)')]
        self.assertEqual(columns, ['id', 'revision', 'at', 'kind', 'source', 'device', 'text', 'result'])

    def test_browser_rejects_invalid_combinations_and_types_before_io(self):
        valid = {'action':'browser', 'tool':'browser', 'outcome':'opened'}
        invalid = [None, [], 'browser', {}, {'action':[]}, {'action':True},
                   {'action':'browser'}, {'action':'browser', 'tool':'files'},
                   {**valid, 'query':'termo privado'}, {**valid, 'url':'https://private.invalid'},
                   {**valid, 'text':'texto privado'}, {**valid, 'device':'notebook'}]
        for field in ('tool', 'outcome'):
            for value in (None, False, 1, [], {}, '', 'BROWSER', ' opened', 'opened\0'):
                invalid.append({**valid, field:value})
        for tool in ('browser', 'search', 'page', 'files'):
            outcomes = ('opened', 'offline') if tool=='files' else ('found', 'empty', 'partial')
            invalid.extend({**valid, 'tool':tool, 'outcome':outcome} for outcome in outcomes)
        invalid.append({**valid, 'outcome':'offline'})
        invalid.extend({**valid, 'tool':tool} for tool in ('editor', 'calculator', 'draft', 'shell'))
        with patch.object(self.memory, 'open', side_effect=AssertionError('validação tardia')):
            for body in invalid:
                with self.subTest(body=body), self.assertRaises(ValueError):
                    self.memory.request(body, ())
        self.assertFalse(self.memory.path.exists())

    def test_disabling_stops_all_activity_writes_and_preserves_notes(self):
        self.request(action='add', kind='decisão', text='Manter memória local.')
        self.request(action='logging', enabled=True)
        self.event('files', 'partial')
        before_rows = self.rows()
        self.request(action='logging', enabled=False)
        before = self.memory.path.read_bytes()
        with patch.object(self.memory, 'open', side_effect=AssertionError('logging desligado')):
            self.assertEqual(self.event('search', 'failed'), {'logging':False, 'failed':False})
            self.memory.record('local', 'Consulta', 'falhou')
        self.assertEqual(self.memory.path.read_bytes(), before)
        self.assertEqual(self.rows(), before_rows)
        self.assertFalse(memory.Memory(self.state).logging)

    def test_partial_and_failed_outcomes_are_not_storage_failures(self):
        self.request(action='logging', enabled=True)
        for outcome in ('partial', 'failed', 'empty'):
            self.assertEqual(self.event('files', outcome), {'logging':True, 'failed':False})
        self.assertEqual([row['result'] for row in self.rows()],
                         ['nenhum resultado', 'falhou', 'resultado parcial'])

    def test_sqlite_failure_returns_explicit_status_without_partial_write(self):
        self.request(action='logging', enabled=True)
        self.event('files', 'partial')
        before = self.rows()
        with self.memory.open() as db:
            db.execute("CREATE TRIGGER stop_prune BEFORE DELETE ON notes BEGIN SELECT RAISE(ABORT,'blocked'); END")
        # O erro após INSERT também precisa reverter a transação inteira.
        with self.memory.open() as db:
            db.executemany("INSERT INTO notes(at,kind,source,device,text,result) VALUES(0,'atividade','sistema','local','Atividade','falhou')",
                           [()]*256)
        baseline = self.rows()
        self.assertEqual(self.event('files', 'failed'), {'logging':True, 'failed':True})
        self.assertEqual(self.rows(), baseline)
        with self.memory.open() as db:
            db.execute('DROP TRIGGER stop_prune')
        self.request(action='logging', enabled=False)
        before_bytes = self.memory.path.read_bytes()
        self.assertEqual(self.event(), {'logging':False, 'failed':True})
        self.assertEqual(self.memory.path.read_bytes(), before_bytes)
        self.assertEqual(before[0]['result'], 'resultado parcial')

    def test_real_sqlite_lock_failure_does_not_record_event(self):
        self.request(action='logging', enabled=True)
        with closing(sqlite3.connect(self.memory.path)) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                self.assertEqual(self.event(), {'logging':True, 'failed':True})
            finally:
                db.rollback()
        self.assertEqual(self.rows(), [])

    def test_retention_does_not_remove_explicit_notes(self):
        self.request(action='add', kind='decisão', text='Preservar decisão.')
        self.request(action='logging', enabled=True)
        for _ in range(258):
            self.event()
        rows = self.rows()
        self.assertEqual(len(rows), 257)
        self.assertEqual(sum(row['source']=='você' for row in rows), 1)
        self.assertEqual(sum(row['source']=='sistema' for row in rows), 256)

    def test_secret_filter_covers_groq_gemini_and_configured_keys(self):
        invalid = ('gsk_unconfigured', 'prefix-GSK_unconfigured-suffix', 'AIzaUnconfigured',
                   'prefix-aizaUnconfigured-suffix', 'nvapi-unconfigured', 'sk-'+'a'*12,
                   'senha: privada', 'token = privado', 'synthetic-private-key')
        self.request(action='add', kind='preferência', text='Usar Groq ou Gemini com consentimento.')
        row = self.rows()[0]
        for secret in invalid:
            for action in ('add', 'edit'):
                body = {'action':action, 'text':secret}
                if action=='add':
                    body['kind'] = 'conversa'
                else:
                    body.update(id=row['id'], revision=row['revision'])
                with self.subTest(secret=secret, action=action), self.assertRaises(ValueError):
                    self.memory.request(body, ('synthetic-private-key',))
        self.assertEqual(self.rows(), [row])

    @unittest.skipUnless(hasattr(time, 'tzset'), 'tzset indisponível')
    def test_yesterday_uses_previous_local_calendar_day_across_clock_changes(self):
        cases = (
            ('America/New_York', (2024, 3, 11), 23),
            ('America/New_York', (2024, 11, 4), 25),
            ('America/Sao_Paulo', (2018, 11, 5), 23),
            ('UTC', (2024, 3, 1), 24),
            ('UTC', (2025, 1, 1), 24),
        )
        self.addCleanup(time.tzset)
        for zone, date, hours in cases:
            with self.subTest(zone=zone, date=date), patch.dict(os.environ, {'TZ':zone}):
                time.tzset()
                today = datetime(*date, tzinfo=ZoneInfo(zone))
                previous = today-timedelta(days=1)
                start, end = int(previous.timestamp()), int(today.timestamp())
                self.assertEqual(end-start, hours*3600)
                with self.memory.open() as db:
                    db.execute('DELETE FROM notes')
                    for at in (start-1, start, start+1, end-1, end, end+1):
                        db.execute("INSERT INTO notes(at,kind,source,device,text,result) VALUES(?,'conversa','você','local','Nota','anotado')", (at,))
                before = self.memory.path.read_bytes()
                with patch.object(memory.time, 'time', return_value=end+12*3600):
                    result = self.request(action='yesterday')
                self.assertEqual(set(result), {'items', 'logging', 'failed'})
                self.assertFalse(result['logging'])
                self.assertFalse(result['failed'])
                self.assertEqual([row['at'] for row in result['items']], [end-1, start+1, start])
                self.assertEqual(self.memory.path.read_bytes(), before)
        time.tzset()

    def test_yesterday_rejects_extra_fields_without_opening_database(self):
        with patch.object(self.memory, 'open', side_effect=AssertionError('campos extras')):
            for field in ('query', 'date', 'timezone', 'start', 'end'):
                with self.subTest(field=field), self.assertRaises(ValueError):
                    self.request(action='yesterday', **{field:'privado'})

    def test_yesterday_matches_search_shape_order_and_limit(self):
        self.assertEqual(self.request(action='yesterday'), self.request(action='search', query=''))
        with self.memory.open() as db:
            now = datetime.now()
            yesterday = (now.replace(hour=12, minute=0, second=0, microsecond=0)-timedelta(days=1)).timestamp()
            db.executemany("INSERT INTO notes(at,kind,source,device,text,result) VALUES(?,'conversa','você','local','Nota','anotado')",
                           [(int(yesterday),)]*35)
        result = self.request(action='yesterday')
        self.assertEqual(result, self.request(action='search', query=''))
        self.assertEqual(len(result['items']), 30)
        self.assertEqual([row['id'] for row in result['items']], list(range(35, 5, -1)))

    def test_review_and_revision_do_not_change_metrics_or_migrate_schema(self):
        import sagi
        api = sagi.server(sagi.Provider('offline'), 0, self.state)
        self.addCleanup(api.server_close)
        self.assertTrue(api.sample_lock.acquire(timeout=6))
        api.sample_lock.release()
        metrics = self.state.read_bytes()
        row = self.request(action='add', kind='tarefa', text='Revisar tarefa local.')['items'][0]
        with self.memory.open() as db:
            schema = db.execute("SELECT sql FROM sqlite_master ORDER BY name").fetchall()
        ref = {'id':row['id'], 'revision':row['revision']}
        edited = self.request(action='edit', text='Revisar tarefa curta.', **ref)['items'][0]
        with self.assertRaises(memory.Conflict):
            self.memory.context(ref)
        with self.assertRaises(memory.Conflict):
            self.request(action='edit', text='Revisão antiga.', **ref)
        self.assertEqual(edited['revision'], row['revision']+1)
        self.assertEqual(self.memory.context({'id':edited['id'], 'revision':edited['revision']}), edited['text'])
        before = self.memory.path.read_bytes()
        self.request(action='yesterday')
        self.request(action='search', query='REVISAR')
        self.request(action='export')
        self.assertEqual(self.memory.path.read_bytes(), before)
        self.assertEqual(self.state.read_bytes(), metrics)
        with self.memory.open() as db:
            self.assertEqual(db.execute("SELECT sql FROM sqlite_master ORDER BY name").fetchall(), schema)
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 0)
        with closing(sqlite3.connect(self.state)) as db:
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='notes'").fetchone())
            self.assertEqual(db.execute('SELECT inicializacoes FROM estado').fetchone()[0], 1)


if __name__ == '__main__':
    unittest.main()
