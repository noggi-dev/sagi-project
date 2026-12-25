"""Sagi 0.3. Ponte local de texto, um provedor por processo. Python 3.10+."""
import argparse
import getpass
import json
import os
from pathlib import Path
import secrets
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
PERSONA = ("Você é Sagi, companheira digital curiosa e bem-humorada. Responda em "
           "português do Brasil, em até quatro frases curtas. Você só recebe texto. "
           "Não use ferramentas, não abra arquivos e não finja executar ações.")
MODELS = ('qwen3:0.6b', 'qwen3:1.7b', 'qwen3:4b')
ROUTER = 'https://openrouter.ai/api/v1/chat/completions'
LOCAL = 'http://127.0.0.1:11434/api/chat'


class Unavailable(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def post(url, payload, headers):
    req = urllib.request.Request(url, json.dumps(payload).encode(),
                                 {'Content-Type': 'application/json', **headers})
    http = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with http.open(req, timeout=90) as response:
            return json.loads(response.read(512000))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise Unavailable('Limite atingido. Tente mais tarde. Não troquei de provedor.')
        if exc.code in (401, 403):
            raise Unavailable('Acesso recusado. Confira a chave e os modelos permitidos.')
        if exc.code == 404 and url == LOCAL:
            raise Unavailable('Modelo ausente. Baixe o modelo selecionado no Ollama.')
        raise Unavailable(f'Provedor indisponível (HTTP {exc.code}).')
    except (OSError, ValueError):
        raise Unavailable('Verifique o Ollama local.' if url == LOCAL else
                          'Confira a internet e a disponibilidade do serviço gratuito.')


def codex(text):
    # Nenhuma autorização é inferida do que o modelo ou o navegador dizem.
    if not sys.stdin.isatty():
        raise Unavailable('O Codex exige confirmação em um terminal interativo.')
    print('Pergunta para o Codex (usa a cota da conta ChatGPT):', ascii(text))
    if input('Aprovar somente esta pergunta? Digite SIM: ').strip() != 'SIM':
        raise Unavailable('Pergunta recusada no notebook.')
    with tempfile.TemporaryDirectory(prefix='sagi-') as temp:
        env = {k: v for k, v in os.environ.items()
               if k in ('PATH', 'HOME', 'USER', 'CODEX_HOME', 'LANG', 'TMPDIR',
                        'XDG_RUNTIME_DIR', 'DBUS_SESSION_BUS_ADDRESS', 'SYSTEMROOT',
                        'USERPROFILE', 'APPDATA', 'LOCALAPPDATA')}
        args = ['codex', 'exec', '--sandbox', 'read-only', '--ephemeral',
                '--ignore-user-config', '--skip-git-repo-check',
                '-c', 'forced_login_method="chatgpt"', '-c', 'web_search="disabled"', '-']
        try:
            done = subprocess.run(args, input=PERSONA+'\nPergunta técnica: '+text,
                                  cwd=temp, env=env, capture_output=True, text=True,
                                  timeout=120, check=True)
        except (OSError, subprocess.SubprocessError):
            raise Unavailable('Confira o login ChatGPT, a cota e a versão do Codex CLI.')
        return done.stdout


class Provider:
    def __init__(self, mode, model='qwen3:1.7b', key=None):
        if mode not in ('ollama', 'openrouter', 'codex', 'offline') or model not in MODELS:
            raise ValueError('Configuração não permitida.')
        self.mode, self.model, self.key = mode, model, key
        self.label = {'ollama': 'Ollama · '+model, 'openrouter': 'OpenRouter · gratuito',
                      'codex': 'Codex · confirmar no notebook', 'offline': 'Local · sem modelo'}[mode]

    def reply(self, text):
        if self.mode == 'offline':
            raise Unavailable('Modo local sem modelo: perguntas livres não estão disponíveis sem um modelo configurado.')
        messages = [{'role': 'system', 'content': PERSONA}, {'role': 'user', 'content': text}]
        if self.mode == 'ollama':
            result = post(LOCAL, dict(model=self.model, messages=messages, stream=False,
                                      think=False, keep_alive=0,
                                      options=dict(num_ctx=2048, num_predict=240, num_thread=2)), {})
            return result['message']['content']
        if self.mode == 'openrouter':
            if not self.key:
                raise Unavailable('Chave ausente.')
            result = post(ROUTER, dict(model='openrouter/free', messages=messages,
                                        max_tokens=320, stream=False),
                          {'Authorization': 'Bearer '+self.key})
            return result['choices'][0]['message']['content']
        return codex(text)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def send_data(self, status, data, kind='application/json'):
        if isinstance(data, dict):
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', kind+'; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; connect-src 'self'; "
                         "script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                         "frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get('Host') in self.server.hosts

    def do_GET(self):
        if not self.local() or self.path not in ('/', '/index.html'):
            return self.send_data(404, {})
        self.send_data(200, self.server.page, 'text/html')

    def do_POST(self):
        if (not self.local() or self.path != '/chat'
                or self.headers.get('Origin') != 'http://'+self.headers['Host']
                or self.headers.get('X-Sagi') != self.server.session
                or self.headers.get_content_type() != 'application/json'):
            return self.send_data(403, {'error': 'Reabra a página no servidor atual.'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 6000:
                raise ValueError()
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or set(body) != {'text'} or not isinstance(body['text'], str):
                raise ValueError()
            text = body['text'].strip()
            if not 1 <= len(text) <= 700:
                raise ValueError()
            text.encode('utf-8')
        except (ValueError, RecursionError):
            return self.send_data(400, {'error': 'Envie de 1 a 700 caracteres.'})
        if not self.server.gate.acquire(False):
            return self.send_data(409, {'error': 'Há uma pergunta em andamento.'})
        try:
            answer = self.server.provider.reply(text)
            if not isinstance(answer, str) or not answer.strip():
                raise Unavailable('O provedor não retornou texto.')
            self.send_data(200, {'answer': answer.strip()[:1800]})
        except Unavailable as exc:
            self.send_data(503, {'error': str(exc)})
        except (KeyError, IndexError, ValueError, TypeError, EOFError):
            self.send_data(502, {'error': 'Resposta inválida ou terminal fechado.'})
        finally:
            self.server.gate.release()


STATE_APPLICATION_ID = 0x53414749


def increment_startup(path):
    path = Path(path)
    for directory in (path.parent.parent.parent, path.parent.parent):
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
            raise OSError('Pasta de estado local insegura.')
    try:
        path.parent.mkdir(mode=0o700)
    except FileExistsError:
        pass
    info = path.parent.lstat()
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
        raise OSError('Pasta de estado local insegura.')
    if path.parent.stat().st_mode & 0o077:
        raise OSError('Pasta de estado local deve ser privada.')
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        created = True
    except FileExistsError:
        created = False
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
            raise OSError('Banco de estado local inseguro.')
        if info.st_mode & 0o077 or info.st_size == 0:
            raise OSError('Banco de estado local vazio ou não privado.')
    connection = sqlite3.connect(path)
    try:
        app_id = connection.execute('PRAGMA application_id').fetchone()[0]
        if created:
            connection.execute('PRAGMA application_id = ' + str(STATE_APPLICATION_ID))
        elif app_id != STATE_APPLICATION_ID:
            raise OSError('Banco existente não pertence à Sagi.')
        connection.execute('CREATE TABLE IF NOT EXISTS estado (id INTEGER PRIMARY KEY CHECK (id = 1), inicializacoes INTEGER NOT NULL)')
        connection.execute('INSERT INTO estado (id, inicializacoes) VALUES (1, 1) ON CONFLICT(id) DO UPDATE SET inicializacoes = inicializacoes + 1')
        connection.commit()
        return connection.execute('SELECT inicializacoes FROM estado WHERE id = 1').fetchone()[0]
    finally:
        connection.close()


def server(provider, port=8765, estado_local=None):
    template = (ROOT/'index.html').read_text(encoding='utf-8')
    http = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    try:
        http.startup_count = increment_startup(estado_local) if estado_local else None
    except BaseException:
        http.server_close()
        raise
    http.hosts = {f'{h}:{http.server_port}' for h in ('localhost', '127.0.0.1')}
    http.provider, http.gate = provider, threading.Lock()
    http.session = secrets.token_hex(20)
    http.page = template.replace("const backend=''; // SAGI_PROVIDER",
                                 'const backend='+json.dumps(provider.label)+';').replace(
                                     "'X-Sagi':'1'", "'X-Sagi':'"+http.session+"'")
    if http.startup_count is not None:
        http.page = http.page.replace("$('server').textContent='Página servida localmente';",
                                      "$('server').textContent=" + json.dumps(
                                          'Página servida localmente · inicializações: ' + str(http.startup_count), ensure_ascii=False) + ';')
    http.page = http.page.encode()
    return http


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('modo', choices=['ollama','openrouter','codex','offline'])
    parser.add_argument('--modelo', choices=MODELS, default=MODELS[1])
    parser.add_argument('--estado-local', action='store_true')
    args = parser.parse_args()
    if args.estado_local and args.modo != 'offline':
        parser.error('--estado-local só está disponível com offline.')
    key = None
    if args.modo == 'openrouter':
        key = os.getenv('OPENROUTER_API_KEY') or getpass.getpass('Chave OpenRouter (oculta): ').strip()
        if not key:
            parser.error('Informe a chave.')
    provider = Provider(args.modo, args.modelo, key)
    estado_local = Path.home()/'.local/share/sagi/estado.sqlite3' if args.estado_local else None
    with server(provider, estado_local=estado_local) as http:
        print('Sagi em http://127.0.0.1:8765 ·', provider.label, '· Ctrl+C para sair.')
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
