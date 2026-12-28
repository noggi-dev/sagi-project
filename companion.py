"""Canal opcional de presença. Não transporta conteúdo da conversa ou chaves de API."""
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import secrets
import re
import socket
import ssl
import stat
import subprocess
import tempfile
import threading
import time
import unicodedata

PORT = 8787
GROUP = ('239.255.83.71',8788)
BEACON = b'SAGI-DESKTOP/1'
PAIR_SECONDS = 90
POSES = ('idle', 'listening', 'thinking', 'responding', 'sleep', 'happy', 'surprised', 'curious')
NETWORKS = tuple(map(ipaddress.ip_network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')))
DRAFT = 'Olá, Sagi! Este rascunho existe só nesta janela.'
TOOLS = ('draft', 'browser', 'search', 'editor', 'calculator', 'notes')
STATES = ('idle', 'pending', 'denied', 'running', 'expired', 'stopped', 'done', 'dispatched', 'failed')
MAX_ENVELOPE = 1024


def printable(value):
    return (isinstance(value, str) and all(
        char.isprintable() and unicodedata.category(char)[0] != 'C'
        and ord(char) not in (0x034f, 0x115f, 0x1160, 0x17b4, 0x17b5, 0x180f, 0x2800, 0x3164, 0xffa0)
        and not 0x180b <= ord(char) <= 0x180d
        and not 0xfe00 <= ord(char) <= 0xfe0f
        and not 0xe0100 <= ord(char) <= 0xe01ef for char in value))


def check_action(tool, query):
    if not isinstance(tool, str) or tool not in TOOLS or not isinstance(query, str):
        raise ValueError('Ação inválida.')
    if tool != 'search':
        if query != '':
            raise ValueError('Ação sem argumentos.')
    elif (not 1 <= len(query) <= 160 or not printable(query)
          or query != query.strip() or len(query.encode('utf-8')) > 320):
        raise ValueError('Termo inválido.')


def check_strings(value):
    if isinstance(value, str):
        if not printable(value):
            raise ValueError('Envelope inválido.')
    elif isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError('Envelope inválido.')
            check_strings(key)
            check_strings(item)
    elif isinstance(value, list):
        for item in value:
            check_strings(item)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Campo duplicado.')
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError('Constante inválida.')


def private_address(value):
    if isinstance(value, str) and any(ipaddress.IPv4Address(value) in network for network in NETWORKS):
        return value
    raise ValueError('Use o IPv4 da rede privada.')


def candidate(data, address):
    if data == BEACON:
        try:
            return private_address(address)
        except ValueError:
            return None


def discover():
    # O datagrama não estabelece identidade; só o IP de origem é aproveitado.
    found = set()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp:
        udp.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        udp.bind(GROUP)
        udp.setsockopt(socket.IPPROTO_IP,socket.IP_ADD_MEMBERSHIP,
                       socket.inet_aton(GROUP[0])+socket.inet_aton('0.0.0.0'))
        deadline = time.monotonic()+2.6
        for _ in range(64):
            udp.settimeout(max(.01,deadline-time.monotonic()))
            try:
                data,(address,_) = udp.recvfrom(64)
            except TimeoutError:
                break
            if candidate(data,address):
                found.add(address)
            if time.monotonic() >= deadline or len(found)>=6:
                break
    return sorted(found)


class Trial:
    """Autorização de uso único para um texto fixo dentro da própria janela."""
    def __init__(self, on_change=None):
        self.on_change = on_change
        self.state = 'idle'
        self.deadline = 0
        self.started = 0

    def transition(self, state):
        if self.state == state:
            return
        self.state = state
        if self.on_change:
            self.on_change(state)

    def request(self):
        if self.state in ('pending', 'running'):
            raise ValueError()
        self.deadline = time.monotonic()+30
        self.transition('pending')

    def tick(self):
        now = time.monotonic()
        if self.state == 'pending' and now >= self.deadline:
            self.transition('expired')
        if self.state == 'running' and now-self.started >= 6:
            self.transition('done')

    def decide(self, action):
        self.tick()
        if self.state == 'pending' and action in ('allow', 'deny'):
            self.started = time.monotonic()
            self.transition('running' if action == 'allow' else 'denied')
        elif self.state == 'running' and action == 'stop':
            self.transition('stopped')
        else:
            raise ValueError()


def tls_context(folder, desktop):
    role = ssl.PROTOCOL_TLS_SERVER if desktop else ssl.PROTOCOL_TLS_CLIENT
    ctx = ssl.SSLContext(role)
    # tls-unique não está definido para TLS 1.3. Não reutilizar sessões.
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    ctx.options |= ssl.OP_NO_TICKET
    ctx.set_ciphers('ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-ECDSA-AES128-GCM-SHA256')
    if not desktop:
        # A identidade é verificada por comparação nas duas telas e depois por pin.
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    key, cert = folder/'identity.key', folder/'identity.pem'
    if not key.exists() and not cert.exists():
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt',
                            'ec_paramgen_curve:prime256v1', '-nodes', '-days', '3650',
                            '-subj', '/CN=Sagi', '-keyout', tmp+'/key', '-out', tmp+'/cert'],
                           timeout=10, check=True, capture_output=True)
            os.link(tmp+'/key', key)
            os.link(tmp+'/cert', cert)
    if key.is_symlink() or cert.is_symlink() or key.stat().st_mode & 0o077:
        raise OSError('Identidade local insegura')
    ctx.load_cert_chain(cert, key)
    return ctx


def send(stream, message):
    if not isinstance(message, dict):
        raise ValueError('Envelope inválido.')
    check_strings(message)
    data = json.dumps(message, ensure_ascii=False, allow_nan=False).encode('utf-8')+b'\n'
    if len(data) > MAX_ENVELOPE:
        raise ValueError('Envelope muito grande.')
    # Arquivos de socket sem buffer podem aceitar apenas parte do envelope.
    offset = 0
    while offset < len(data):
        count = stream.write(data[offset:])
        if not isinstance(count, int) or count <= 0:
            raise ConnectionError()
        offset += count


def receive(stream):
    data = stream.readline(MAX_ENVELOPE+1)
    if len(data) > MAX_ENVELOPE or not data.endswith(b'\n'):
        raise ValueError('Envelope incompleto ou muito grande.')
    result = json.loads(data, object_pairs_hook=unique_fields, parse_constant=invalid_constant)
    if not isinstance(result, dict):
        raise ValueError('Envelope inválido.')
    check_strings(result)
    return result


class Link:
    def __init__(self, folder, desktop=False, port=PORT):
        self.folder = Path(folder)
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.folder.is_symlink() or self.folder.stat().st_mode & 0o077:
            raise OSError('A pasta de pareamento deve ser privada.')
        self.desktop = desktop
        self.port = port
        self.record = self.folder/'peer.json'
        self.pair = None
        if self.record.is_symlink():
            raise OSError('Registro inválido.')
        if self.record.exists():
            mode = self.record.stat().st_mode
            if not stat.S_ISREG(mode) or mode & 0o077:
                raise OSError('Registro não privado.')
            self.pair = json.loads(self.record.read_text())
            if (not isinstance(self.pair, dict) or set(self.pair) != {'address','pin','token'}
                    or not all(isinstance(v,str) for v in self.pair.values())
                    or not re.fullmatch('[A-Za-z0-9_-]{43}',self.pair['token'])
                    or not re.fullmatch('' if desktop else '[a-f0-9]{64}',self.pair['pin'])):
                raise ValueError('Registro inválido.')
        self.lock = threading.RLock()
        self.worker = self.listener = self.channel = None
        self.halt = threading.Event()
        self.changed = threading.Event()
        self.address = self.pair['address'] if self.pair else ''
        self.state = 'disconnected'
        self.on_trial = None
        self.launch = None
        self.lookup = threading.Lock()
        self.announce_until = 0
        self.reset_session()

    def reset_session(self, preserve=False):
        if preserve and self.trial.state in ('pending', 'running'):
            self.trial.transition('stopped' if self.tool == 'draft' else 'failed')
        self.code = ''
        self.approved = False
        self.deadline = 0
        self.pose = 'idle'
        self.pose_until = 0
        if not preserve:
            self.trial = Trial(self.publish_trial)
            self.tool = 'draft'
        self.query = ''
        self.request_id = secrets.token_hex(16)
        self.wire_id = ''
        self.seen_requests = set()
        self.extended = False
        self.demo_requested = False
        self.executing = False

    def publish_trial(self, state):
        if state != 'pending':
            self.query = ''
        if self.on_trial and state != 'idle':
            try:
                self.on_trial(state, self.tool)
            except Exception:
                # Falha do histórico não concede autorização nem repete execução.
                pass
        self.changed.set()

    def snapshot(self):
        with self.lock:
            if self.desktop:
                self.trial.tick()
            if self.pose_until < time.monotonic():
                self.pose = 'idle'
            result = {'state': self.state, 'paired': bool(self.pair), 'address': self.address,
                      'name': ('Tablet Sagi' if self.desktop else 'Sagi · Notebook Linux') if self.pair else '',
                      'code': self.code, 'confirmed': self.approved, 'pose': self.pose,
                      'demo': self.trial.state, 'started': self.trial.started,
                      'tool': self.tool, 'request_id': self.request_id}
            if self.desktop and self.trial.state == 'pending':
                result['query'] = self.query
            return result

    def save(self, pin, token, replace=False):
        if self.folder.is_symlink() or self.folder.stat().st_mode & 0o077:
            raise OSError('A pasta de pareamento deve ser privada.')
        if replace:
            private_address(self.address)
            mode = self.record.lstat().st_mode
            if (not stat.S_ISREG(mode) or mode & 0o077
                    or json.loads(self.record.read_text()) != self.pair):
                raise OSError('Registro não privado ou alterado.')
        record = {'address': self.address, 'pin': pin, 'token': token}
        with tempfile.NamedTemporaryFile(mode='w', dir=self.folder, delete=False) as f:
            try:
                json.dump(record, f)
                f.flush()
                os.fsync(f.fileno())
                if replace:
                    os.replace(f.name, self.record)
                else:
                    os.link(f.name, self.record)
            finally:
                if os.path.exists(f.name):
                    os.unlink(f.name)
        self.pair = record

    def start(self, address, announce=False):
        if address != '127.0.0.1':
            private_address(address)
        with self.lock:
            if self.worker and self.worker.is_alive():
                raise ValueError('Conexão já ativa.')
            self.address = address
            self.ctx = tls_context(self.folder, self.desktop)
            if self.desktop:
                self.listener = socket.create_server((address, self.port), backlog=2)
                self.port = self.listener.getsockname()[1]
                self.listener.settimeout(.6)
            self.halt = threading.Event()
            self.changed.clear()
            self.reset_session()
            self.state = 'listening' if self.desktop else 'searching'
            self.announce_until = time.monotonic()+PAIR_SECONDS if self.desktop and announce else 0
            self.worker = threading.Thread(target=self.run, args=(self.halt,), daemon=True)
            self.worker.start()

    def stop(self, forget=False):
        with self.lock:
            self.halt.set()
            self.announce_until = 0
            self.changed.set()
            if self.listener:
                self.listener.close()
            if self.channel:
                try:
                    self.channel.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            self.state = 'disconnected'
            self.reset_session(preserve=True)
            if forget:
                self.record.unlink(missing_ok=True)
                self.pair = None
                self.address = ''
            worker = self.worker
        if worker:
            worker.join(timeout=1)

    def close(self):
        self.stop()

    def approve(self, code):
        with self.lock:
            if not self.code or self.code != code or time.monotonic() >= self.deadline:
                raise ValueError('Código inválido ou expirado.')
            self.approved = True
            self.changed.set()

    def demo(self, tool='draft', query=''):
        check_action(tool, query)
        with self.lock:
            if self.desktop or self.state != 'connected' or self.demo_requested or self.trial.state in ('pending','running'):
                raise ValueError()
            self.tool, self.query = tool, query
            self.request_id = secrets.token_hex(16)
            self.wire_id = self.request_id
            self.extended = self.extended or tool != 'draft'
            self.demo_requested = True
            self.trial.request()

    def decide(self, action, request_id=None):
        with self.lock:
            if (not self.desktop or self.state != 'connected' or self.halt.is_set()
                    or threading.current_thread() is self.worker):
                raise ValueError()
            self.trial.tick()
            if ((self.tool != 'draft' or request_id is not None)
                    and (not isinstance(request_id, str) or request_id != self.request_id)):
                raise ValueError('Pedido desatualizado.')
            if self.tool == 'draft':
                self.trial.decide(action)
                return
            if self.trial.state != 'pending' or self.executing or action not in ('allow', 'deny'):
                raise ValueError('Pedido inativo.')
            if action == 'deny':
                self.trial.transition('denied')
                return
            tool, query = self.tool, self.query
            check_action(tool, query)
            identifier = self.request_id
            # Consome antes do callback, inclusive se ele falhar ou tentar reentrar.
            self.executing = True
            try:
                dispatched = callable(self.launch) and self.launch(tool, query) is True
            except Exception:
                dispatched = False
            self.executing = False
            if (dispatched and self.state == 'connected' and not self.halt.is_set()
                    and self.request_id == identifier and self.trial.state == 'pending'):
                self.trial.transition('dispatched')
            elif self.request_id == identifier and self.trial.state == 'pending':
                self.trial.transition('failed')

    def send_pose(self, pose):
        with self.lock:
            if pose not in POSES or self.desktop or self.state != 'connected':
                raise ValueError()
            self.pose = pose
            self.pose_until = time.monotonic()+12
            self.changed.set()

    def action(self, body):
        action = body.get('action')
        if body == {'action':'discover'}:
            if self.desktop or self.state not in ('disconnected','unavailable','rejected') or not self.lookup.acquire(False):
                raise ValueError()
            try:
                found = discover()
                return dict(self.snapshot(),candidates=found)
            finally:
                self.lookup.release()
        if action == 'connect' and set(body) == {'action','address'}:
            self.start(private_address(body['address']))
        elif action == 'confirm' and set(body) == {'action','code'}:
            self.approve(body['code'])
        elif action == 'pose' and set(body) == {'action','pose'}:
            self.send_pose(body['pose'])
        elif action in ('disconnect','forget') and len(body)==1:
            self.stop(action == 'forget')
        else:
            raise ValueError()
        return self.snapshot()

    def advertise(self):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp:
            udp.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_TTL,1)
            udp.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_IF,socket.inet_aton(self.address))
            udp.sendto(BEACON,GROUP)

    def run(self, halt):
        next_beacon = 0
        while not halt.is_set():
            try:
                if self.desktop:
                    if next_beacon <= time.monotonic() < self.announce_until:
                        try:
                            self.advertise()
                        except OSError:
                            self.announce_until = 0
                        next_beacon = time.monotonic()+1
                    try:
                        raw, (host, _) = self.listener.accept()
                    except TimeoutError:
                        continue
                    if host != '127.0.0.1' and not any(ipaddress.IPv4Address(host) in n for n in NETWORKS):
                        raw.close()
                        continue
                else:
                    raw = socket.create_connection((self.address,self.port), timeout=4)
                with raw:
                    raw.settimeout(7)
                    with self.ctx.wrap_socket(raw, server_side=self.desktop, do_handshake_on_connect=False) as channel, channel.makefile('rwb', buffering=0) as stream:
                        with self.lock:
                            if halt.is_set():
                                return
                            self.channel = channel
                        channel.do_handshake()
                        self.authenticate(channel, stream)
                        with self.lock:
                            if halt.is_set():
                                return
                            if self.pair and self.address != '127.0.0.1' and self.pair['address'] != self.address:
                                self.save(self.pair['pin'], self.pair['token'], replace=True)
                            self.announce_until = 0
                            self.reset_session()
                            self.state = 'connected'
                            self.code = ''
                            self.approved = False
                        self.exchange(stream)
            except (OSError, ValueError, RecursionError, KeyError, TypeError):
                if self.desktop:
                    halt.wait(.15)
            finally:
                with self.lock:
                    self.channel = None
                    if halt.is_set():
                        self.state = 'disconnected'
                    elif self.state != 'listening':
                        refused = self.state in ('comparing', 'rejected')
                        self.reset_session(preserve=True)
                        if self.desktop:
                            self.state = 'listening'
                        elif refused or not self.pair:
                            self.state = 'rejected' if refused else 'unavailable'
                        else:
                            self.state = 'reconnecting'
            if not self.desktop and (self.state != 'reconnecting' or halt.wait(3)):
                return

    def authenticate(self, channel, stream):
        binding = channel.get_channel_binding('tls-unique')
        if not binding or channel.session_reused:
            raise ValueError()
        pin = '' if self.desktop else hashlib.sha256(channel.getpeercert(True)).hexdigest()
        pair = self.pair
        if self.desktop:
            hello = receive(stream)
            if pair or 'token' in hello:
                match = pair and set(hello) == {'token'} and isinstance(hello.get('token'),str) and secrets.compare_digest(pair['token'],hello['token'])
                send(stream, {'accepted': bool(match)})
                if not match:
                    raise ValueError()
                return
            if set(hello) != {'pair'} or hello['pair'] is not True:
                raise ValueError()
        elif pair:
            if not secrets.compare_digest(pin, pair['pin']):
                self.state = 'rejected'
                raise ValueError()
            send(stream, {'token': pair['token']})
            accepted = receive(stream)
            if set(accepted) != {'accepted'} or accepted['accepted'] is not True:
                self.state = 'rejected'
                raise ValueError()
            return
        else:
            send(stream, {'pair': True})
        with self.lock:
            if self.halt.is_set():
                raise ConnectionError()
            self.code = f'{int.from_bytes(hashlib.sha256(binding).digest(), "big") % 10**9:09d}'
            self.code = ' '.join(self.code[i:i+3] for i in (0,3,6))
            self.deadline = time.monotonic()+PAIR_SECONDS
            self.state = 'comparing'
        while time.monotonic() < self.deadline and not self.halt.is_set():
            if self.desktop:
                data = receive(stream)
                if set(data) != {'approved'} or type(data['approved']) is not bool:
                    raise ValueError()
                if data['approved'] and self.approved:
                    with self.lock:
                        if self.halt.is_set() or time.monotonic() >= self.deadline:
                            raise ValueError()
                        token = secrets.token_urlsafe(32)
                        self.save('', token)
                        send(stream, {'token': token})
                    return
                send(stream, {'waiting': True})
            else:
                send(stream, {'approved': self.approved})
                data = receive(stream)
                if 'token' in data:
                    with self.lock:
                        if self.halt.is_set() or not self.approved or time.monotonic() >= self.deadline:
                            raise ValueError()
                        if set(data) != {'token'} or not isinstance(data['token'],str) or not re.fullmatch('[A-Za-z0-9_-]{43}',data['token']):
                            raise ValueError()
                        self.save(pin, data['token'])
                    return
                if set(data) != {'waiting'} or data['waiting'] is not True:
                    self.state = 'rejected'
                    raise ValueError()
                self.changed.wait(.45)
                self.changed.clear()
        raise ConnectionError()

    def exchange(self, stream):
        while not self.halt.is_set():
            if self.desktop:
                data = receive(stream)
                if set(data) != {'pose', 'demo'} or not isinstance(data['pose'], str) or data['pose'] not in POSES:
                    raise ValueError('Envelope inválido.')
                request = data['demo']
                if type(request) is not bool:
                    if not isinstance(request, dict) or set(request) != {'tool', 'query', 'request_id'}:
                        raise ValueError('Pedido inválido.')
                    check_action(request['tool'], request['query'])
                    if (not isinstance(request['request_id'], str)
                            or not re.fullmatch('[a-f0-9]{32}', request['request_id'])):
                        raise ValueError('Pedido inválido.')
                with self.lock:
                    if self.halt.is_set():
                        return
                    if request is not False:
                        if (self.trial.state in ('pending', 'running')
                                or len(self.seen_requests) >= 256):
                            raise ValueError('Pedido ativo ou limite da sessão.')
                        if isinstance(request, dict):
                            if request['request_id'] in self.seen_requests:
                                raise ValueError('Pedido repetido.')
                            self.seen_requests.add(request['request_id'])
                            self.extended = True
                            self.wire_id = request['request_id']
                            self.tool, self.query = request['tool'], request['query']
                        else:
                            if self.extended:
                                raise ValueError('Versão incompatível.')
                            self.tool, self.query = 'draft', ''
                        self.request_id = secrets.token_hex(16)
                        self.trial.request()
                    self.pose = data['pose']
                    self.pose_until = time.monotonic()+7
                    self.trial.tick()
                    result = {'demo': self.trial.state}
                    if self.extended:
                        result.update(tool=self.tool, request_id=self.wire_id)
                send(stream, result)
            else:
                with self.lock:
                    if self.halt.is_set():
                        return
                    state = self.snapshot()
                    request = self.demo_requested
                    if request and self.extended:
                        request = {'tool': self.tool, 'query': self.query, 'request_id': self.wire_id}
                    message = {'pose': state['pose'], 'demo': request}
                    expected_tool, expected_id = self.tool, self.wire_id
                    expected_extended, local_id = self.extended, self.request_id
                    # Nunca repetir um envelope cujo envio possa ter ocorrido.
                    self.demo_requested = False
                send(stream, message)
                data = receive(stream)
                with self.lock:
                    if self.halt.is_set():
                        return
                    value = data.get('demo')
                    fields = {'demo', 'tool', 'request_id'} if expected_extended else {'demo'}
                    if (set(data) != fields or not isinstance(value, str) or value not in STATES
                            or (expected_extended and (data['tool'] != expected_tool or data['request_id'] != expected_id))
                            or (expected_tool != 'draft' and value in ('idle', 'running', 'done', 'stopped'))
                            or (expected_tool == 'draft' and value == 'dispatched')):
                        self.state = 'rejected'
                        raise ValueError('Versão ou resposta incompatível.')
                    if self.request_id == local_id:
                        allowed = {
                            'pending': ('running', 'done', 'stopped', 'denied', 'expired', 'failed')
                                       if expected_tool == 'draft' else ('denied', 'expired', 'failed', 'dispatched'),
                            'running': ('done', 'stopped'),
                        }
                        if value != self.trial.state and value not in allowed.get(self.trial.state, ()):
                            self.state = 'rejected'
                            raise ValueError('Transição incompatível.')
                        self.trial.transition(value)
                self.changed.wait(.6 if value in ('pending','running') else 3)
                self.changed.clear()
