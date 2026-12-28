"""Sagi para GNOME: janela GTK e o avatar local da mesma versão do tablet."""
import json
from pathlib import Path
import sys
import subprocess
import time
import threading
from urllib.parse import quote

import cairo
import gi

try:
    gi.require_foreign('cairo')
    SHAPED = True
except ImportError:
    SHAPED = False

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('WebKit2', '4.1')
from gi.repository import Gdk, Gio, GLib, Gtk, Pango, WebKit2

ROOT = Path(__file__).resolve().parent


sys.path.insert(0, str(ROOT))
from companion import Link, DRAFT, check_action, private_address


APPS = {'editor': ('Editor de texto', 'org.gnome.TextEditor.desktop'),
        'calculator': ('Calculadora', 'org.gnome.Calculator.desktop'),
        'notes': ('Gnote', 'org.gnome.Gnote.desktop')}


def session_state():
    # GNOME: data/dbus-interfaces/org.gnome.ScreenSaver.xml; GetActive() -> (b).
    try:
        proxy = Gio.DBusProxy.new_for_bus_sync(
            Gio.BusType.SESSION,
            Gio.DBusProxyFlags.DO_NOT_AUTO_START | Gio.DBusProxyFlags.DO_NOT_LOAD_PROPERTIES,
            None, 'org.gnome.ScreenSaver', '/org/gnome/ScreenSaver',
            'org.gnome.ScreenSaver', None)
        result = proxy.call_sync('GetActive', None, Gio.DBusCallFlags.NO_AUTO_START, 500, None)
        if not isinstance(result, GLib.Variant) or result.get_type_string() != '(b)':
            return 'unavailable'
        active, = result.unpack()
        if type(active) is not bool:
            return 'unavailable'
        return 'locked' if active else 'unlocked'
    except GLib.Error:
        return 'unavailable'


def session_unlocked():
    return session_state() == 'unlocked'


def addresses():
    result = []
    for iface in json.loads(subprocess.check_output(['ip','-j','-4','addr','show','up'], timeout=3)):
        for item in iface['addr_info']:
            try:
                result.append(private_address(item['local']))
            except ValueError:
                continue
    return result


def button(row, title, action):
    widget = Gtk.Button(label=title)
    widget.connect('clicked', lambda _: action())
    row.pack_start(widget, True, True, 0)
    return widget


class Companion:
    def __init__(self, link=None):
        self.link = link or Link(Path.home()/'.local/share/sagi/desktop', desktop=True)
        self.link.launch = self.launch
        self.launch_error = ''
        self.window = Gtk.Window(title='Sagi ↗')
        self.window.set_decorated(False)
        self.window.set_resizable(False)
        self.window.set_keep_above(True)
        self.window.connect('delete-event', self.quit)
        visual = self.window.get_screen().get_rgba_visual()
        if visual:
            self.window.set_visual(visual)
        style = Gtk.CssProvider()
        style.load_from_data(b'window { background-color: transparent; }')
        self.window.get_style_context().add_provider(style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        stack = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.window.add(stack)
        self.view = WebKit2.WebView.new_with_context(WebKit2.WebContext.new_ephemeral())
        self.view.set_background_color(Gdk.RGBA(0, 0, 0, 0))
        self.view.set_size_request(232, 216)
        self.view.set_can_focus(False)
        self.view.connect('permission-request', self.deny)
        self.view.connect('context-menu', lambda *_: True)
        self.view.get_settings().set_enable_media_stream(False)
        handle = Gtk.EventBox(visible_window=False, above_child=True)
        handle.add(self.view)
        handle.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        handle.connect('button-press-event', self.drag)
        handle.connect('motion-notify-event', self.look)
        self.view.get_accessible().set_name('Sagi. Arraste para mover; botão direito para conversar.')
        stack.add(handle)
        bar = Gtk.Box(spacing=2)
        stack.add(bar)
        self.chat = button(bar, 'Conversar', self.open_panel)
        self.status = Gtk.Label(label='Desconectado')
        self.status.get_accessible().set_name('Conexão com o tablet')
        bar.pack_start(self.status, True, True, 0)
        accent = Gtk.CssProvider()
        accent.load_from_data(b"""
            label { background: #111027; border-radius: 9px; padding: 0 6px; color: #f5f3ff; font-size: 13px; font-weight: bold; }
            button { color: #4afadf; border: 1px solid #4afadf; border-radius: 9px;
                     background: #211557; padding: 6px 10px; min-height: 30px; font-weight: bold; }
            button:hover { background: #472786; }
        """)
        for widget in (self.status, self.chat):
            widget.get_style_context().add_provider(accent, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.panel = Gtk.Window(title='Sagi · Notebook', default_width=400, border_width=16)
        self.panel.connect('delete-event', self.close_panel)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.panel.add(self.box)
        self.entry = Gtk.Entry(placeholder_text='Comando local: oi, dorme ou acorda', max_length=700)
        self.entry.connect('activate', self.command)
        self.box.add(Gtk.Label(label='Conversa local · modelo e voz ficam no tablet', xalign=0))
        self.box.add(self.entry)
        self.reply = Gtk.Label(xalign=0, wrap=True, max_width_chars=46)
        self.box.add(self.reply)
        self.footer = Gtk.Box(spacing=6)
        self.box.pack_end(self.footer, False, False, 0)
        self.toggle = button(self.footer, 'Ocultar Sagi', self.toggle_visibility)
        button(self.footer, 'Encerrar', self.quit)
        self.build_devices()
        self.last_motion = 0
        self.window.show_all()
        self.window.connect('size-allocate', self.shape)
        self.shape(self.window, self.window.get_allocation())
        source = (ROOT/'index.html').read_text(encoding='utf-8')
        source = source.replace('<body ', '<body data-desktop="true" ').replace('</style>', '''body,#world{background:transparent}#sky,#lab{display:none}
        #caption{font-size:13px;bottom:2%;padding:7px 10px} </style>''')
        self.view.load_html(source, None)

    def build_devices(self):
        self.info = Gtk.Label(xalign=0, wrap=True, max_width_chars=46)
        self.box.add(self.info)
        self.interfaces = Gtk.ComboBoxText()
        self.box.add(self.interfaces)
        self.announce = Gtk.CheckButton(label='Anunciar Sagi na rede privada por até 90 s')
        self.box.add(self.announce)
        self.pairing = Gtk.Box(spacing=6)
        self.box.add(self.pairing)
        self.listen = button(self.pairing, 'Receber tablet', self.start_link)
        self.accept = button(self.pairing, 'Códigos iguais', self.accept_pair)
        self.stop = button(self.pairing, 'Desconectar', self.link.stop)
        self.forget = button(self.pairing, 'Esquecer', lambda: self.link.stop(forget=True))
        self.box.add(Gtk.Label(label='Sem leitura de arquivos, tela, teclado, mouse ou microfone. Abrir aplicativo ou enviar busca exige aprovação única neste notebook.',
                               xalign=0, wrap=True, max_width_chars=46))
        self.permission = Gtk.Label(xalign=0, wrap=True, max_width_chars=46)
        self.permission.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.box.add(self.permission)
        self.actions = Gtk.Box(spacing=6)
        self.box.add(self.actions)
        self.allow = button(self.actions, 'Permitir uma vez', lambda: self.decide('allow'))
        self.deny_demo = button(self.actions, 'Recusar', lambda: self.decide('deny'))
        self.cancel = button(self.actions, 'Parar agora', lambda: self.decide('stop'))
        self.last_state = self.last_pose = self.last_demo = None
        self.last_render = None
        self.displayed_code = ''
        self.displayed_request_id = ''
        self.last_request_id = ''
        self.error = ''
        self.approval_error = ''
        self.panel.connect('key-press-event', self.key_pressed)
        self.panel.connect('focus-out-event', self.interrupt)
        self.window.connect('key-press-event', self.key_pressed)
        self.refresh_id = GLib.timeout_add(250, self.refresh)

    def key_pressed(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.interrupt()
            return True
        return False

    def interrupt(self, *_):
        data = self.link.snapshot()
        if data['demo'] in ('pending', 'running'):
            try:
                self.link.decide('deny' if data['demo'] == 'pending' else 'stop',
                                 request_id=data['request_id'])
            except ValueError:
                pass
        self.permission.set_text('')
        self.displayed_request_id = ''
        self.last_render = None
        self.refresh()
        return False

    def start_link(self):
        self.error = ''
        try:
            address = private_address(self.interfaces.get_active_text())
            self.link.start(address, announce=self.announce.get_active())
            self.announce.set_active(False)
        except (ValueError, OSError, subprocess.SubprocessError):
            self.error = 'Não consegui iniciar. Confira o IPv4, o OpenSSL e a porta 8787.'
        self.refresh()

    def accept_pair(self):
        try:
            self.link.approve(self.displayed_code)
        except ValueError:
            self.error = 'Código expirado. Tente novamente.'
        self.refresh()

    def launch(self, tool, query):
        self.launch_error = ''
        if threading.current_thread() is not threading.main_thread():
            self.launch_error = 'Lançamento recusado fora da janela GTK.'
            return False
        try:
            check_action(tool, query)
            if tool in ('browser', 'search'):
                self.launch_error = 'Navegador indisponível ou falha ao encaminhar solicitação.'
                uri = 'https://duckduckgo.com/'
                if tool == 'search':
                    uri += '?q=' + quote(query, safe='')
                dispatched = Gio.AppInfo.launch_default_for_uri(uri, None)
            elif tool in APPS:
                name, identifier = APPS[tool]
                self.launch_error = f'Aplicativo {name} indisponível ou falha ao iniciar.'
                application = Gio.DesktopAppInfo.new(identifier)
                if application is None:
                    return False
                dispatched = application.launch([], None)
            else:
                self.launch_error = 'Ação indisponível.'
                return False
            if dispatched:
                self.launch_error = ''
            return bool(dispatched)
        except (GLib.Error, ValueError):
            if not self.launch_error:
                self.launch_error = 'Ação inválida; lançamento recusado.'
            return False

    def decide(self, action):
        identifier = (self.link.snapshot()['request_id'] if action == 'stop'
                      else self.displayed_request_id)
        if not identifier:
            return
        self.approval_error = ''
        if action == 'allow':
            if not self.panel.is_active():
                self.approval_error = 'Painel sem foco. Permissão recusada.'
            else:
                state = session_state()
                if state == 'locked':
                    self.approval_error = 'Sessão GNOME bloqueada. Permissão recusada.'
                elif state != 'unlocked':
                    self.approval_error = ('Consulta à sessão GNOME indisponível. Permissão recusada; '
                                           'confira o acesso à sessão local.')
            if self.approval_error:
                action = 'deny'
        self.permission.set_text('')
        self.displayed_request_id = ''
        try:
            self.link.decide(action, request_id=identifier)
        except ValueError:
            pass
        self.last_render = None
        self.refresh()

    def refresh(self):
        data = self.link.snapshot()
        state, demo, pose = data['state'], data['demo'], data['pose']
        identifier = data['request_id']
        if demo != 'pending' and self.displayed_request_id:
            self.displayed_request_id = ''
            self.permission.set_text('')
        elif identifier != self.last_request_id:
            self.launch_error = ''
            self.approval_error = ''
        self.allow.set_sensitive(self.panel.is_active())
        active = state != 'disconnected'
        paired = data['paired']
        connected = state == 'connected'
        comparing = state == 'comparing'
        if state != self.last_state:
            self.status.set_text('Tablet conectado' if connected else 'Comparar' if comparing else 'Desconectado')
            if connected:
                if not self.window.get_visible():
                    self.toggle_visibility()
                self.script("reply('Tablet conectado!', 2200)")
            elif self.last_state == 'connected':
                self.script("notice('Tablet desconectado.',3000)")
            self.last_state = state
        if pose != self.last_pose:
            self.pose(pose)
            self.last_pose = pose
        if comparing or (demo == 'pending' and identifier != self.last_request_id):
            if not self.panel.is_visible():
                self.panel.show_all()
        self.last_demo = demo
        self.last_request_id = identifier
        if not self.panel.is_visible():
            return True
        render = (state, demo, identifier, data['confirmed'], data['code'], paired, self.error, pose, self.launch_error, self.approval_error)
        if render == self.last_render and demo != 'running':
            return True
        self.last_render = render
        self.displayed_code = data['code']
        if comparing:
            note = 'Confira no tablet: '+data['code']+'\n'
            note += 'Aguardando o tablet.' if data['confirmed'] else 'Se não coincidir, recuse. Expira em 90 s.'
        elif connected:
            note = 'Tablet Sagi conectado · ações somente com aprovação única no notebook'
            if pose == 'listening':
                note += '\nEscuta no tablet, não neste notebook.'
        elif active:
            note = ('Aguardando tablet pareado' if paired else 'Pronto para parear')+' · IPv4: '+data['address']
        else:
            note = self.error or ('Tablet pareado · desconectado' if paired else 'Notebook Linux · não pareado')
            note += '\nEscolha uma rede privada de confiança para receber o tablet.'
        self.info.set_text(note)
        self.interfaces.set_visible(not active)
        self.announce.set_visible(not active)
        self.listen.set_visible(not active)
        self.accept.set_visible(comparing and not data['confirmed'])
        self.stop.set_visible(active)
        self.stop.set_label('Recusar' if comparing else 'Desconectar')
        self.forget.set_visible(paired)
        self.allow.set_visible(demo == 'pending')
        self.deny_demo.set_visible(demo == 'pending')
        self.cancel.set_visible(demo == 'running')
        self.actions.set_visible(demo in ('pending','running'))
        description = {'stopped': 'Interrompido no notebook.', 'done': 'Rascunho de teste: '+DRAFT,
                       'expired': 'Solicitação expirada.', 'denied': self.approval_error or 'Permissão recusada.',
                       'dispatched': 'Solicitação encaminhada ao aplicativo. Não confirma carregamento nem resultado de pesquisa.',
                       'failed': self.launch_error or 'Falha ao encaminhar solicitação; aplicativo indisponível ou conexão encerrada.'}.get(demo, '')
        if demo == 'pending':
            self.displayed_request_id = identifier
            tool = data['tool']
            if tool == 'draft':
                effect = f'Escrever somente nesta janela do notebook:\n“{DRAFT}”'
            elif tool == 'browser':
                effect = 'Abrir o navegador padrão do notebook em https://duckduckgo.com/.'
            elif tool == 'search':
                query = data['query']
                effect = ('Enviar ao DuckDuckGo no navegador padrão do notebook.\n'
                          f'Termo exato: “{query}”\n'
                          'Destino: https://duckduckgo.com/')
            elif tool in APPS:
                name = APPS[tool][0]
                effect = f'Abrir somente {name} no notebook, sem selecionar documento.'
                if tool == 'notes':
                    effect += '\nNão lê notas nem substitui Gnote por editor.'
            else:
                effect = 'Ação indisponível; recuse este pedido.'
                self.allow.set_sensitive(False)
            description = f'Tablet Sagi pede uma vez (30 s).\n{effect}'
        if demo == 'running':
            n = int(len(DRAFT)*(time.monotonic()-data['started'])/6)
            description = 'Demonstração ativa · Esc para parar\n'+DRAFT[:n]
        self.permission.set_text(description)
        self.permission.set_visible(bool(description))
        return True

    def shape(self, widget, area):
        w, h = area.width, area.height
        self.region = cairo.Region(cairo.RectangleInt(12, 32, max(1, w-24), 134))
        self.region.union(cairo.RectangleInt(w//4, 15, w//2, 190))
        self.region.union(cairo.RectangleInt(0, 216, w, max(1, h-216)))
        if SHAPED:
            widget.input_shape_combine_region(self.region)

    def deny(self, view, request):
        request.deny()
        return True

    def drag(self, widget, event):
        if event.button == 1:
            self.window.begin_move_drag(1, int(event.x_root), int(event.y_root), event.time)
        elif event.button == 3:
            self.open_panel()
        return True

    def look(self, widget, event):
        if event.time-self.last_motion >= 65:
            self.last_motion = event.time
            self.script(f'aim({int(event.x)}, {int(event.y)})')

    def script(self, source):
        self.view.evaluate_javascript(source, -1, None, None, None, None)

    def pose(self, state):
        self.script('window.companionState='+json.dumps(state))

    def command(self, entry):
        text = entry.get_text().strip()
        entry.set_text('')
        self.window.present()
        self.toggle.set_label('Ocultar Sagi')
        if text.lower() in ('dorme', 'dormir', 'acorda', 'acordar', 'oi', 'olá', 'ola', 'bom dia'):
            self.script('command('+json.dumps(text)+')')
            self.reply.set_text('Zzz…' if text.lower().startswith('dorm') else 'Oi! Tô aqui.')
        else:
            self.reply.set_text('Para perguntas livres, use a conversa no tablet.')
            self.script("reply('Para perguntas livres, use a conversa no tablet.', 4500)")

    def open_panel(self):
        self.interfaces.remove_all()
        try:
            for address in addresses():
                self.interfaces.append_text(address)
        except (OSError, subprocess.SubprocessError):
            self.error = 'Confira a rede e o pacote iproute2.'
        self.interfaces.set_active(0)
        self.panel.show_all()
        self.last_render = None
        self.refresh()
        self.panel.present()
        self.entry.grab_focus()

    def toggle_visibility(self):
        if self.window.get_visible():
            self.window.hide()
            self.toggle.set_label('Mostrar Sagi')
        else:
            self.window.present()
            self.toggle.set_label('Ocultar Sagi')

    def close_panel(self, *_):
        self.interrupt()
        if not self.window.get_visible():
            self.toggle_visibility()
        self.panel.hide()
        return True

    def quit(self, *_):
        self.interrupt()
        GLib.source_remove(self.refresh_id)
        self.link.close()
        self.panel.destroy()
        self.window.destroy()
        if Gtk.main_level():
            Gtk.main_quit()
        return True


if __name__ == '__main__':
    app = Companion()
    Gtk.main()
