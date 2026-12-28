"""Notas explícitas e trilha opcional de eventos. Sem cópia do banco de métricas."""
from contextlib import closing, contextmanager
from datetime import datetime, time as daytime, timedelta
import os
from pathlib import Path
import re
import sqlite3
import stat
import threading
import time

APP = 0x5341474D
KINDS = ('conversa','resumo','preferência','tarefa','decisão','configuração')
SENSITIVE = re.compile(r'(?i)(?:\b(?:senha|password|token|api[ _-]?key|chave privada|bearer)\b|nvapi-|gsk_|AIza|sk-[a-z0-9_-]{12}|[a-z0-9_-]{40})')
BROWSER_TOOLS = {'browser':'Navegador', 'search':'Busca web', 'page':'Página HTTPS', 'files':'Busca em arquivos locais'}
BROWSER_RESULTS = {
    'opened':'aba aberta; carregamento e resposta não verificados',
    'failed':'falhou', 'denied':'recusada', 'offline':'sem conexão',
    'found':'resultado encontrado', 'empty':'nenhum resultado', 'partial':'resultado parcial',
}


class Conflict(Exception):
    pass


def text(value, secrets):
    if not isinstance(value,str) or not 1 <= len(value.strip()) <= 1200 or '\0' in value:
        raise ValueError()
    value.encode('utf-8')
    if SENSITIVE.search(value) or any(key and key in value for key in secrets):
        raise ValueError()
    return value.strip()


def reference(body):
    if not isinstance(body,dict) or set(body) != {'id','revision'}:
        raise ValueError()
    if any(type(x) is not int or not 0 < x < 2**63 for x in body.values()):
        raise ValueError()
    return body['id'],body['revision']


class Memory:
    def __init__(self, state):
        self.path = Path(state).with_name('memoria.sqlite3')
        self.directory = self.path.parent.stat()
        self.identity = None
        self.lock = threading.Lock()
        self.logging = False
        self.failed = False

    @contextmanager
    def open(self):
        with self.lock:
            parent = self.path.parent.lstat()
            if not stat.S_ISDIR(parent.st_mode) or parent.st_mode & 0o077 or not os.path.samestat(self.directory,parent):
                raise OSError()
            created = False
            if self.identity is None:
                try:
                    fd = os.open(self.path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                    os.close(fd)
                    created = True
                except FileExistsError:
                    pass
            info = self.path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_nlink != 1
                    or (self.identity and not os.path.samestat(info,self.identity))):
                raise OSError()
            with closing(sqlite3.connect(self.path.resolve().as_uri()+'?mode=rw',uri=True,timeout=.3)) as db, db:
                if not os.path.samestat(info,self.path.lstat()):
                    raise OSError()
                db.row_factory = sqlite3.Row
                if created:
                    db.execute('BEGIN IMMEDIATE')
                    db.execute('PRAGMA application_id='+str(APP))
                    db.execute('''CREATE TABLE notes(id INTEGER PRIMARY KEY AUTOINCREMENT,revision INTEGER NOT NULL DEFAULT 1,
                        at INTEGER NOT NULL,kind TEXT NOT NULL,source TEXT NOT NULL,device TEXT NOT NULL,
                        text TEXT NOT NULL,result TEXT NOT NULL)''')
                    db.commit()
                if db.execute('PRAGMA application_id').fetchone()[0] != APP:
                    raise OSError()
                self.identity = info
                db.execute('PRAGMA secure_delete=ON')
                yield db

    def context(self, ref):
        with self.open() as db:
            row = db.execute("SELECT text FROM notes WHERE id=? AND revision=? AND source='você'",reference(ref)).fetchone()
            if row is None:
                raise Conflict()
            return row[0]

    def record(self, device, action, result):
        if not self.logging:
            return
        try:
            with self.open() as db:
                if not self.logging:
                    return
                db.execute("INSERT INTO notes(at,kind,source,device,text,result) VALUES(?,'atividade','sistema',?,?,?)",
                           (int(time.time()),device,action,result))
                db.execute("DELETE FROM notes WHERE source='sistema' AND id NOT IN (SELECT id FROM notes WHERE source='sistema' ORDER BY id DESC LIMIT 256)")
        except (OSError,sqlite3.Error):
            self.failed = True

    def request(self, body, secrets):
        if not isinstance(body,dict) or not isinstance(body.get('action'),str):
            raise ValueError()
        action = body['action']
        if action=='browser':
            if (set(body) != {'action','tool','outcome'}
                    or not isinstance(body['tool'],str) or body['tool'] not in BROWSER_TOOLS
                    or not isinstance(body['outcome'],str) or body['outcome'] not in BROWSER_RESULTS):
                raise ValueError()
            tool,outcome = body['tool'],body['outcome']
            allowed = ('found','empty','partial','failed','denied') if tool=='files' else ('opened','failed','denied')
            if tool in ('search','page'):
                allowed += ('offline',)
            if outcome not in allowed:
                raise ValueError()
            self.record('local',BROWSER_TOOLS[tool]+' · relatado pelo navegador',BROWSER_RESULTS[outcome])
            return {'logging':self.logging, 'failed':self.failed}
        if action=='yesterday' and set(body) != {'action'}:
            raise ValueError()
        query = ''
        with self.open() as db:
            if action=='yesterday':
                today = datetime.fromtimestamp(time.time()).date()
                start = datetime.combine(today-timedelta(days=1),daytime.min).timestamp()
                end = datetime.combine(today,daytime.min).timestamp()
                items = db.execute('SELECT * FROM notes WHERE at>=? AND at<? ORDER BY id DESC LIMIT 30',
                                   (start,end))
                return {'items':[dict(item) for item in items], 'logging':self.logging, 'failed':self.failed}
            if action=='search' and set(body)=={'action','query'} and isinstance(body['query'],str) and len(body['query'])<=100:
                query = body['query'].casefold()
            elif action=='logging' and set(body)=={'action','enabled'} and type(body['enabled']) is bool:
                self.logging = body['enabled']
            elif action=='add' and set(body)=={'action','kind','text'} and body['kind'] in KINDS:
                db.execute('BEGIN IMMEDIATE')
                if db.execute("SELECT count(*) FROM notes WHERE source='você'").fetchone()[0]>=512:
                    raise Conflict()
                db.execute("INSERT INTO notes(at,kind,source,device,text,result) VALUES(?,?,'você','local',?,?)",
                           (int(time.time()),body['kind'],text(body['text'],secrets),'pendente' if body['kind']=='tarefa' else 'anotado'))
            elif action in ('edit','delete','finish'):
                fields={'action','id','revision'}
                if set(body) != (fields|{'text'} if action=='edit' else fields):
                    raise ValueError()
                ref = reference({k:body[k] for k in ('id','revision')})
                db.execute('BEGIN IMMEDIATE')
                row=db.execute('SELECT source,kind FROM notes WHERE id=? AND revision=?',ref).fetchone()
                if not row:
                    raise Conflict()
                if action=='delete':
                    db.execute('DELETE FROM notes WHERE id=? AND revision=?',ref)
                elif row['source']!='você':
                    raise ValueError()
                elif action=='edit':
                    db.execute('UPDATE notes SET text=?,revision=revision+1 WHERE id=? AND revision=?',(text(body['text'],secrets),*ref))
                elif row['kind']=='tarefa':
                    db.execute("UPDATE notes SET result='concluída por você',revision=revision+1 WHERE id=? AND revision=?",ref)
                else:
                    raise ValueError()
            elif body!={'action':'export'}:
                raise ValueError()
            db.create_function('fold',1,str.casefold)
            items=db.execute("SELECT * FROM notes WHERE instr(fold(kind||' '||text||' '||result||' '||device),?)>0 ORDER BY id DESC LIMIT ?",
                             (query,-1 if action=='export' else 30))
            return {'items':[dict(item) for item in items], 'logging':self.logging, 'failed':self.failed}
