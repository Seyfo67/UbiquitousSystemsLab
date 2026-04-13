import asyncio
import tkinter as tk
from functools import partial

from winrt.windows.devices.bluetooth.advertisement import (
    BluetoothLEAdvertisementPublisher,
    BluetoothLEManufacturerData,
)
from winrt.windows.storage.streams import DataWriter

click_seq = 0


async def send_ble_command(payload: str):
    publisher = BluetoothLEAdvertisementPublisher()

    md = BluetoothLEManufacturerData()
    md.company_id = 0xFFFF

    writer = DataWriter()
    writer.write_string(payload)
    md.data = writer.detach_buffer()

    adv = publisher.advertisement
    adv.manufacturer_data.clear()
    adv.manufacturer_data.append(md)

    publisher.start()
    await asyncio.sleep(1)
    publisher.stop()


def send_command(target: str, base_cmd: str):
    global click_seq
    click_seq += 1
    payload = f"{target}:{base_cmd}#{click_seq}"
    asyncio.run(send_ble_command(payload))


def main():
    root = tk.Tk()
    root.title("Pico BLE Control (A-D / 8 Player)")
    root.resizable(False, False)

    status_var = tk.StringVar(value="Bereit.")

    tk.Label(
        root,
        text="Pico BLE Control (A-D)",
        font=("Segoe UI", 14, "bold"),
    ).grid(row=0, column=0, columnspan=8, pady=10)

    headers = [
        "P1\nA:P1",
        "P2\nA:P2",
        "P3\nB:P1",
        "P4\nB:P2",
        "P5\nC:P1",
        "P6\nC:P2",
        "P7\nD:P1",
        "P8\nD:P2",
    ]

    for col, text in enumerate(headers):
        tk.Label(root, text=text, font=("Segoe UI", 10, "bold")).grid(
            row=1, column=col, padx=2, pady=2
        )

    def send(target, cmd):
        status_var.set(f"Sende {target}:{cmd}")
        root.update_idletasks()
        try:
            send_command(target, cmd)
            status_var.set(f"Fertig: {target}:{cmd}")
        except Exception as e:
            status_var.set(f"Fehler: {e}")
            print("Fehler:", e)

    # SOUND BUTTONS
    for i in range(1, 16):
        configs = [
            ("A", f"P1_PLAY{i}"),
            ("A", f"P2_PLAY{i}"),
            ("B", f"P1_PLAY{i}"),
            ("B", f"P2_PLAY{i}"),
            ("C", f"P1_PLAY{i}"),
            ("C", f"P2_PLAY{i}"),
            ("D", f"P1_PLAY{i}"),
            ("D", f"P2_PLAY{i}"),
        ]

        for col, (t, c) in enumerate(configs):
            tk.Button(
                root,
                text=f"{i}",
                width=5,
                command=partial(send, t, c),
            ).grid(row=i + 2, column=col, padx=2, pady=2)

    # STOP BUTTONS
    stop_cfg = [
        ("A", "STOP1"),
        ("A", "STOP2"),
        ("B", "STOP1"),
        ("B", "STOP2"),
        ("C", "STOP1"),
        ("C", "STOP2"),
        ("D", "STOP1"),
        ("D", "STOP2"),
    ]

    for col, (t, c) in enumerate(stop_cfg):
        tk.Button(
            root,
            text="STOP",
            fg="red",
            width=5,
            command=partial(send, t, c),
        ).grid(row=20, column=col, padx=2, pady=5)

    tk.Label(root, textvariable=status_var).grid(
        row=21, column=0, columnspan=8, pady=(5, 10)
    )

    # ---------- VOLUME ----------
    vol_frame = tk.Frame(root)
    vol_frame.grid(row=22, column=0, columnspan=8, pady=(10, 10))

    tk.Label(
        vol_frame,
        text="Lautstärke (0–30)",
        font=("Segoe UI", 10, "bold"),
    ).grid(row=0, column=0, columnspan=3, pady=5)

    vol_vars = []

    players = [
        ("A", "VOL1", "P1"),
        ("A", "VOL2", "P2"),
        ("B", "VOL1", "P3"),
        ("B", "VOL2", "P4"),
        ("C", "VOL1", "P5"),
        ("C", "VOL2", "P6"),
        ("D", "VOL1", "P7"),
        ("D", "VOL2", "P8"),
    ]

    for i, (target, cmd, label) in enumerate(players):
        var = tk.IntVar(value=20)
        vol_vars.append(var)

        tk.Label(vol_frame, text=label).grid(row=i + 1, column=0, padx=5, sticky="w")

        tk.Scale(
            vol_frame,
            from_=0,
            to=30,
            orient=tk.HORIZONTAL,
            variable=var,
            length=120,
        ).grid(row=i + 1, column=1, padx=5)

        tk.Button(
            vol_frame,
            text="Set",
            command=lambda t=target, c=cmd, v=var: send(t, f"{c}{v.get()}"),
        ).grid(row=i + 1, column=2, padx=5)

    root.mainloop()


if __name__ == "__main__":
    main()