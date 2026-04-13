import sys
import asyncio

from winrt.windows.devices.bluetooth.advertisement import (
    BluetoothLEAdvertisementPublisher,
    BluetoothLEAdvertisementPublisherStatus,
    BluetoothLEManufacturerData,
)
from winrt.windows.storage.streams import DataWriter


async def send_ble_command(payload: str):
    print("Sende BLE-Kommando (ManufacturerData):", payload)

    publisher = BluetoothLEAdvertisementPublisher()

    md = BluetoothLEManufacturerData()
    md.company_id = 0xFFFF  # eigene Test-ID

    writer = DataWriter()
    writer.write_string(payload)
    md.data = writer.detach_buffer()

    adv = publisher.advertisement
    adv.manufacturer_data.clear()
    adv.manufacturer_data.append(md)

    def on_status_changed(sender, args):
        status = args.status
        if status == BluetoothLEAdvertisementPublisherStatus.STARTED:
            print("Advertising gestartet...")
        elif status == BluetoothLEAdvertisementPublisherStatus.STOPPED:
            print("Advertising gestoppt.")
        elif status == BluetoothLEAdvertisementPublisherStatus.ABORTED:
            print("Advertising ABORTED, Error:", args.error)
        else:
            print("Status:", status)

    publisher.add_status_changed(on_status_changed)

    publisher.start()
    await asyncio.sleep(1)
    publisher.stop()


def build_payload(target: str, cmd: str) -> str:
    target = target.strip().upper()
    cmd = cmd.strip().upper()
    return f"{target}:{cmd}#1"


async def main():
    if len(sys.argv) < 3:
        print("Verwendung:")
        print("  py -3.10 ble_trigger.py A P1_PLAY1   # Pico A, DFPlayer 1, Track 1")
        print("  py -3.10 ble_trigger.py A P2_PLAY8   # Pico A, DFPlayer 2, Track 8")
        print("  py -3.10 ble_trigger.py A STOP1      # Pico A, DFPlayer 1 stoppen")
        print("  py -3.10 ble_trigger.py A STOP2      # Pico A, DFPlayer 2 stoppen")
        print("  py -3.10 ble_trigger.py B P1_PLAY3   # Pico B, DFPlayer 1, Track 3")
        print("  py -3.10 ble_trigger.py B P2_PLAY4   # Pico B, DFPlayer 2, Track 4")
        print("  py -3.10 ble_trigger.py B VOL125     # Pico B, DFPlayer 1 Lautstärke 25")
        print("  py -3.10 ble_trigger.py B VOL220     # Pico B, DFPlayer 2 Lautstärke 20")
        return

    target = sys.argv[1]
    cmd = sys.argv[2]

    if target.upper() not in ("A", "B"):
        print("Fehler: Ziel muss A oder B sein.")
        return

    payload = build_payload(target, cmd)
    await send_ble_command(payload)


if __name__ == "__main__":
    asyncio.run(main())