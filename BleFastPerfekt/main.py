from machine import UART, Pin
import bluetooth
from micropython import const
import time

# ---------- LED ----------
led = Pin("LED", Pin.OUT)
led.off()

def blink(times=1, duration=80):
    for _ in range(times):
        # kurz ausgehen / angehen = „Blink-Effekt“
        led.off()
        time.sleep_ms(duration)
        led.on()
        time.sleep_ms(duration)
    # nach dem Blinken LED sicher AN lassen
    led.on()


# ---------- DFPlayer ----------

# DFPlayer 1: UART0 TX auf GP0
uart1 = UART(0, baudrate=9600, tx=Pin(0))
# DFPlayer 2: UART1 TX auf GP4
uart2 = UART(1, baudrate=9600, tx=Pin(4))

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
    if level < 0:
        level = 0
    if level > 30:
        level = 30
    df_send(uart1, 0x06, 0, level)

def df2_set_volume(level):
    if level < 0:
        level = 0
    if level > 30:
        level = 30
    df_send(uart2, 0x06, 0, level)


# ---------- BLE-Scanner (ManufacturerData) ----------

_IRQ_SCAN_RESULT = const(5)
_ADV_TYPE_MANUFACTURER_DATA = const(0xFF)

ble = bluetooth.BLE()
ble.active(True)

# Entprellung: gleiche Nachricht (inkl. ID) nur EINMAL ausführen
last_play_cmd = None  # komplette Nachricht mit #ID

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
            except UnicodeError:
                return None
        i += 1 + length
    return None

def handle_command(msg):
    global last_play_cmd

    cmd_full = msg.strip().upper()       # z.B. "P1_PLAY3#42"
    base = cmd_full.split("#", 1)[0]     # z.B. "P1_PLAY3"

    # Entprellung nur für PLAY-Kommandos:
    # gleiche komplette Nachricht (inkl. #ID) nur einmal
    if base.startswith("P1_PLAY") or base.startswith("P2_PLAY"):
        if cmd_full == last_play_cmd:
            # gleiche Werbung vom gleichen Klick -> ignorieren
            return
        last_play_cmd = cmd_full

    print("Kommando empfangen:", cmd_full, "-> Basis:", base)

    # ---- PLAY DFPlayer 1 ----
    if base.startswith("P1_PLAY"):
        try:
            track = int(base[7:])
            print("DFPlayer 1, Track", track)
            blink(2, 80)
            df1_stop()
            time.sleep_ms(50)
            df1_play(track)
        except ValueError:
            print("Ungültiger Track für P1:", base)

    # ---- PLAY DFPlayer 2 ----
    elif base.startswith("P2_PLAY"):
        try:
            track = int(base[7:])
            print("DFPlayer 2, Track", track)
            blink(3, 80)
            df2_stop()
            time.sleep_ms(50)
            df2_play(track)
        except ValueError:
            print("Ungültiger Track für P2:", base)

    # ---- STOP ----
    elif base == "STOP1":
        print("STOP DFPlayer 1")
        blink(1, 120)
        df1_stop()

    elif base == "STOP2":
        print("STOP DFPlayer 2")
        blink(1, 120)
        df2_stop()

    # ---- VOLUME DFPlayer 1 ----
    elif base.startswith("VOL1"):
        try:
            level = int(base[4:])
            print("Lautstärke P1 ->", level)
            df1_set_volume(level)
            blink(1, 60)
        except ValueError:
            print("Ungültige Lautstärke VOL1:", base)

    # ---- VOLUME DFPlayer 2 ----
    elif base.startswith("VOL2"):
        try:
            level = int(base[4:])
            print("Lautstärke P2 ->", level)
            df2_set_volume(level)
            blink(1, 60)
        except ValueError:
            print("Ungültige Lautstärke VOL2:", base)

    else:
        print("Unbekanntes Kommando:", base)

def bt_irq(event, data):
    if event == _IRQ_SCAN_RESULT:
        addr_type, addr, adv_type, rssi, adv_data = data
        msg = get_manufacturer_string(adv_data)
        if not msg:
            return

        print("ManufacturerData:", msg, "RSSI", rssi)
        handle_command(msg)

ble.irq(bt_irq)


# ---------- Start-Setup ----------

time.sleep(2)
df1_set_volume(20)
df2_set_volume(20)
print("Lautstärke gesetzt. Starte BLE-Scan ...")
led.on()   # Pico ist jetzt bereit


ble.gap_scan(0, 30000, 30000)
led.on()
print("Pico2W Scanner bereit. Wartet auf Kommandos (P1_PLAYx, P2_PLAYx, STOP1/2, VOL1xx/VOL2xx).")

while True:
    time.sleep(1)

