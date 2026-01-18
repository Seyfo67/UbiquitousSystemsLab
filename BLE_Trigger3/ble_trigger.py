import sys
import asyncio

from winrt.windows.devices.bluetooth.advertisement import (
    BluetoothLEAdvertisementPublisher,
    BluetoothLEAdvertisementPublisherStatus,
    BluetoothLEManufacturerData,
)
from winrt.windows.storage.streams import DataWriter


async def main():
    if len(sys.argv) < 2:
        print("Verwendung:")
        print("  py -3.10 ble_trigger.py P1_PLAY1   # DFPlayer 1, Track 1")
        print("  py -3.10 ble_trigger.py P2_PLAY8   # DFPlayer 2, Track 8")
        print("  py -3.10 ble_trigger.py STOP1      # DFPlayer 1 stoppen")
        print("  py -3.10 ble_trigger.py STOP2      # DFPlayer 2 stoppen")
        return

    cmd = sys.argv[1]
    print("Sende BLE-Kommando (ManufacturerData):", cmd)

    publisher = BluetoothLEAdvertisementPublisher()

    # ManufacturerData vorbereiten
    md = BluetoothLEManufacturerData()
    md.company_id = 0xFFFF  # eigene Test-ID

    writer = DataWriter()
    writer.write_string(cmd)
    md.data = writer.detach_buffer()

    adv = publisher.advertisement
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
    # 1 Sekunde senden s
    await asyncio.sleep(1)
    publisher.stop()


if __name__ == "__main__":
    asyncio.run(main())
