#!/usr/bin/env python3
"""Relatório local e somente leitura do tablet M8_4G autorizado."""

import re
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
    candidates = [item for item in devices if item[1] and item[2] and item[0] and item[0].isdigit()]
    if not candidates:
        raise DiagnosticError("Nenhum tablet USB autorizado encontrado.")
    if transport_id is None:
        return candidates[0][0]
    if not transport_id.isdigit() or all(item[0] != transport_id for item in candidates):
        raise DiagnosticError("Transport ID não corresponde a tablet USB autorizado.")
    return transport_id


def adb(*args):
    return subprocess.run(
        ["adb", *args], capture_output=True, text=True, check=True, timeout=15
    ).stdout.strip()


def selected_shell(transport_id, *command):
    return adb("-t", transport_id, "shell", *command)


def number_fields(output):
    return [int(value) for value in re.findall(r"(?<!\d)\d+(?!\d)", output)]


def parse_key_values(output, allowed):
    result = {}
    for line in output.splitlines():
        match = re.fullmatch(r"\s*(MemTotal|MemAvailable|level|temperature|status|USB powered)\s*:\s*(\S+)\s*(?:kB)?\s*", line, re.I)
        if match:
            normalized = match.group(1).lower().replace(" ", "_")
            value = match.group(2)
            if normalized in allowed and (value.isdigit() if normalized in {"memtotal", "memavailable", "level", "temperature", "status"} else value.lower() in {"true", "false"}):
                result[normalized] = value
        for key in ("mLightEnabled", "mDeepEnabled"):
            match = re.search(r"(?<![A-Za-z])" + key + r"\s*=\s*(true|false)(?=\s|$)", line, re.I)
            if match and key.lower() in allowed:
                result[key.lower()] = match.group(1)
        match = re.search(r"(?<![A-Za-z])mState\s*=\s*(ACTIVE|INACTIVE|IDLE|IDLE_MAINTENANCE)(?=\s|$)", line, re.I)
        if match and "mstate" in allowed:
            result["mstate"] = match.group(1)
    return result


def collect_report(target):
    report = {}
    def query(name, *command):
        try:
            report[name] = selected_shell(target, *command)
            return True
        except (OSError, subprocess.SubprocessError):
            report[name] = ""
            return False
    query("manufacturer", "getprop", "ro.product.manufacturer")
    query("model", "getprop", "ro.product.model")
    if report["model"] != MODEL:
        raise DiagnosticError("Modelo confirmado pelo Android não autorizado.")
    query("soc", "getprop", "ro.soc.model")
    query("abi", "getprop", "ro.product.cpu.abilist")
    query("android", "getprop", "ro.build.version.release")
    query("patch", "getprop", "ro.build.version.security_patch")
    query("low_ram", "getprop", "ro.config.low_ram")
    query("kernel", "uname", "-rm")
    query("memory", "grep", "-E", "'MemTotal|MemAvailable'", "/proc/meminfo")
    query("storage", "df", "-k", "/data")
    query("battery", "dumpsys", "battery")
    query("idle", "dumpsys", "deviceidle")
    query("low_power", "settings", "get", "global", "low_power")
    packages_ok = query("packages", "pm", "list", "packages", "com.termux")
    packages = set(re.findall(r"(?m)^package:(com\.termux(?:\.boot)?)\s*$", report["packages"]))
    report["termux"] = ("installed" if "com.termux" in packages else "absent") if packages_ok else "indisponível"
    report["termux_boot"] = ("installed" if "com.termux.boot" in packages else "absent") if packages_ok else "indisponível"
    return report


def available(value):
    return value if value and value.lower() != "null" and not re.search(r"[\x00-\x1f\x7f]", value) else "indisponível"


def render_report(report):
    memory = parse_key_values(report.get("memory", ""), {"memtotal", "memavailable"})
    storage_lines = report.get("storage", "").splitlines()
    storage_columns = storage_lines[-1].split() if len(storage_lines) > 1 else []
    storage = number_fields(" ".join(storage_columns[1:4])) if len(storage_columns) >= 4 else []
    battery = parse_key_values(report.get("battery", ""), {"level", "temperature", "status", "usb_powered"})
    idle = parse_key_values(report.get("idle", ""), {"mlightenabled", "mdeepenabled", "mstate"})
    temperature = battery.get("temperature", "")
    if temperature.isdigit():
        temperature = f"{int(temperature) / 10:.1f} °C".replace(".", ",")
    elif temperature:
        temperature = "indisponível"
    lines = [
        "Diagnóstico ao vivo — tablet M8_4G autorizado",
        "Fabricante: " + available(report.get("manufacturer", "")),
        "Modelo: " + available(report.get("model", "")),
        "SoC: " + available(report.get("soc", "")),
        "ABI: " + available(report.get("abi", "")),
        "Android: " + available(report.get("android", "")),
        "Patch de segurança: " + available(report.get("patch", "")),
        "low_ram: " + available(report.get("low_ram", "")),
        "Kernel: " + available(report.get("kernel", "")),
        "Memória (KiB): total " + available(memory.get("memtotal")) + "; disponível " + available(memory.get("memavailable")),
        "Armazenamento /data (KiB): total " + (str(storage[0]) if len(storage) > 0 else "indisponível") +
        "; usado " + (str(storage[1]) if len(storage) > 1 else "indisponível") +
        "; disponível " + (str(storage[2]) if len(storage) > 2 else "indisponível"),
        "Bateria: nível " + available(battery.get("level")) + "%; temperatura " + available(temperature) +
        "; status " + available(battery.get("status")) + "; USB powered " + available(battery.get("usb_powered")),
        "Doze: mLightEnabled " + available(idle.get("mlightenabled")) +
        "; mDeepEnabled " + available(idle.get("mdeepenabled")) + "; mState " + available(idle.get("mstate")),
        "Economia de energia: " + available(report.get("low_power", "")),
        "Programas: Termux " + report["termux"] + "; Termux:Boot " + report["termux_boot"],
    ]
    return "\n".join(lines) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) not in (0, 2) or (argv and argv[0] != "--transport-id"):
        print("Uso: python3 scripts/diagnostico.py [--transport-id ID]", file=sys.stderr)
        return 2
    try:
        listing = adb("devices", "-l")
        target = select_target(listing, argv[1] if argv else None)
        report = collect_report(target)
    except (DiagnosticError, OSError, subprocess.SubprocessError):
        print("Diagnóstico bloqueado; nenhum detalhe do dispositivo foi exibido.", file=sys.stderr)
        return 1
    sys.stdout.write(render_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
