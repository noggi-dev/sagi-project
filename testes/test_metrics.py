import http.client
import json
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sagi


class Metrics(unittest.TestCase):
    def api(self, path=None):
        obj = sagi.server(sagi.Provider('offline'), 0, estado_local=path)
        if path:
            self.assertTrue(obj.sample_lock.acquire(timeout=6))
            obj.sample_lock.release()
        t = threading.Thread(target=obj.serve_forever, daemon=True)
        t.start()
        self.addCleanup(obj.server_close)
        self.addCleanup(obj.shutdown)
        return obj

    def request(self, obj, headers=None):
        c = http.client.HTTPConnection('127.0.0.1', obj.server_port, timeout=5)
        self.addCleanup(c.close)
        c.request('GET', '/metrics', headers=headers or {})
        r = c.getresponse()
        return r.status, r.headers, r.read()

    def test_no_state_uses_plain_server_and_never_collects(self):
        obj = self.api()
        self.assertIs(type(obj), sagi.ThreadingHTTPServer)
        status, _, _ = self.request(obj)
        self.assertEqual(status, 404)

    def test_contract_and_auth(self):
        with tempfile.TemporaryDirectory() as d:
            obj = self.api(Path(d)/'state.sqlite3')
            h = {'Host': f'127.0.0.1:{obj.server_port}', 'X-Sagi': obj.session}
            self.assertEqual(self.request(obj)[0], 403)
            self.assertEqual(self.request(obj, {**h, 'Origin': 'https://bad.invalid'})[0], 403)
            status, headers, raw = self.request(obj, h)
            self.assertEqual(status, 200)
            self.assertEqual(headers['Cache-Control'], 'no-store')
            body = json.loads(raw)
            self.assertEqual(set(body), {'uptime_s','cpu_s','rss_kib','history_ok','samples'})
            self.assertEqual(len(body['samples']), 1)
            self.assertEqual(body['samples'][0]['start'], 1)

    def test_recovers_sampling_after_sleep_or_missing_table(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'state.sqlite3'
            obj = self.api(path)
            with closing(sqlite3.connect(path)) as db:
                db.execute('DROP TABLE metric_samples')
            self.assertTrue(sagi.collect_sample(obj))
            if hasattr(time, 'CLOCK_BOOTTIME'):
                with patch.object(sagi.time, 'clock_gettime', return_value=obj.metrics_next + 900), \
                     patch.object(sagi, 'scheduled_sample') as sample:
                    obj.service_actions()
                    obj.service_actions()
                    sample.assert_called_once_with(obj)

    def test_periodic_and_retention(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'state.sqlite3'
            obj = self.api(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('DELETE FROM metric_samples')
            with patch.object(sagi, 'read_metrics', return_value=(2., .5, 100, 55, 42.3, 'charging')):
                self.assertTrue(sagi.collect_sample(obj))
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute('SELECT battery_pct,temp_c,status FROM metric_samples ORDER BY rowid DESC LIMIT 1').fetchone(), (55,42.3,'charging'))
                with closing(sqlite3.connect(path)) as db, db:
                    db.executemany('INSERT INTO metric_samples(at,start,uptime_s,cpu_s) VALUES (?,1,0,0)', [(i,) for i in range(10000,10290)])
                self.assertTrue(sagi.collect_sample(obj))
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM metric_samples').fetchone()[0], 288)


    def test_foreign_same_table_replacement_and_removed_db_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.sqlite3'; obj=self.api(path)
            foreign=Path(d)/'foreign.sqlite3'
            with closing(sqlite3.connect(foreign)) as db, db:
                db.execute('CREATE TABLE metric_samples(at INTEGER)')
                db.execute('PRAGMA application_id=123')
            foreign.chmod(0o600); original=foreign.read_bytes()
            obj.state_path=foreign; obj.state_identity=(foreign.stat().st_dev,foreign.stat().st_ino)
            self.assertFalse(sagi.collect_sample(obj))
            self.assertEqual(foreign.read_bytes(), original)
            obj.state_path.unlink()
            self.assertFalse(sagi.collect_sample(obj))

    def test_existing_database_migration_preserves_counter(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.sqlite3'; self.assertEqual(sagi.increment_startup(p),1)
            obj=self.api(p)
            with closing(sqlite3.connect(p)) as db:
                self.assertEqual(db.execute('SELECT inicializacoes FROM estado').fetchone()[0],2)
                self.assertEqual(db.execute('PRAGMA application_id').fetchone()[0],sagi.STATE_APPLICATION_ID)

    def test_battery_json_success_and_timeout_retry(self):
        response = type('Result', (), {'stdout': '{"percentage":77,"temperature":38.2,"status":"Charging"}'})()
        with patch.object(Path, 'is_file', return_value=True), patch.object(sagi.subprocess, 'Popen') as popen:
            child = popen.return_value
            child.communicate.return_value = (response.stdout, '')
            child.returncode = 0
            self.assertEqual(sagi.read_metrics(0)[3:], (77, 38.2, 'charging'))

        with patch.object(Path, 'is_file', return_value=True), patch.object(sagi.subprocess, 'Popen') as popen:
            child = popen.return_value
            child.communicate.side_effect = [sagi.subprocess.TimeoutExpired('battery', 5), ('', ''), ('{"percentage":76,"temperature":38,"status":"Full"}', '')]
            child.returncode = 0
            with patch.object(sagi.os, 'killpg') as killpg:
                self.assertEqual(sagi.read_metrics(0)[3:], (None, None, None))
                killpg.assert_called_once_with(child.pid, 9)
            self.assertEqual(sagi.read_metrics(0)[3:], (76, 38, 'full'))


if __name__ == '__main__': unittest.main()
