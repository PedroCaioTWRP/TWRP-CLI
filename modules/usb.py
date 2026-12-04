import os
import json
import shutil
import subprocess


def run(args, timeout=8):
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    except Exception:
        return ""


def scan_usb():
    devices = []

    if shutil.which("termux-usb"):
        output = run(["termux-usb", "-l"])

        if output:
            try:
                data = json.loads(output)
                if isinstance(data, list):
                    devices.extend(data)
            except json.JSONDecodeError:
                devices.extend(output.splitlines())

    base = "/sys/bus/usb/devices"

    if os.path.isdir(base):
        try:
            for name in os.listdir(base):
                path = os.path.join(base, name)
                vendor = read(path, "idVendor")
                product = read(path, "idProduct")

                if vendor or product:
                    devices.append({
                        "device": name,
                        "vendor_id": vendor,
                        "product_id": product,
                        "manufacturer": read(path, "manufacturer"),
                        "product": read(path, "product")
                    })
        except OSError:
            pass

    return devices


def read(base, filename):
    try:
        with open(os.path.join(base, filename), encoding="utf-8") as file:
            return file.read().strip()
    except OSError:
        return ""


def scan_adb():
    output = run(["adb", "devices", "-l"])
    devices = []

    if not output:
        return devices

    for line in output.splitlines()[1:]:
        parts = line.split()

        if len(parts) >= 2:
            devices.append({
                "serial": parts[0],
                "status": parts[1],
                "details": " ".join(parts[2:])
            })

    return devices


def device_properties(serial):
    properties = {
        "manufacturer": "ro.product.manufacturer",
        "brand": "ro.product.brand",
        "model": "ro.product.model",
        "device": "ro.product.device",
        "android": "ro.build.version.release"
    }

    result = {}

    for name, prop in properties.items():
        result[name] = run([
            "adb", "-s", serial, "shell", "getprop", prop
        ])

    return result


def report():
    print("\n=== USB / OTG SCANNER ===")

    usb = scan_usb()

    if usb:
        for device in usb:
            print(device)
    else:
        print("Nenhum USB visível para o Termux.")

    print("\n=== ADB DEVICES ===")

    adb = scan_adb()

    if not adb:
        print("Nenhum dispositivo ADB encontrado.")
        return

    for device in adb:
        print("\nSerial:", device["serial"])
        print("Status:", device["status"])
        print("Detalhes:", device["details"])

        if device["status"] == "device":
            print("Informações:")
            for key, value in device_properties(device["serial"]).items():
                print(f"  {key}: {value or 'Indisponível'}")
