"""Ensaio opcional na sessão GTK local. Não usa a tela nem eventos de outros apps."""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desktop import Companion, Gtk, GLib


def wait(check, timeout=10):
    limit = time.monotonic() + timeout
    while not check():
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if time.monotonic() > limit:
            raise AssertionError('Tempo esgotado na janela GTK')
        time.sleep(.02)


def read(expression):
    result = []
    def done(view, task):
        result.append(view.evaluate_javascript_finish(task).to_string())
    app.view.evaluate_javascript(expression, -1, None, None, None, done)
    wait(lambda: result)
    return result[0]


app = Companion()
wait(lambda: app.window.get_mapped() and not app.view.is_loading())
wait(lambda: read('document.body.dataset.avatarState') == 'idle')
print('Superfície:', type(app.window.get_display()).__name__, app.window.get_size())
assert not app.region.contains_point(0, 0) and app.region.contains_point(110, 100)
assert read('getComputedStyle(document.body).backgroundColor') == 'rgba(0, 0, 0, 0)'
for state in ('listening', 'thinking', 'responding', 'idle'):
    app.pose(state)
    wait(lambda: read('document.body.dataset.avatarState') == state)
app.chat.clicked()
wait(app.panel.get_mapped)
app.entry.set_text('dorme')
app.entry.emit('activate')
wait(lambda: read('document.body.dataset.avatarState') == 'sleep')
app.toggle.clicked()
assert not app.window.get_visible()
app.toggle.clicked()
wait(app.window.get_mapped)
assert 'desconectado' in app.status.get_text().lower()
app.quit()
print('OK: janela, estado, conversa local, ocultar/mostrar e saída')
