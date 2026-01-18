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
        print("Verwendung: py -3.10 ble_trigger.py <triggername>")
        print("Beispiel:   py -3.10 ble_trigger.py LAPTOP_TRIGGER1")
        return

    trigger_name = sys.argv[1]
    print("Sende BLE-Trigger (ManufacturerData):", trigger_name)

    # Publisher ohne Argument erstellen
    publisher = BluetoothLEAdvertisementPublisher()

    # --- Payload konfigurieren (erforderlich!) ---
    # ManufacturerData anlegen
    md = BluetoothLEManufacturerData()
    md.company_id = 0xFFFF  # Test-ID (für eigene Zwecke ok)

    # Trigger-Text in ein IBuffer schreiben
    writer = DataWriter()
    writer.write_string(trigger_name)
    md.data = writer.detach_buffer()

    # ManufacturerData dem Advertisement hinzufügen
    adv = publisher.advertisement
    adv.manufacturer_data.append(md)

    # Status-Callback (nur für Debug-Ausgabe)
    def on_status_changed(sender, args):
        status = args.status
        if status == BluetoothLEAdvertisementPublisherStatus.STARTED:
            print("Advertising gestartet...")
        elif status == BluetoothLEAdvertisementPublisherStatus.STOPPED:
            print("Advertising gestoppt.")
        elif status == BluetoothLEAdvertisementPublisherStatus.ABORTED:
            # Fehler genauer ausgeben
            print("Advertising ABORTED, Error:", args.error)
        else:
            print("Status:", status)

    publisher.add_status_changed(on_status_changed)

    # Jetzt sollte Start() gültig sein
    publisher.start()

    # 3 Sekunden lang senden
    #await asyncio.sleep(3)
    await asyncio.sleep(1)


    publisher.stop()


if __name__ == "__main__":
    asyncio.run(main())
