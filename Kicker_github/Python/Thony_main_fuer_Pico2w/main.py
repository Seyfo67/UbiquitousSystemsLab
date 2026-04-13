from machine import UART, Pin
import bluetooth
from micropython import const
import time

# =========================================================
# Geräte-iD (dieser Pico = A)
# =========================================================
DEVICE_ID = "A"


# ---------- LED ----------
led = Pin("LED", Pin.OUT)
led.off()

def blink(times=1, duration=80):
    for _ in range(times):
        led.off()
        time.sleep_ms(duration)
        led.on()
        time.sleep_ms(duration)
    led.on()


# ---------- DfPlayer ----------
uart1 = UART(0, baudrate=9600, tx=Pin(0))  # DFPlayer 1
uart2 = UART(1, baudrate=9600, tx=Pin(4))  # DFplayer 2

def df_send(uart, cmd, p1=0, p2=0):
    uart.write(bytes([0x7E, 0xFF, 0x06, cmd, 0x00, p1, p2, 0xEF]))

def df1_play(track):
    df_send(uart1, 0x03, track >> 8, track & 0xFF)

def df2_play(track):
    df_send(uart2, 0x03, track >> 8, track & 0xFF)

def df1_stop():
    df_send(uart1, 0x16)

def df2_stop():
    df_send(uart2, 0x16)

def df1_set_volume(level):
    level = max(0, min(30, level))
    df_send(uart1, 0x06, 0, level)

def df2_set_volume(level):
    level = max(0, min(30, level))
    df_send(uart2, 0x06, 0, level)


# ---------- BLE ----------
_IRQ_SCAN_RESULT = const(5)
_ADV_TYPE_MANUFACTURER_DATA = const(0xFF)

ble = bluetooth.BLE()
ble.active(True)

last_play_cmd = None


def get_manufacturer_string(adv_data):
    i = 0
    while i + 1 < len(adv_data):
        length = adv_data[i]
        if length == 0:
            break

        ad_type = adv_data[i + 1]

        if ad_type == _ADV_TYPE_MANUFACTURER_DATA:
            payload = adv_data[i + 2 : i + 1 + length]

            if len(payload) <= 2:
                return None

            raw = bytes(payload[2:])

            try:
                return raw.decode("utf-8", "ignore")
            except:
                return None

        i += 1 + length

    return None


def handle_command(msg):
    global last_play_cmd

    full = msg.strip().upper()

    if ":" not in full:
        return

    target, cmd_full = full.split(":", 1)

    # ❗ nur Befehhle für Pico A ausführen
    if target != DEVICE_ID:
        return

    base = cmd_full.split("#", 1)[0]

    if base.startswith("P1_PLAY") or base.startswith("P2_PLAY"):
        if cmd_full == last_play_cmd:
            return
        last_play_cmd = cmd_full

    print("Pico A empfängt:", cmd_full)

    if base.startswith("P1_PLAY"):
        track = int(base[7:])
        blink(2)
        df1_stop()
        time.sleep_ms(50)
        df1_play(track)

    elif base.startswith("P2_PLAY"):
        track = int(base[7:])
        blink(3)
        df2_stop()
        time.sleep_ms(50)
        df2_play(track)

    elif base == "STOP1":
        blink(1)
        df1_stop()

    elif base == "STOP2":
        blink(1)
        df2_stop()

    elif base.startswith("VOL1"):
        level = int(base[4:])
        df1_set_volume(level)

    elif base.startswith("VOL2"):
        level = int(base[4:])
        df2_set_volume(level)


def bt_irq(event, data):
    if event == _IRQ_SCAN_RESULT:
        _, _, _, rssi, adv_data = data
        msg = get_manufacturer_string(adv_data)
        if msg:
            print("BLE:", msg, "RSSI", rssi)
            handle_command(msg)


ble.irq(bt_irq)


# ---------- Startd ----------
time.sleep(2)

df1_set_volume(20)
df2_set_volume(20)

print("Pico A gestartet")
print("Warte auf BLE Kommandos...")

ble.gap_scan(0, 30000, 30000)

while True:
    time.sleep(1)