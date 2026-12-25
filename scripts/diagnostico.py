#!/usr/bin/env python3
"""Relatório local e somente leitura do tablet M8_4G autorizado."""

import subprocess
import sys


MODEL = "M8_4G"


class DiagnosticError(Exception):
    pass


def select_target(listing, transport_id=None):
    devices = []
    listed_devices = 0
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[0] == "List" or fields[1] == "*":
            continue
        listed_devices += 1
        if fields[1] != "device":
            continue
        details = dict(field.split(":", 1) for field in fields[2:] if ":" in field)
        devices.append((details.get("transport_id"), "usb" in details, details.get("model") == MODEL))
    if transport_id is None and listed_devices > 1:
        raise DiagnosticError("Vários dispositivos; informe --transport-id.")
    candidates = [candidate_id for candidate_id, is_usb, is_authorized_model in devices
                  if is_usb and is_authorized_model and candidate_id and candidate_id.isdigit()]
    if not candidates:
        raise DiagnosticError("Nenhum tablet USB autorizado encontrado.")
    if transport_id is None:
        return candidates[0]
    if not transport_id.isdigit() or transport_id not in candidates:
        raise DiagnosticError("Transport ID não corresponde a tablet USB autorizado.")
    return transport_id


def adb(*args):
    return subprocess.run(
        ["adb", *args], capture_output=True, text=True, check=True, timeout=15
    ).stdout.strip()


def selected_shell(transport_id, *command):
    return adb("-t", transport_id, "shell", *command)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) not in (0, 2) or (argv and argv[0] != "--transport-id"):
        print("Uso: python3 scripts/diagnostico.py [--transport-id ID]", file=sys.stderr)
        return 2
    try:
        listing = adb("devices", "-l")
        transport_id = select_target(listing, argv[1] if argv else None)
        model = selected_shell(transport_id, "getprop", "ro.product.model")
        if model != MODEL:
            raise DiagnosticError("Modelo confirmado pelo Android não autorizado.")
        termux_packages = selected_shell(transport_id, "pm", "list", "packages", "-u", "com.termux")
        if termux_packages not in ("", "package:com.termux"):
            raise DiagnosticError("Não foi possível verificar programa instalado.")
        termux = "installed" if termux_packages else "absent"
    except (DiagnosticError, OSError, subprocess.SubprocessError):
        print("Diagnóstico bloqueado; nenhum detalhe do dispositivo foi exibido.", file=sys.stderr)
        return 1

    print("Diagnóstico M8_4G — medições informadas, 25/12/2026 (antes da instalação)")
    print("Host: Acer Aspire A515-45; Debian GNU/Linux 13 trixie; x86_64; kernel 6.12.115+deb13.1-amd64")
    print("Host: RAM 11581356 KiB; SSD 476,9 GiB; adb 1.0.41, 34.0.5-debian")
    print("Tablet: Android 13 / SDK 33; patch 2025-08-05; kernel 4.19.191 aarch64")
    print("SoC: MT6762 (Mediatek); hardware mt8768; plataforma mt6765; 8 CPUs 0xd03")
    print("ABI: arm64-v8a, armeabi-v7a, armeabi; tela 800x1280")
    print("Memória: total 1850784 KiB; disponível 794488 KiB; swap 1388084 KiB; livre 897260 KiB")
    print("Armazenamento /data: total 24095712 KiB; disponível 17945248 KiB; capacidade nominal 32 GB")
    print("Bateria: 14%; carregando por USB; health 2; 3838 mV; 38,1 °C")
    print("Restrições: low_ram=true; Doze leve/profundo habilitado e ACTIVE ao carregar; economia 0")
    print("Restrições: max_cached_processes=32; background_settle_time=60000")
    print("Segurança: no_install_unknown_sources relatado pelo sistema; efetividade para shell não inferida")
    print("Programas: Chrome 158.0.8127.107; WebView 159.0.8154.107; Termux/Boot ausentes antes da instalação")
    print("Termux neste momento: " + ("instalado" if termux == "installed" else "ausente"))
    print("Nenhuma configuração alterada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
