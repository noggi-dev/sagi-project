#!/usr/bin/env bash
set -euo pipefail
umask 077

usage() { printf 'Uso: bash homelab.sh {instalar|verificar|iniciar|atualizar|recuperar}\n' >&2; exit 2; }
[[ $# == 1 ]] || usage
command_name=$1
case "$command_name" in instalar|verificar|iniciar|atualizar|recuperar) ;; *) usage ;; esac

choose_python() {
    local candidate
    for candidate in python3 python; do
        if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -I -c 'import sys; raise SystemExit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    return 1
}

verify_python() {
    local py=$1
    "$py" -I - <<'PY'
import sqlite3
import sys
if sys.version_info < (3, 10):
    raise SystemExit("Erro: Python 3.10 ou superior obrigatório.")
connection = sqlite3.connect(":memory:")
connection.execute("SELECT 1").fetchone()
connection.close()
print(f"Python {sys.version_info.major}.{sys.version_info.minor}: OK")
print(f"SQLite {sqlite3.sqlite_version}: :memory: OK")
PY
}

check_termux() {
    [[ -n ${TERMUX_VERSION:-} && ${PREFIX:-} == /data/data/com.termux/files/usr ]] || {
        printf 'Erro: instalar, atualizar e recuperar só podem rodar no Termux real.\n' >&2
        return 1
    }
    command -v pkg >/dev/null 2>&1 || { printf 'Erro: pkg não encontrado.\n' >&2; return 1; }
}

validate_home_path() {
    local path=$1 relative part current=$home
    [[ $home == /* && -d $home && ! -L $home ]] || { printf 'Erro: HOME deve ser diretório absoluto regular.\n' >&2; return 1; }
    [[ $path == "$home"/* ]] || { printf 'Erro: caminho fora do HOME.\n' >&2; return 1; }
    relative=${path#"$home"/}
    IFS=/ read -r -a components <<< "$relative"
    for part in "${components[@]}"; do
        [[ -n $part ]] || continue
        current="$current/$part"
        [[ ! -L $current ]] || { printf 'Erro: componente é link simbólico: %s\n' "$current" >&2; return 1; }
    done
}

make_private_dirs() {
    local path=$1
    validate_home_path "$path"
    mkdir -p -m 700 -- "$path"
}

home=${HOME:?HOME não definido}
target="$home/.local/bin/sagi-homelab"
backup="$home/.local/share/sagi-homelab/backups/sagi-homelab.sh"

case "$command_name" in
    verificar)
        py=$(choose_python) || { printf 'Erro: Python 3.10 ou superior não encontrado.\n' >&2; exit 1; }
        verify_python "$py"
        free_bytes=$(df -Pk "$home" | awk 'NR==2 {printf "%.0f\n", $4 * 1024}')
        [[ $free_bytes =~ ^[0-9]+$ ]] || { printf 'Erro: não foi possível medir espaço livre.\n' >&2; exit 1; }
        printf 'Espaço livre: %s bytes\n' "$free_bytes"
        ;;
    iniciar)
        py=$(choose_python) || { printf 'Erro: Python 3.10 ou superior não encontrado.\n' >&2; exit 1; }
        verify_python "$py" >/dev/null
        exec "$py" -I - "$home" <<'PY'
import json
import resource
import shutil
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

home = sys.argv[1]
started = time.monotonic()

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def reject(self, status):
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if self.headers.get("Host", "").lower() not in {"127.0.0.1:8766", "localhost:8766", "127.0.0.1", "localhost"}:
            self.reject(400)
            return
        if self.path != "/health":
            self.reject(404)
            return
        usage = resource.getrusage(resource.RUSAGE_SELF)
        payload = {
            "status": "ok",
            "uptime_seconds": round(time.monotonic() - started, 3),
            "free_bytes": shutil.disk_usage(home).free,
            "cpu_seconds": round(usage.ru_utime + usage.ru_stime, 3),
            "peak_rss_bytes": usage.ru_maxrss * 1024,
        }
        body = json.dumps(payload, separators=(",", ":")).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def version_string(self):
        return ""

Handler.timeout = 2
server = HTTPServer(("127.0.0.1", 8766), Handler)
print("homelab listening on 127.0.0.1:8766", flush=True)
try:
    server.serve_forever(poll_interval=5)
except KeyboardInterrupt:
    pass
finally:
    server.server_close()
PY
        ;;
    instalar)
        check_termux
        validate_home_path "$target"
        if [[ -e $target || -L $target ]]; then
            printf 'Erro: destino já existe; nada foi sobrescrito: %s\n' "$target" >&2
            exit 1
        fi
        if ! py=$(choose_python); then
            pkg update
            pkg install -y python
            py=$(choose_python) || { printf 'Erro: instalação não forneceu Python 3.10+.\n' >&2; exit 1; }
        fi
        verify_python "$py"
        make_private_dirs "${target%/*}"
        install -m 700 -- "$0" "$target"
        printf 'Instalado privadamente: %s\n' "$target"
        ;;
    atualizar)
        check_termux
        validate_home_path "$target"
        validate_home_path "$backup"
        [[ -f $target && ! -L $target ]] || { printf 'Erro: instalação regular não encontrada.\n' >&2; exit 1; }
        bash -n "$0"
        if cmp -s -- "$0" "$target"; then
            printf 'Erro: script é idêntico ao instalado; execute a nova cópia revisada.\n' >&2
            exit 1
        fi
        py=$(choose_python) || { printf 'Erro: Python 3.10 ou superior não encontrado.\n' >&2; exit 1; }
        verify_python "$py"
        [[ ! -e $backup && ! -L $backup ]] || { printf 'Erro: backup já existe; atualização recusada: %s\n' "$backup" >&2; exit 1; }
        make_private_dirs "${backup%/*}"
        backup_tmp=$(mktemp "${backup}.tmp.XXXXXX")
        trap 'rm -f -- "$backup_tmp"' EXIT
        cp -p -- "$target" "$backup_tmp"
        if ! ln -- "$backup_tmp" "$backup"; then
            printf 'Erro: não foi possível publicar backup sem sobrescrever.\n' >&2
            exit 1
        fi
        rm -- "$backup_tmp"
        trap - EXIT
        tmp=$(mktemp "${target}.tmp.XXXXXX")
        trap 'rm -f -- "$tmp"' EXIT
        install -m 700 -- "$0" "$tmp"
        mv -f -- "$tmp" "$target"
        trap - EXIT
        printf 'Atualizado; backup preservado em %s\n' "$backup"
        ;;
    recuperar)
        check_termux
        validate_home_path "$target"
        validate_home_path "$backup"
        [[ -f $backup && ! -L $backup ]] || { printf 'Erro: backup regular não encontrado: %s\n' "$backup" >&2; exit 1; }
        if [[ -e $target && ! -f $target ]]; then
            printf 'Erro: destino não é arquivo regular; recuperação recusada.\n' >&2
            exit 1
        fi
        [[ -s $backup ]] || { printf 'Erro: backup vazio; recuperação recusada.\n' >&2; exit 1; }
        bash -n "$backup"
        make_private_dirs "${target%/*}"
        tmp=$(mktemp "${target}.tmp.XXXXXX")
        trap 'rm -f -- "$tmp"' EXIT
        install -m 700 -- "$backup" "$tmp"
        mv -f -- "$tmp" "$target"
        trap - EXIT
        printf 'Backup restaurado; cópia preservada em %s\n' "$backup"
        ;;
esac
