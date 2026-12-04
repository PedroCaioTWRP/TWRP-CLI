#!/usr/bin/env python3
import os
import sys
import json
import time
import shutil
import zipfile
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
VERSION = "6.0.1"
running = True
last_devices = set()
last_usb = set()
monitor_lock = threading.Lock()


def command(args, timeout=6):
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.stdout.strip()
    except FileNotFoundError:
        return ""
    except subprocess.TimeoutExpired:
        return ""
    except Exception:
        return ""


def clear():
    os.system("clear")


def banner():
    print(BLUE + BOLD + r"""
  ████████╗██╗    ██╗██████╗ ██████╗
     ██║   ██║    ██║██╔══██╗██╔══██╗
     ██║   ██║ █╗ ██║██████╔╝██████╔╝
     ██║   ██║███╗██║██╔═══╝ ██╔═══╝
     ╚███╔███╔╝██║     ██║
      ╚═╝  ╚══╝ ╚═╝     ╚═╝
""" + RESET)
    print(WHITE + "          TWRP DEVICE MANAGER CLI" + RESET)
    print(GRAY + f"          Version {VERSION} | Android / Termux" + RESET)
    print(BLUE + "  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" + RESET)


def prompt():
    return BLUE + BOLD + "TWRP" + GRAY + "@termux" + WHITE + " ❯ " + RESET


def title(value):
    print("\n" + BLUE + BOLD + "━━ " + value + " ━━" + RESET)


def pause():
    input("\n" + GRAY + "Pressione ENTER para continuar..." + RESET)


def read_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def get_usb_devices():
    found = set()

    if shutil.which("termux-usb"):
        output = command(["termux-usb", "-l"])
        if output:
            try:
                data = json.loads(output)
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            found.add(str(item.get("device", item.get("path", item))))
                        else:
                            found.add(str(item))
            except Exception:
                for line in output.splitlines():
                    if line.strip():
                        found.add(line.strip())

    base = "/sys/bus/usb/devices"
    if os.path.isdir(base):
        try:
            for item in os.listdir(base):
                path = os.path.join(base, item)
                vendor = read_file(path + "/idVendor")
                product = read_file(path + "/idProduct")
                manufacturer = read_file(path + "/manufacturer")
                product_name = read_file(path + "/product")

                if vendor or product:
                    description = (
                        f"{item} | VID:{vendor or '?'} "
                        f"PID:{product or '?'}"
                    )
                    if manufacturer:
                        description += f" | {manufacturer}"
                    if product_name:
                        description += f" | {product_name}"
                    found.add(description)
        except Exception:
            pass

    return found


def adb_devices():
    output = command(["adb", "devices"], timeout=8)
    devices = set()

    if not output:
        return devices

    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            devices.add((parts[0], parts[1]))

    return devices


def adb_property(serial, prop):
    return command([
        "adb", "-s", serial, "shell", "getprop", prop
    ], timeout=6)


def device_info(serial):
    manufacturer = adb_property(serial, "ro.product.manufacturer")
    brand = adb_property(serial, "ro.product.brand")
    model = adb_property(serial, "ro.product.model")
    device = adb_property(serial, "ro.product.device")
    android = adb_property(serial, "ro.build.version.release")

    print("\n" + GREEN + "┌── DISPOSITIVO RECONHECIDO ──" + RESET)
    print("  Fabricante: " + (manufacturer or "Desconhecido"))
    print("  Marca:      " + (brand or "Desconhecida"))
    print("  Modelo:     " + (model or "Desconhecido"))
    print("  Codinome:   " + (device or "Desconhecido"))
    print("  Android:    " + (android or "Desconhecido"))
    print(GREEN + "└─────────────────────────────" + RESET)


def monitor():
    global running, last_devices, last_usb

    while running:
        try:
            devices = adb_devices()
            usb = get_usb_devices()

            with monitor_lock:
                added = devices - last_devices
                removed = last_devices - devices
                usb_added = usb - last_usb
                usb_removed = last_usb - usb

                for serial, status in added:
                    if status == "device":
                        print("\n" + GREEN + "[ADB] NOVO DISPOSITIVO AUTORIZADO" + RESET)
                        device_info(serial)
                    elif status == "unauthorized":
                        print("\n" + YELLOW + "[ADB] Aguardando autorização no aparelho." + RESET)
                    else:
                        print(f"\n{YELLOW}[ADB] {serial}: {status}{RESET}")

                for serial, status in removed:
                    print(f"\n{YELLOW}[ADB] Dispositivo desconectado: {serial}{RESET}")

                for item in usb_added:
                    print(f"\n{BLUE}[USB/OTG] Conectado: {item}{RESET}")

                for item in usb_removed:
                    print(f"\n{YELLOW}[USB/OTG] Desconectado: {item}{RESET}")

                last_devices = devices
                last_usb = usb

        except Exception as error:
            print("\n" + RED + "[MONITOR] " + str(error) + RESET)

        time.sleep(2)


def usb_status():
    title("USB / OTG SCANNER")

    print("Estado USB do Android:")
    print(" ", command(["getprop", "sys.usb.state"]) or "Indisponível")

    print("\nDispositivos USB detectados:")
    usb = get_usb_devices()

    if usb:
        for item in sorted(usb):
            print("  •", item)
    else:
        print("  Nenhum dispositivo USB visível para o Termux.")
        print(GRAY + "  Acesso ao USB pode depender do Android e do Termux:API." + RESET)

    print("\nConexões ADB:")
    devices = adb_devices()

    if devices:
        for serial, status in sorted(devices):
            print(f"  • {serial}: {status}")
            if status == "device":
                device_info(serial)
    else:
        print("  Nenhum dispositivo ADB encontrado.")

    print("\n" + GRAY + "VID/PID identifica o USB; modelo completo exige ADB autorizado." + RESET)


def storage_info():
    title("STORAGE INFORMATION")
    print(command(["df", "-h"]) or "Não foi possível consultar o armazenamento.")


def file_browser():
    title("FILE BROWSER")
    default_path = os.path.expanduser("~")
    path = input(f"Diretório [{default_path}]: ").strip() or default_path

    while True:
        if not os.path.isdir(path):
            print(RED + "Diretório não encontrado." + RESET)
            return

        print("\n" + BLUE + "Local: " + path + RESET)

        try:
            entries = sorted(os.listdir(path), key=str.lower)
        except PermissionError:
            print(RED + "Sem permissão para acessar este diretório." + RESET)
            return
        except Exception as error:
            print("Erro:", error)
            return

        for index, item in enumerate(entries, 1):
            full = os.path.join(path, item)
            kind = "[DIR] " if os.path.isdir(full) else "[FILE]"
            print(f"  {index:>3}. {kind} {item}")

        print("\n  [..] Voltar")
        print("  [0]  Sair")
        choice = input(prompt()).strip()

        if choice == "0":
            return
        if choice == "..":
            parent = os.path.dirname(path)
            if parent and parent != path:
                path = parent
            continue

        if not choice.isdigit():
            print(YELLOW + "Escolha inválida." + RESET)
            continue

        number = int(choice)
        if number < 1 or number > len(entries):
            print(YELLOW + "Número fora da lista." + RESET)
            continue

        selected = os.path.join(path, entries[number - 1])
        if os.path.isdir(selected):
            path = selected
        else:
            print("\nArquivo:", selected)
            print("Tamanho:", os.path.getsize(selected), "bytes")
            print(GRAY + "Este navegador apenas lista e consulta arquivos." + RESET)


def zip_analyzer():
    title("ZIP ANALYZER")
    path = input("Caminho do arquivo ZIP: ").strip()

    if not os.path.isfile(path):
        print(RED + "Arquivo não encontrado." + RESET)
        return

    try:
        with zipfile.ZipFile(path, "r") as archive:
            entries = archive.infolist()
            print("\nArquivo:", path)
            print("Quantidade de itens:", len(entries))
            print("Tamanho compactado:", os.path.getsize(path), "bytes")
            print("\nConteúdo:")

            for item in entries[:200]:
                kind = "DIR " if item.is_dir() else "FILE"
                print(f"  [{kind}] {item.filename} ({item.file_size} bytes)")

            if len(entries) > 200:
                print(f"\n... mais {len(entries) - 200} itens.")

            bad = archive.testzip()
            if bad:
                print(RED + "\nVerificação: possível erro no item " + bad + RESET)
            else:
                print(GREEN + "\nVerificação ZIP: OK" + RESET)

    except zipfile.BadZipFile:
        print(RED + "O arquivo não é um ZIP válido ou está danificado." + RESET)
    except Exception as error:
        print(RED + "Erro: " + str(error) + RESET)


def image_inspector():
    title("IMAGE INSPECTOR")
    path = input("Caminho da imagem: ").strip()

    if not os.path.isfile(path):
        print(RED + "Arquivo não encontrado." + RESET)
        return

    print("\nArquivo:", path)
    print("Tamanho:", os.path.getsize(path), "bytes")
    print("Tipo:", command(["file", path]) or "Não identificado")


def system_info():
    title("SYSTEM INFORMATION")

    props = [
        ("Fabricante", "ro.product.manufacturer"),
        ("Marca", "ro.product.brand"),
        ("Modelo", "ro.product.model"),
        ("Dispositivo", "ro.product.device"),
        ("Android", "ro.build.version.release"),
        ("SDK", "ro.build.version.sdk"),
        ("Patch de segurança", "ro.build.version.security_patch"),
        ("Estado USB", "sys.usb.state"),
        ("Arquitetura", "ro.product.cpu.abi")
    ]

    for label, key in props:
        value = command(["getprop", key]) or "N/A"
        print(f"{label:22}: {value}")


def device_information():
    title("CONNECTED DEVICES")
    devices = adb_devices()

    if not devices:
        print("Nenhum dispositivo ADB encontrado.")
        print("Ative a depuração USB no aparelho conectado e autorize a conexão.")
        return

    for serial, status in sorted(devices):
        print(f"\nSerial: {serial}")
        print("Status:", status)

        if status == "device":
            device_info(serial)
        elif status == "unauthorized":
            print(YELLOW + "Autorize a depuração USB na tela do aparelho." + RESET)
        elif status == "offline":
            print(YELLOW + "O dispositivo está offline para ADB." + RESET)


def settings():
    title("SETTINGS")
    print("Aplicativo:              TWRP Device Manager CLI")
    print("Versão:                  " + VERSION)
    print("Monitor USB:             ativo")
    print("Intervalo de verificação: 2 segundos")
    print("Reconhecimento ADB:      fabricante, marca e modelo")
    print("Modo:                    diagnóstico e leitura")
    print("Root:                    não necessário")
    print("Recovery oficial:        não é um recovery TWRP")


def menu():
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

        if choice == "0":
            return

        action = actions.get(choice)
        if action:
            action()
            pause()
        else:
            print(RED + "Opção inválida." + RESET)


def main():
    global running

    clear()
    banner()
    print(GREEN + "[USB AUTO-DETECT] ATIVO" + RESET)
    print(YELLOW + "[USB] Monitorando conexões..." + RESET)
    print(GRAY + "Conecte um aparelho; o reconhecimento do modelo depende do ADB." + RESET)

    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()

    try:
        menu()
    finally:
        running = False
        print("\n" + BLUE + "TWRP CLI encerrado." + RESET)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        running = False
        print("\n" + YELLOW + "TWRP interrompido." + RESET)
