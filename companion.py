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

PORT = 8787
GROUP = ('239.255.83.71',8788)
BEACON = b'SAGI-DESKTOP/1'
PAIR_SECONDS = 90
POSES = ('idle', 'listening', 'thinking', 'responding', 'sleep', 'happy', 'surprised', 'curious')
NETWORKS = tuple(map(ipaddress.ip_network, ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')))
DRAFT = 'Olá, Sagi! Este rascunho existe só nesta janela.'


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
    def __init__(self):
        self.state = 'idle'
        self.deadline = 0
        self.started = 0

    def request(self):
        if self.state in ('pending', 'running'):
            raise ValueError()
        self.state = 'pending'
        self.deadline = time.monotonic()+30

    def tick(self):
        now = time.monotonic()
        if self.state == 'pending' and now >= self.deadline:
            self.state = 'expired'
        if self.state == 'running' and now-self.started >= 6:
            self.state = 'done'

    def decide(self, action):
        self.tick()
        if self.state == 'pending' and action in ('allow', 'deny'):
            self.state = 'running' if action == 'allow' else 'denied'
            self.started = time.monotonic()
        elif self.state == 'running' and action == 'stop':
            self.state = 'stopped'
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
    stream.write(json.dumps(message).encode()+b'\n')


def receive(stream):
    data = stream.readline(1024)
    if not data.endswith(b'\n'):
        raise ConnectionError()
    result = json.loads(data)
    if not isinstance(result, dict):
        raise ValueError()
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
        self.lookup = threading.Lock()
        self.announce_until = 0
        self.reset_session()

    def reset_session(self):
        self.code = ''
        self.approved = False
        self.deadline = 0
        self.pose = 'idle'
        self.pose_until = 0
        self.trial = Trial()
        self.demo_requested = False

    def snapshot(self):
        with self.lock:
            if self.desktop:
                self.trial.tick()
            if self.pose_until < time.monotonic():
                self.pose = 'idle'
            return {'state': self.state, 'paired': bool(self.pair), 'address': self.address,
                    'name': ('Tablet Sagi' if self.desktop else 'Sagi · Notebook Linux') if self.pair else '',
                    'code': self.code, 'confirmed': self.approved, 'pose': self.pose,
                    'demo': self.trial.state, 'started': self.trial.started}

    def save(self, pin, token):
        record = {'address': self.address, 'pin': pin, 'token': token}
        with tempfile.NamedTemporaryFile(mode='w', dir=self.folder, delete=False) as f:
            json.dump(record, f)
        try:
            os.link(f.name, self.record)
        finally:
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
            self.reset_session()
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

    def demo(self):
        with self.lock:
            if self.desktop or self.state != 'connected' or self.demo_requested or self.trial.state in ('pending','running'):
                raise ValueError()
            self.demo_requested = True
            self.changed.set()

    def decide(self, action):
        with self.lock:
            if not self.desktop or self.state != 'connected':
                raise ValueError()
            self.trial.decide(action)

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
                            self.announce_until = 0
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
                        self.reset_session()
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
                match = pair and isinstance(hello.get('token'),str) and secrets.compare_digest(pair['token'],hello['token'])
                send(stream, {'accepted': bool(match)})
                if not match:
                    raise ValueError()
                return
            if hello != {'pair': True}:
                raise ValueError()
        elif pair:
            if not secrets.compare_digest(pin, pair['pin']):
                self.state = 'rejected'
                raise ValueError()
            send(stream, {'token': pair['token']})
            if receive(stream) != {'accepted': True}:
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
                if data.get('approved') is True and self.approved:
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
                        if not isinstance(data['token'],str) or not re.fullmatch('[A-Za-z0-9_-]{43}',data['token']):
                            raise ValueError()
                        self.save(pin, data['token'])
                    return
                if data != {'waiting': True}:
                    self.state = 'rejected'
                    raise ValueError()
                self.changed.wait(.45)
                self.changed.clear()
        raise ConnectionError()

    def exchange(self, stream):
        while not self.halt.is_set():
            if self.desktop:
                data = receive(stream)
                if data.get('pose') not in POSES or set(data) != {'pose', 'demo'}:
                    raise ValueError()
                with self.lock:
                    if self.halt.is_set():
                        return
                    self.pose = data['pose']
                    self.pose_until = time.monotonic()+7
                    if data['demo'] is True:
                        self.trial.request()
                    self.trial.tick()
                    result = self.trial.state
                send(stream, {'demo': result})
            else:
                with self.lock:
                    if self.halt.is_set():
                        return
                    state = self.snapshot()
                    message = {'pose': state['pose'], 'demo': self.demo_requested}
                    self.demo_requested = False
                send(stream, message)
                data = receive(stream)
                value = data.get('demo')
                if value not in ('idle','pending','denied','running','expired','stopped','done'):
                    raise ValueError()
                with self.lock:
                    if self.halt.is_set():
                        return
                    changed = self.trial.state != value
                    self.trial.state = value
                if changed and self.on_trial and value!='idle':
                    self.on_trial(value)
                self.changed.wait(.6 if value in ('pending','running') else 3)
                self.changed.clear()
