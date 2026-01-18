import asyncio
import tkinter as tk
from functools import partial

from winrt.windows.devices.bluetooth.advertisement import (
    BluetoothLEAdvertisementPublisher,
    BluetoothLEAdvertisementPublisherStatus,
    BluetoothLEManufacturerData,
)
from winrt.windows.storage.streams import DataWriter


# globale Sequenznummer für Klick-IDs
click_seq = 0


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
            print("Advertising gestartet für", payload)
        elif status == BluetoothLEAdvertisementPublisherStatus.STOPPED:
            print("Advertising gestoppt für", payload)
        elif status == BluetoothLEAdvertisementPublisherStatus.ABORTED:
            print("Advertising ABORTED für", payload, "Error:", args.error)
        else:
            print("Status:", status)

    publisher.add_status_changed(on_status_changed)

    publisher.start()
    await asyncio.sleep(1)
    publisher.stop()


def send_command(base_cmd: str):
    global click_seq
    click_seq += 1
    payload = f"{base_cmd}#{click_seq}"  # z.B. P1_PLAY3#17
    try:
        asyncio.run(send_ble_command(payload))
    except Exception as e:
        print("Fehler beim Senden von", payload, ":", e)


def main():
    root = tk.Tk()
    root.title("Pico2W DFPlayer Control (BLE)")
    root.resizable(False, False)

    title = tk.Label(root, text="Pico2W DFPlayer Steuerung (BLE)", font=("Segoe UI", 14, "bold"))
    title.grid(row=0, column=0, columnspan=3, pady=(10, 10))

    label_p1 = tk.Label(root, text="DFPlayer 1 (P1_PLAYx)", font=("Segoe UI", 11, "bold"))
    label_p1.grid(row=1, column=0, padx=10, pady=(0, 5))

    label_p2 = tk.Label(root, text="DFPlayer 2 (P2_PLAYx)", font=("Segoe UI", 11, "bold"))
    label_p2.grid(row=1, column=1, padx=10, pady=(0, 5))

    status_var = tk.StringVar(value="Bereit.")
    status_label = tk.Label(root, textvariable=status_var, font=("Segoe UI", 10))
    status_label.grid(row=1, column=2, padx=10, pady=(0, 5))

    def send_and_status(base_cmd: str):
        status_var.set(f"Sende: {base_cmd}")
        root.update_idletasks()
        send_command(base_cmd)
        status_var.set(f"Fertig: {base_cmd}")

    # Buttons 1..15 für Player 1 und Player 2
    for i in range(1, 16):
        cmd_p1 = f"P1_PLAY{i}"
        cmd_p2 = f"P2_PLAY{i}"

        b1 = tk.Button(
            root,
            text=f"Sound {i}",
            width=12,
            command=partial(send_and_status, cmd_p1),
        )
        b1.grid(row=i + 1, column=0, padx=10, pady=2)

        b2 = tk.Button(
            root,
            text=f"Sound {i}",
            width=12,
            command=partial(send_and_status, cmd_p2),
        )
        b2.grid(row=i + 1, column=1, padx=10, pady=2)

    # STOP-Buttons
    stop1 = tk.Button(
        root,
        text="STOP 1",
        width=12,
        fg="red",
        command=partial(send_and_status, "STOP1"),
    )
    stop1.grid(row=17, column=0, padx=10, pady=(10, 5))

    stop2 = tk.Button(
        root,
        text="STOP 2",
        width=12,
        fg="red",
        command=partial(send_and_status, "STOP2"),
    )
    stop2.grid(row=17, column=1, padx=10, pady=(10, 5))

    # Lautstärke-Steuerung
    vol_frame = tk.Frame(root)
    vol_frame.grid(row=18, column=0, columnspan=3, pady=(10, 10))

    tk.Label(vol_frame, text="Lautstärke (0–30):", font=("Segoe UI", 10, "bold")).grid(
        row=0, column=0, columnspan=4, pady=(0, 5)
    )

    vol1_var = tk.IntVar(value=20)
    vol2_var = tk.IntVar(value=20)

    tk.Label(vol_frame, text="DFPlayer 1:").grid(row=1, column=0, padx=5)
    vol1_scale = tk.Scale(vol_frame, from_=0, to=30, orient=tk.HORIZONTAL, variable=vol1_var, length=150)
    vol1_scale.grid(row=1, column=1, padx=5)
    vol1_btn = tk.Button(
        vol_frame,
        text="Set VOL1",
        command=lambda: send_and_status(f"VOL1{vol1_var.get()}"),
    )
    vol1_btn.grid(row=1, column=2, padx=5)

    tk.Label(vol_frame, text="DFPlayer 2:").grid(row=2, column=0, padx=5)
    vol2_scale = tk.Scale(vol_frame, from_=0, to=30, orient=tk.HORIZONTAL, variable=vol2_var, length=150)
    vol2_scale.grid(row=2, column=1, padx=5)
    vol2_btn = tk.Button(
        vol_frame,
        text="Set VOL2",
        command=lambda: send_and_status(f"VOL2{vol2_var.get()}"),
    )
    vol2_btn.grid(row=2, column=2, padx=5)

    root.mainloop()


if __name__ == "__main__":
    main()
