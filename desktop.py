"""Sagi para GNOME: janela GTK e o avatar local da mesma versão do tablet."""
import json
from pathlib import Path
import sys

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
from gi.repository import Gdk, GLib, Gtk, WebKit2

ROOT = Path(__file__).resolve().parent


def button(row, title, action):
    widget = Gtk.Button(label=title)
    widget.connect('clicked', lambda _: action())
    row.pack_start(widget, True, True, 0)
    return widget


class Companion:
    def __init__(self):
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
        handle.set_tooltip_text('Arraste para mover · clique direito para conversar')
        stack.add(handle)
        bar = Gtk.Box(spacing=2)
        stack.add(bar)
        self.chat = button(bar, 'Conversar', self.open_panel)
        self.status = Gtk.Label(label='Desconectado')
        self.status.set_tooltip_text('Conexão com o tablet')
        bar.pack_start(self.status, True, True, 6)
        self.panel = Gtk.Window(title='Sagi · Notebook', default_width=400, border_width=16)
        self.panel.connect('delete-event', self.close_panel)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.panel.add(self.box)
        self.entry = Gtk.Entry(placeholder_text='Comando local: oi, dorme ou acorda', max_length=700)
        self.entry.connect('activate', self.command)
        self.box.add(Gtk.Label(label='Conversa local · modelo e voz ficam no tablet', xalign=0))
        self.box.add(self.entry)
        self.footer = Gtk.Box(spacing=6)
        self.box.pack_end(self.footer, False, False, 0)
        self.toggle = button(self.footer, 'Ocultar Sagi', self.toggle_visibility)
        button(self.footer, 'Encerrar', self.quit)
        self.last_motion = 0
        self.window.show_all()
        self.window.connect('size-allocate', self.shape)
        self.shape(self.window, self.window.get_allocation())
        source = (ROOT/'index.html').read_text(encoding='utf-8')
        source = source.replace('</style>', '''body,#world{background:transparent}#sky,#lab{display:none}
        #caption{font-size:13px;bottom:2%;padding:7px 10px} </style>''')
        self.view.load_html(source, None)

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
        else:
            self.script("reply('Para perguntas livres, use a conversa no tablet.', 4500)")

    def open_panel(self):
        self.panel.show_all()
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
        if not self.window.get_visible():
            self.toggle_visibility()
        self.panel.hide()
        return True

    def quit(self, *_):
        self.panel.destroy()
        self.window.destroy()
        if Gtk.main_level():
            Gtk.main_quit()
        return True


if __name__ == '__main__':
    app = Companion()
    Gtk.main()
