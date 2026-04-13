import asyncio
import tkinter as tk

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
    await asyncio.sleep(0.6)
    publisher.stop()


def send_command(target: str, base_cmd: str):
    global click_seq
    click_seq += 1
    payload = f"{target}:{base_cmd}#{click_seq}"
    asyncio.run(send_ble_command(payload))


def make_sound_button(parent, text, command):
    return tk.Button(
        parent,
        text=text,
        width=4,
        height=1,
        font=("Segoe UI", 10, "bold"),
        bg="#2d89ef",
        fg="white",
        activebackground="#1f5faa",
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        command=command,
    )


def make_action_button(parent, text, bg, command):
    return tk.Button(
        parent,
        text=text,
        font=("Segoe UI", 10, "bold"),
        bg=bg,
        fg="white",
        activebackground=bg,
        activeforeground="white",
        relief="flat",
        bd=0,
        padx=10,
        pady=6,
        cursor="hand2",
        command=command,
    )


def create_player_card(parent, title, target, player_cmd_prefix, stop_cmd, status_var):
    card = tk.Frame(parent, bg="#2b2b2b", bd=0, highlightthickness=1, highlightbackground="#3a3a3a")
    card.pack(side="left", padx=8, pady=8, fill="y")

    tk.Label(
        card,
        text=title,
        font=("Segoe UI", 11, "bold"),
        bg="#2b2b2b",
        fg="white",
        pady=8,
    ).pack()

    sounds_frame = tk.Frame(card, bg="#2b2b2b")
    sounds_frame.pack(padx=10, pady=(0, 8))

    def send_and_update(base_cmd: str, label_text: str):
        status_var.set(f"Sende: {label_text}")
        parent.update_idletasks()
        try:
            send_command(target, base_cmd)
            status_var.set(f"Fertig: {label_text}")
        except Exception as e:
            status_var.set(f"Fehler: {e}")

    for i in range(1, 16):
        btn = make_sound_button(
            sounds_frame,
            str(i),
            lambda i=i: send_and_update(f"{player_cmd_prefix}_PLAY{i}", f"{title} Sound {i}"),
        )
        r = (i - 1) // 3
        c = (i - 1) % 3
        btn.grid(row=r, column=c, padx=4, pady=4, sticky="nsew")

    stop_button = make_action_button(
        card,
        "STOP",
        "#d13438",
        lambda: send_and_update(stop_cmd, f"{title} STOP"),
    )
    stop_button.pack(fill="x", padx=10, pady=(0, 10))

    vol_var = tk.IntVar(value=20)

    vol_frame = tk.Frame(card, bg="#2b2b2b")
    vol_frame.pack(fill="x", padx=10, pady=(0, 10))

    tk.Label(
        vol_frame,
        text="Lautstärke",
        font=("Segoe UI", 9, "bold"),
        bg="#2b2b2b",
        fg="#d0d0d0",
    ).pack(anchor="w")

    value_label = tk.Label(
        vol_frame,
        text="20",
        font=("Segoe UI", 9),
        bg="#2b2b2b",
        fg="#9fd3ff",
    )
    value_label.pack(anchor="e")

    def on_volume_change(value):
        value_label.config(text=str(int(float(value))))

    scale = tk.Scale(
        vol_frame,
        from_=0,
        to=30,
        orient=tk.HORIZONTAL,
        variable=vol_var,
        length=160,
        bg="#2b2b2b",
        fg="white",
        troughcolor="#444444",
        highlightthickness=0,
        activebackground="#2d89ef",
        command=on_volume_change,
    )
    scale.pack()

    vol_number = "1" if player_cmd_prefix == "P1" else "2"

    set_vol_button = make_action_button(
        vol_frame,
        "Set Volume",
        "#107c10",
        lambda: send_and_update(f"VOL{vol_number}{vol_var.get()}", f"{title} VOL {vol_var.get()}"),
    )
    set_vol_button.pack(fill="x", pady=(6, 0))

    return card


def main():
    root = tk.Tk()
    root.title("Pico BLE Control Panel")
    root.configure(bg="#1e1e1e")
    root.resizable(True, True)

    status_var = tk.StringVar(value="Bereit.")

    header = tk.Frame(root, bg="#1e1e1e")
    header.pack(fill="x", padx=16, pady=(14, 8))

    tk.Label(
        header,
        text="Pico BLE Control Panel",
        font=("Segoe UI", 18, "bold"),
        bg="#1e1e1e",
        fg="white",
    ).pack(anchor="w")

    tk.Label(
        header,
        text="Player 1-2 = A   |   3-4 = B   |   5-6 = C   |   7-8 = D",
        font=("Segoe UI", 10),
        bg="#1e1e1e",
        fg="#bdbdbd",
    ).pack(anchor="w", pady=(2, 0))

    status_bar = tk.Label(
        root,
        textvariable=status_var,
        font=("Segoe UI", 10, "bold"),
        bg="#333333",
        fg="white",
        anchor="w",
        padx=12,
        pady=8,
    )
    status_bar.pack(fill="x", padx=16, pady=(0, 10))

    # Zwei Reihen mit je 4 Playern
    row1 = tk.Frame(root, bg="#1e1e1e")
    row1.pack(fill="x", padx=12)

    row2 = tk.Frame(root, bg="#1e1e1e")
    row2.pack(fill="x", padx=12, pady=(0, 12))

    create_player_card(row1, "Player 1  (A:P1)", "A", "P1", "STOP1", status_var)
    create_player_card(row1, "Player 2  (A:P2)", "A", "P2", "STOP2", status_var)
    create_player_card(row1, "Player 3  (B:P1)", "B", "P1", "STOP1", status_var)
    create_player_card(row1, "Player 4  (B:P2)", "B", "P2", "STOP2", status_var)

    create_player_card(row2, "Player 5  (C:P1)", "C", "P1", "STOP1", status_var)
    create_player_card(row2, "Player 6  (C:P2)", "C", "P2", "STOP2", status_var)
    create_player_card(row2, "Player 7  (D:P1)", "D", "P1", "STOP1", status_var)
    create_player_card(row2, "Player 8  (D:P2)", "D", "P2", "STOP2", status_var)

    root.mainloop()


if __name__ == "__main__":
    main()