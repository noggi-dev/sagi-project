"""Ensaio GTK com TLS loopback e lançadores sintéticos; não controla outros apps."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import desktop
from desktop import Companion, Gdk, Gio, GLib, Gtk, Link, SHAPED


def wait(check, timeout=10):
    limit = time.monotonic() + timeout
    while True:
        while Gtk.events_pending():
            Gtk.main_iteration_do(False)
        if check():
            return
        if time.monotonic() > limit:
            raise AssertionError('Tempo esgotado na janela GTK')
        time.sleep(.02)


def read(app, expression):
    result = []
    def done(view, task):
        result.append(view.evaluate_javascript_finish(task).to_string())
    app.view.evaluate_javascript(expression, -1, None, None, None, done)
    wait(lambda: result)
    return result[0]


def real_gio(root):
    applications = root/'data/applications'
    applications.mkdir(parents=True)
    (root/'config').mkdir()
    recorder = root/'recorder.py'
    recorder.write_text('import json,sys\nfrom pathlib import Path\n'
                        'target = Path(sys.argv[1])\n'
                        'scratch = target.with_suffix(".tmp")\n'
                        'scratch.write_text(json.dumps(sys.argv[2:]))\n'
                        'scratch.replace(target)\n')
    identifiers = {'browser': 'sagi-synthetic.desktop',
                   **{tool: value[1] for tool, value in desktop.APPS.items()}}
    for tool, identifier in identifiers.items():
        (applications/identifier).write_text(
            '[Desktop Entry]\nType=Application\nName=Sagi synthetic\n'
            f'Exec={sys.executable} {recorder} {root/tool} %u\n'
            'Terminal=false\nMimeType=x-scheme-handler/https;\n')
    (root/'config/mimeapps.list').write_text(
        '[Default Applications]\nx-scheme-handler/https=sagi-synthetic.desktop;\n')
    environment = dict(os.environ, HOME=str(root), XDG_DATA_HOME=str(root/'data'),
                       XDG_CONFIG_HOME=str(root/'config'), XDG_CACHE_HOME=str(root/'cache'),
                       XDG_DATA_DIRS=str(root/'empty'), XDG_CONFIG_DIRS=str(root/'empty'),
                       DBUS_SESSION_BUS_ADDRESS='unix:path='+str(root/'no-bus'),
                       GTK_USE_PORTAL='0', GIO_USE_VFS='local', GSETTINGS_BACKEND='memory',
                       XDG_CURRENT_DESKTOP='')
    subprocess.run([sys.executable, '-I', '-B', __file__, '--gio-temporary', str(root)],
                   env=environment, check=True, timeout=30)


def gio_child(root):
    app = Companion.__new__(Companion)
    expected = [('browser', '', ['https://duckduckgo.com/']),
                ('search', 'ação & teste', ['https://duckduckgo.com/?q=a%C3%A7%C3%A3o%20%26%20teste']),
                ('editor', '', []), ('calculator', '', []), ('notes', '', [])]
    for tool, query, arguments in expected:
        output = root/('browser' if tool == 'search' else tool)
        output.unlink(missing_ok=True)
        assert app.launch(tool, query), (tool, app.launch_error)
        deadline = time.monotonic() + 5
        while not output.exists() and time.monotonic() < deadline:
            time.sleep(.02)
        assert output.exists(), tool
        assert json.loads(output.read_text()) == arguments
    print('OK: GIO real, navegador fictício e três aplicativos fictícios; XDG isolado')


def main():
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        real_gio(root/'gio')
        session_probe = desktop.session_unlocked
        notebook = Link(root/'pc', desktop=True, port=0)
        tablet = None
        app = None
        with patch.object(Gio.AppInfo, 'launch_default_for_uri', return_value=True) as browser, \
                patch.object(Gio.DesktopAppInfo, 'new') as application, \
                patch.object(desktop, 'session_unlocked', return_value=True) as unlocked:
            application.return_value.launch.return_value = True
            try:
                app = Companion(notebook)
                wait(lambda: app.window.get_mapped() and not app.view.is_loading())
                wait(lambda: read(app, 'document.body.dataset.avatarState') == 'idle')
                print('Superfície:', type(app.window.get_display()).__name__,
                      app.window.get_size(), 'recorte:', SHAPED)
                assert not app.region.contains_point(0, 0) and app.region.contains_point(110, 100)
                assert read(app, 'getComputedStyle(document.body).backgroundColor') == 'rgba(0, 0, 0, 0)'
                for state in ('listening', 'thinking', 'responding', 'idle'):
                    app.pose(state)
                    wait(lambda: read(app, 'document.body.dataset.avatarState') == state)
                app.chat.clicked()
                wait(app.panel.get_mapped)
                app.entry.set_text('dorme')
                app.entry.emit('activate')
                wait(lambda: read(app, 'document.body.dataset.avatarState') == 'sleep')
                app.toggle.clicked()
                assert not app.window.get_visible()
                app.toggle.clicked()
                wait(app.window.get_mapped)
                assert 'desconectado' in app.status.get_text().lower()
                notebook.start('127.0.0.1')
                tablet = Link(root/'pad', port=notebook.port)
                tablet.start('127.0.0.1')
                wait(lambda: app.accept.get_visible() and app.displayed_code)
                assert tablet.snapshot()['code'] == app.displayed_code
                app.accept.clicked()
                tablet.approve(app.displayed_code)
                wait(lambda: app.status.get_text() == 'Tablet conectado')
                tablet.send_pose('thinking')
                wait(lambda: read(app, 'document.body.dataset.avatarState') == 'thinking')

                def propose(tool='draft', query=''):
                    wait(lambda: tablet.snapshot()['demo'] not in ('pending', 'running'))
                    app.panel.present()
                    wait(app.panel.is_active)
                    tablet.demo(tool, query)
                    wait(lambda: notebook.snapshot()['demo'] == 'pending'
                         and app.displayed_request_id == notebook.snapshot()['request_id'])
                    identifier = notebook.snapshot()['request_id']
                    assert identifier in app.permission.get_text()
                    assert 'query' not in tablet.snapshot()
                    return identifier

                def settled(state):
                    wait(lambda: tablet.snapshot()['demo'] == state)
                    app.refresh()
                    assert notebook.snapshot()['demo'] == state
                    assert notebook.snapshot().get('query', '') == ''
                    assert not app.displayed_request_id

                propose()
                app.allow.clicked()
                assert app.cancel.get_visible()
                app.cancel.clicked()
                settled('stopped')
                browser.assert_not_called()
                application.assert_not_called()

                cases = [('browser', '', 'https://duckduckgo.com/'),
                         ('search', 'ação & teste / + ?',
                          'https://duckduckgo.com/?q=a%C3%A7%C3%A3o%20%26%20teste%20%2F%20%2B%20%3F')]
                for tool, query, uri in cases:
                    identifier = propose(tool, query)
                    assert uri in app.permission.get_text()
                    if query:
                        assert f'Termo exato: “{query}”' in app.permission.get_text()
                    calls = browser.call_count
                    with patch.object(notebook, 'decide', wraps=notebook.decide) as decision:
                        app.allow.clicked()
                        decision.assert_called_once_with('allow', request_id=identifier)
                    settled('dispatched')
                    browser.assert_called_with(uri, None)
                    app.allow.clicked()
                    app.refresh()
                    assert browser.call_count == calls + 1
                    assert 'Não confirma carregamento' in app.permission.get_text()
                    assert not query or query not in app.permission.get_text()

                for tool, (name, identifier) in desktop.APPS.items():
                    propose(tool)
                    assert identifier in app.permission.get_text()
                    if tool == 'notes':
                        assert 'Não lê notas nem substitui Gnote' in app.permission.get_text()
                    app.allow.clicked()
                    settled('dispatched')
                    application.assert_called_with(identifier)
                    application.return_value.launch.assert_called_with([], None)

                # Nenhuma falha troca aplicativo nem repete lançamento.
                for failure in (None, False, GLib.Error('erro sintético')):
                    if failure is None:
                        application.return_value = None
                    else:
                        application.return_value = Mock()
                        application.return_value.launch.return_value = failure
                        application.return_value.launch.side_effect = failure if isinstance(failure, Exception) else None
                    before = browser.call_count
                    propose('notes')
                    app.allow.clicked()
                    settled('failed')
                    assert 'org.gnome.Gnote.desktop' in app.permission.get_text()
                    assert 'indisponível' in app.permission.get_text()
                    assert browser.call_count == before
                for failure in (False, GLib.Error('erro sintético')):
                    browser.return_value = failure
                    browser.side_effect = failure if isinstance(failure, Exception) else None
                    propose('browser')
                    app.allow.clicked()
                    settled('failed')
                    assert 'Navegador indisponível' in app.permission.get_text()
                browser.side_effect = None
                browser.return_value = True

                before = browser.call_count
                for cancel in ('deny', 'escape', 'focus', 'close', 'locked', 'unfocused'):
                    propose('search', 'termo privado sintético')
                    if cancel == 'deny':
                        app.deny_demo.clicked()
                    elif cancel == 'escape':
                        event = Gdk.Event.new(Gdk.EventType.KEY_PRESS)
                        event.keyval = Gdk.KEY_Escape
                        app.panel.emit('key-press-event', event)
                    elif cancel == 'focus':
                        app.window.present()
                        wait(lambda: notebook.snapshot()['demo'] == 'denied')
                    elif cancel == 'close':
                        app.panel.emit('delete-event', Gdk.Event.new(Gdk.EventType.DELETE))
                    elif cancel == 'locked':
                        unlocked.return_value = False
                        app.allow.clicked()
                        unlocked.return_value = True
                    else:
                        with patch.object(app.panel, 'is_active', return_value=False):
                            app.allow.clicked()
                    settled('denied')
                    assert 'termo privado sintético' not in app.permission.get_text()
                assert browser.call_count == before

                old = propose('search', 'expirado sintético')
                with notebook.lock:
                    notebook.trial.deadline = time.monotonic() - 1
                app.allow.clicked()
                settled('expired')
                assert 'expirado sintético' not in app.permission.get_text()
                propose('browser')
                app.displayed_request_id = old
                app.allow.clicked()
                assert notebook.snapshot()['demo'] == 'pending'
                assert browser.call_count == before
                app.deny_demo.clicked()
                settled('denied')

                old = propose('search', 'queda sintética')
                tablet.stop()
                wait(lambda: notebook.snapshot()['state'] != 'connected')
                app.refresh()
                assert 'queda sintética' not in app.permission.get_text()
                assert not app.displayed_request_id
                tablet.start('127.0.0.1')
                wait(lambda: notebook.snapshot()['state'] == 'connected')
                app.refresh()
                assert notebook.snapshot()['request_id'] != old
                assert notebook.snapshot()['demo'] != 'pending'
                assert browser.call_count == before

                invalid = [('search', ''), ('search', ' com borda'), ('search', 'a\n'),
                           ('search', 'a\u200b'), ('search', 'a'*161), ('search', '漢'*107),
                           ('browser', 'argumento'), ('notes', 'documento'), ('unknown', '')]
                for tool, query in invalid:
                    assert not app.launch(tool, query)
                assert browser.call_count == before
                result = []
                worker = threading.Thread(target=lambda: result.append(app.launch('browser', '')))
                worker.start()
                worker.join()
                assert result == [False]
                assert browser.call_count == before

                proxy = Mock()
                with patch.object(Gio.DBusProxy, 'new_for_bus_sync', return_value=proxy):
                    for active in (False, True):
                        proxy.call_sync.return_value = GLib.Variant('(b)', (active,))
                        assert session_probe() is (not active)
                    proxy.call_sync.side_effect = GLib.Error('serviço indisponível')
                    assert not session_probe()

                app.forget.clicked()
                assert not notebook.snapshot()['paired']
                tablet.stop(forget=True)
                notebook.start('127.0.0.1')
                tablet.port = notebook.port
                tablet.start('127.0.0.1')
                wait(lambda: app.accept.get_visible() and app.displayed_code)
                assert tablet.snapshot()['code'] == app.displayed_code
                app.accept.clicked()
                tablet.approve(app.displayed_code)
                wait(lambda: app.status.get_text() == 'Tablet conectado')
                propose('browser')
                with patch.object(notebook, 'decide', wraps=notebook.decide) as decision:
                    app.quit()
                    assert decision.call_args.args[0] == 'deny'
                app = None
                assert browser.call_count == before
                notebook.stop(forget=True)
                assert not notebook.snapshot()['paired']
            finally:
                if tablet:
                    tablet.close()
                if app:
                    app.forget.clicked()
                    assert not notebook.snapshot()['paired']
                    app.quit()
                else:
                    notebook.close()
    print('OK: GTK, avatar, TLS, consentimento único, termos, erros, foco, Esc, fechamento e reconexão')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--gio-temporary':
        gio_child(Path(sys.argv[2]))
    else:
        main()
