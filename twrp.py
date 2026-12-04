#!/usr/bin/env python3
import os
import sys
import time
import json
import shutil
import threading
import subprocess
from datetime import datetime

BLUE = "\033[96m"
WHITE = "\033[97m"
GRAY = "\033[90m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"

APP = "TWRP"
VERSION = "5.0"
running = True
last_devices = set()
last_usb = set()
lock = threading.Lock()


def command(args, timeout=5):
    try:
        p = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return p.stdout.strip()
    except Exception:
        return ""


def banner():
    print(BLUE + BOLD + r"""
  ████████╗██╗    ██╗██████╗ ██████╗
     ██║   ██║    ██║██╔══██╗██╔══██╗
     ██║   ██║ █╗ ██║██████╔╝██████╔╝
     ██║   ██║███╗██║██╔═══╝ ██╔═══╝
     ██║   ╚███╔███╔╝██║     ██║
     ╚═╝    ╚══╝╚══╝ ╚═╝     ╚═╝
""" + RESET)
    print(WHITE + "       TWRP DEVICE MANAGER CLI" + RESET)
    print(GRAY + f"       Version {VERSION} | Android / Termux" + RESET)
    print(BLUE + "  ----------------------------------------" + RESET)


def prompt():
    return (
        BLUE + BOLD + "TWRP" +
        GRAY + "@termux" +
        WHITE + " ❯ " + RESET
    )


def title(text):
    print("\n" + BLUE + BOLD + "== " + text + " ==" + RESET)


def read_file(path):
    try:
        with open(path, "r") as f:
            return f.read().strip()
    except Exception:
        return ""


def get_usb_devices():
    found = set()

    output = command(["termux-usb", "-l"])
    if output:
        try:
            data = json.loads(output)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        found.add(
                            str(item.get("device", item.get("path", item)))
                        )
                    else:
                        found.add(str(item))
        except Exception:
            for line in output.splitlines():
                if line.strip():
                    found.add(line.strip())

    base = "/sys/bus/usb/devices"
    if os.path.isdir(base):
        for item in os.listdir(base):
            path = os.path.join(base, item)
            vendor = read_file(path + "/idVendor")
            product = read_file(path + "/idProduct")

            if vendor or product:
                found.add(
                    f"{item} VID:{vendor or '?'} PID:{product or '?'}"
                )

    return found


def adb_devices():
    output = command(["adb", "devices"], timeout=6)
    devices = set()

    if not output:
        return devices

    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            devices.add((parts[0], parts[1]))

    return devices


def device_info(serial):
    def prop(name):
        return command([
            "adb", "-s", serial, "shell", "getprop", name
        ], timeout=5)

    manufacturer = prop("ro.product.manufacturer")
    brand = prop("ro.product.brand")
    model = prop("ro.product.model")

    print("\n" + GREEN + "[TWRP] DISPOSITIVO RECONHECIDO" + RESET)
    print("  Fabricante:  " + (manufacturer or "Desconhecido"))
    print("  Marca:       " + (brand or "Desconhecida"))
    print("  Modelo:      " + (model or "Desconhecido"))


def monitor():
    global running, last_devices, last_usb

    while running:
        try:
            devices = adb_devices()
            usb = get_usb_devices()

            with lock:
                added = devices - last_devices
                removed = last_devices - devices
                usb_added = usb - last_usb
                usb_removed = last_usb - usb

                for serial, status in added:
                    if status == "device":
                        print(
                            "\n" + GREEN +
                            "[USB] NOVO CELULAR DETECTADO" +
                            RESET
                        )
                        device_info(serial)

                    elif status == "unauthorized":
                        print(
                            "\n" + YELLOW +
                            "[USB] ADB AGUARDANDO AUTORIZAÇÃO" +
                            RESET
                        )

                    else:
                        print(
                            "\n[USB] Dispositivo: " +
                            serial + " (" + status + ")"
                        )

                for serial, status in removed:
                    print(
                        "\n" + YELLOW +
                        "[USB] DISPOSITIVO DESCONECTADO" +
                        RESET
                    )

                for item in usb_added:
                    print(
                        "\n" + BLUE +
                        "[USB/OTG] NOVO DISPOSITIVO USB: " +
                        item + RESET
                    )

                for item in usb_removed:
                    print(
                        "\n" + YELLOW +
                        "[USB/OTG] USB REMOVIDO: " +
                        item + RESET
                    )

                last_devices = devices
                last_usb = usb

        except Exception as e:
            print("\n[MONITOR] " + str(e))

        time.sleep(2)


def usb_status():
    title("USB / OTG SCANNER")

    print(
        "USB state:",
        command(["getprop", "sys.usb.state"]) or "Indisponível"
    )

    print("\nDispositivos USB:")
    devices = get_usb_devices()

    if devices:
        for item in sorted(devices):
            print("  -", item)
    else:
        print("  Nenhum dispositivo USB identificado.")

    print("\nADB:")
    devices = adb_devices()

    if devices:
        for serial, status in devices:
            print("  -", serial, status)
            if status == "device":
                device_info(serial)
    else:
        print("  Nenhum dispositivo ADB encontrado.")


def storage_info():
    title("STORAGE INFORMATION")
    print(command(["df", "-h"]) or "Não foi possível consultar.")


def file_browser():
    title("FILE BROWSER")

    path = input("Diretório [HOME]: ").strip()
    path = path or os.path.expanduser("~")

    if not os.path.isdir(path):
        print(RED + "Diretório não encontrado." + RESET)
        return

    try:
        for item in os.listdir(path):
            full = os.path.join(path, item)
            prefix = "[DIR] " if os.path.isdir(full) else "[FILE]"
            print(prefix, item)

    except Exception as e:
        print("Erro:", e)


def zip_analyzer():
    title("ZIP ANALYZER")

    path = input("Caminho do ZIP: ").strip()

    if not os.path.isfile(path):
        print("Arquivo não encontrado.")
        return

    if not shutil.which("unzip"):
        print("Instale com: pkg install unzip")
        return

    print(command(["unzip", "-l", path], timeout=15))


def image_inspector():
    title("IMAGE INSPECTOR")

    path = input("Caminho da imagem: ").strip()

    if not os.path.isfile(path):
        print("Arquivo não encontrado.")
        return

    print("Arquivo:", path)
    print("Tamanho:", os.path.getsize(path), "bytes")
    print("Tipo:", command(["file", path]) or "Não identificado")


def system_info():
    title("SYSTEM INFORMATION")

    props = [
        "ro.product.manufacturer",
        "ro.product.model",
        "ro.product.device",
        "ro.build.version.release",
        "ro.build.version.sdk",
        "ro.build.version.security_patch"
    ]

    for key in props:
        print(
            key + ": " +
            (command(["getprop", key]) or "N/A")
        )


def device_information():
    title("CONNECTED DEVICES")

    devices = adb_devices()

    if not devices:
        print("Nenhum dispositivo ADB autorizado.")
        print(
            "Confira a depuração USB e a autorização "
            "no outro aparelho."
        )
        return

    for serial, status in devices:
        print("\nStatus:", status)

        if status == "device":
            device_info(serial)


def settings():
    title("SETTINGS")

    print("Intervalo do monitor: 2 segundos")
    print("Detecção automática: ativa")
    print("Interface: TWRP CLI")
    print("Modo: leitura e diagnóstico")
    print("Reconhecimento: fabricante, marca e modelo")


def menu():
    while True:
        print("\n" + BLUE + "┌──────────────────────────────────────┐")
        print("│          TWRP CONTROL PANEL          │")
        print("├──────────────────────────────────────┤" + RESET)
        print("│ [1] DEVICE INFORMATION               │")
        print("│ [2] USB / OTG SCANNER                │")
        print("│ [3] ADB DEVICES                      │")
        print("│ [4] STORAGE INFORMATION              │")
        print("│ [5] FILE BROWSER                     │")
        print("│ [6] ZIP ANALYZER                     │")
        print("│ [7] IMAGE INSPECTOR                  │")
        print("│ [8] SYSTEM INFORMATION               │")
        print("│ [9] SETTINGS                         │")
        print("│ [0] EXIT                             │")
        print(BLUE + "└──────────────────────────────────────┘" + RESET)

        choice = input(prompt()).strip()

        actions = {
            "1": device_information,
            "2": usb_status,
            "3": device_information,
            "4": storage_info,
            "5": file_browser,
            "6": zip_analyzer,
            "7": image_inspector,
            "8": system_info,
            "9": settings
        }

        if choice == "0":
            return

        action = actions.get(choice)

        if action:
            action()
        else:
            print(RED + "Opção inválida." + RESET)


def main():
    global running

    banner()

    print(GREEN + "[USB AUTO-DETECT] ACTIVE" + RESET)
    print(YELLOW + "[USB] Aguardando dispositivos..." + RESET)

    thread = threading.Thread(
        target=monitor,
        daemon=True
    )
    thread.start()

    try:
        menu()

    finally:
        running = False
        print("\n" + BLUE + "TWRP encerrado." + RESET)


if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        running = False
        print("\nTWRP interrompido.")
