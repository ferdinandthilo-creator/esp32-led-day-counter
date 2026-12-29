from machine import Pin, SPI
import network
import ntptime
import random
import time

print("Start in 5 Sekunden - Strg+C zum Abbrechen")
time.sleep(5)

# ---------- Konfiguration ----------
WLAN_SSID     = "XXXXX"
WLAN_PASSWORT = "XXXXX"

STARTDATUM = (YEAR, MONTH, DAY)

BREITENGRAD = XXXXX
LAENGENGRAD = XXXXX

ANZAHL          = 3
UMGEKEHRT       = False
ROTATION        = 90
ABWECHSELND_180 = False
ERSTES_GEDREHT  = False
BAUDRATE        = 250000

SCK, MOSI, CS_PIN = 18, 23, 21
TASTER1_PIN = 27          # Nachricht / Display aus
TASTER2_PIN = 26          # Modus / Helligkeit
TEMPO = 0.04              # Scrollgeschwindigkeit
DOPPEL_FENSTER = 400      # ms fuer Doppelklick
WETTER_INTERVALL = 900    # Sekunden zwischen Wetterabrufen

STUFEN = [1, 3, 7, 15]    # Helligkeitsstufen
stufe_idx = 0

MODUS_TAGE = 0
MODUS_UHR = 1
MODUS_ZEIT_GRAD = 2
modus = MODUS_TAGE

BREITE = ANZAHL * 8

spi = SPI(2, baudrate=BAUDRATE, polarity=0, phase=0,
          sck=Pin(SCK), mosi=Pin(MOSI))
cs = Pin(CS_PIN, Pin.OUT, value=1)
taster1 = Pin(TASTER1_PIN, Pin.IN, Pin.PULL_UP)
taster2 = Pin(TASTER2_PIN, Pin.IN, Pin.PULL_UP)


# ---------- Low level ----------
def _write(paare):
    b = bytearray()
    for reg, wert in (reversed(paare) if UMGEKEHRT else paare):
        b.append(reg)
        b.append(wert)
    cs.value(0)
    spi.write(b)
    time.sleep_us(10)
    cs.value(1)
    time.sleep_us(10)


def send_all(reg, wert):
    _write([(reg, wert)] * ANZAHL)


# ---------- Framebuffer ----------
buf = bytearray(8 * BREITE)


def clear():
    for i in range(len(buf)):
        buf[i] = 0


def pixel(x, y):
    if 0 <= x < BREITE and 0 <= y < 8:
        buf[y * BREITE + x] = 1


def _rotation(m):
    rot = ROTATION
    if ABWECHSELND_180:
        ungerade = (m % 2 == 0) if ERSTES_GEDREHT else (m % 2 == 1)
        if ungerade:
            rot += 180
    return rot % 360


def _quelle(rot, px, py):
    if rot == 90:
        return py, 7 - px
    if rot == 180:
        return 7 - px, 7 - py
    if rot == 270:
        return 7 - py, px
    return px, py


def show():
    for y in range(8):
        paare = []
        for m in range(ANZAHL):
            rot = _rotation(m)
            v = 0
            for px in range(8):
                fx, fy = _quelle(rot, px, y)
                if buf[fy * BREITE + m * 8 + fx]:
                    v |= 1 << (7 - px)
            paare.append((y + 1, v))
        _write(paare)


def init():
    time.sleep(0.3)
    for _ in range(3):
        send_all(0x0F, 0x00)
        send_all(0x09, 0x00)
        send_all(0x0B, 0x07)
        send_all(0x0A, STUFEN[0])
        send_all(0x0C, 0x01)
        for zeile in range(1, 9):
            send_all(zeile, 0x00)
        time.sleep(0.2)
    clear()
    show()


def aus():
    clear()
    show()
    send_all(0x0C, 0x00)


def naechste_helligkeit():
    global stufe_idx
    stufe_idx = (stufe_idx + 1) % len(STUFEN)
    send_all(0x0A, STUFEN[stufe_idx])
    print("Helligkeit:", STUFEN[stufe_idx])


display_aus = False


def display_umschalten():
    """Schaltet die Anzeige aus bzw. wieder ein."""
    global display_aus
    display_aus = not display_aus
    send_all(0x0C, 0x00 if display_aus else 0x01)
    print("Display aus" if display_aus else "Display an")


# ---------- Kleiner Zeichensatz 3x5 ----------
FONT = {
    'A': [0b010, 0b101, 0b111, 0b101, 0b101],
    'B': [0b110, 0b101, 0b110, 0b101, 0b110],
    'C': [0b011, 0b100, 0b100, 0b100, 0b011],
    'D': [0b110, 0b101, 0b101, 0b101, 0b110],
    'E': [0b111, 0b100, 0b110, 0b100, 0b111],
    'F': [0b111, 0b100, 0b110, 0b100, 0b100],
    'G': [0b011, 0b100, 0b101, 0b101, 0b011],
    'H': [0b101, 0b101, 0b111, 0b101, 0b101],
    'I': [0b111, 0b010, 0b010, 0b010, 0b111],
    'J': [0b001, 0b001, 0b001, 0b101, 0b010],
    'K': [0b101, 0b101, 0b110, 0b101, 0b101],
    'L': [0b100, 0b100, 0b100, 0b100, 0b111],
    'M': [0b101, 0b111, 0b111, 0b101, 0b101],
    'N': [0b101, 0b111, 0b111, 0b111, 0b101],
    'O': [0b010, 0b101, 0b101, 0b101, 0b010],
    'P': [0b110, 0b101, 0b110, 0b100, 0b100],
    'Q': [0b010, 0b101, 0b101, 0b111, 0b011],
    'R': [0b110, 0b101, 0b110, 0b101, 0b101],
    'S': [0b011, 0b100, 0b010, 0b001, 0b110],
    'T': [0b111, 0b010, 0b010, 0b010, 0b010],
    'U': [0b101, 0b101, 0b101, 0b101, 0b111],
    'V': [0b101, 0b101, 0b101, 0b101, 0b010],
    'W': [0b101, 0b101, 0b111, 0b111, 0b101],
    'X': [0b101, 0b101, 0b010, 0b101, 0b101],
    'Y': [0b101, 0b101, 0b010, 0b010, 0b010],
    'Z': [0b111, 0b001, 0b010, 0b100, 0b111],
    '0': [0b111, 0b101, 0b101, 0b101, 0b111],
    '1': [0b010, 0b110, 0b010, 0b010, 0b111],
    '2': [0b111, 0b001, 0b111, 0b100, 0b111],
    '3': [0b111, 0b001, 0b111, 0b001, 0b111],
    '4': [0b101, 0b101, 0b111, 0b001, 0b001],
    '5': [0b111, 0b100, 0b111, 0b001, 0b111],
    '6': [0b111, 0b100, 0b111, 0b101, 0b111],
    '7': [0b111, 0b001, 0b010, 0b010, 0b010],
    '8': [0b111, 0b101, 0b111, 0b101, 0b111],
    '9': [0b111, 0b101, 0b111, 0b001, 0b111],
    '!': [0b010, 0b010, 0b010, 0b000, 0b010],
    '?': [0b110, 0b001, 0b010, 0b000, 0b010],
    '.': [0b000, 0b000, 0b000, 0b000, 0b010],
    ',': [0b000, 0b000, 0b000, 0b010, 0b100],
    '-': [0b000, 0b000, 0b111, 0b000, 0b000],
    ':': [0b000, 0b010, 0b000, 0b010, 0b000],
    ' ': [0b000, 0b000, 0b000, 0b000, 0b000],
}

START_Y = 1


def text(s, start_x=0, start_y=START_Y):
    x = start_x
    for zeichen in s:
        muster = FONT.get(zeichen)
        if muster:
            for zy in range(5):
                for zx in range(3):
                    if muster[zy] & (1 << (2 - zx)):
                        pixel(x + zx, start_y + zy)
        x += 4
    return x


def spalten(s):
    cols = []
    for zeichen in s:
        muster = FONT.get(zeichen, FONT[' '])
        for zx in range(3):
            v = 0
            for zy in range(5):
                if muster[zy] & (1 << (2 - zx)):
                    v |= 1 << (zy + START_Y)
            cols.append(v)
        cols.append(0)
    return cols


def scrolle(s, tempo=TEMPO):
    cols = [0] * BREITE + spalten(s) + [0] * BREITE
    for start in range(len(cols) - BREITE):
        clear()
        for x in range(BREITE):
            v = cols[start + x]
            for y in range(8):
                if v & (1 << y):
                    pixel(x, y)
        show()
        time.sleep(tempo)


# ---------- Grosser Zeichensatz 5x7 ----------
GROSS = {
    '0': [0b11111, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11111],
    '1': [0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110],
    '2': [0b11111, 0b00001, 0b00001, 0b11111, 0b10000, 0b10000, 0b11111],
    '3': [0b11111, 0b00001, 0b00001, 0b11111, 0b00001, 0b00001, 0b11111],
    '4': [0b10001, 0b10001, 0b10001, 0b11111, 0b00001, 0b00001, 0b00001],
    '5': [0b11111, 0b10000, 0b10000, 0b11111, 0b00001, 0b00001, 0b11111],
    '6': [0b11111, 0b10000, 0b10000, 0b11111, 0b10001, 0b10001, 0b11111],
    '7': [0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000],
    '8': [0b11111, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b11111],
    '9': [0b11111, 0b10001, 0b10001, 0b11111, 0b00001, 0b00001, 0b11111],
}


def ziffer_gross(z, x0, y0=1):
    muster = GROSS[z]
    for zy in range(7):
        for zx in range(5):
            if muster[zy] & (1 << (4 - zx)):
                pixel(x0 + zx, y0 + zy)


def uhr_gross(stunde, minute):
    """HH:MM formatfuellend - Doppelpunkt mit Abstand zur zweiten Ziffer."""
    s = "%02d%02d" % (stunde, minute)
    clear()
    ziffer_gross(s[0], 0)
    ziffer_gross(s[1], 5)
    pixel(11, 3)
    pixel(11, 5)
    ziffer_gross(s[2], 13)
    ziffer_gross(s[3], 18)
    show()


# ---------- Nachrichten ----------
# Nur Zeichen aus FONT verwenden: A-Z, 0-9 und ! ? . , - :
NACHRICHTEN = [
    "SCHOEN DASS DU DA BIST",
    "HEUTE WIRD EIN GUTER TAG",
    "DU SCHAFFST DAS",
    "EINS NACH DEM ANDEREN",
    "KLEINE SCHRITTE ZAEHLEN AUCH",
    "KURZ DURCHATMEN",
    "PAUSEN SIND ERLAUBT",
    "FEHLER GEHOEREN DAZU",
    "TRINK EIN GLAS WASSER",
    "NEUER TAG, NEUES GLUECK",
    "GUT GEMACHT!",
    "WEITER SO!",
]


# ---------- WLAN und Zeit ----------
def wlan_verbinden(timeout=20):
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    if not sta.isconnected():
        sta.connect(WLAN_SSID, WLAN_PASSWORT)
        ende = time.ticks_add(time.ticks_ms(), timeout * 1000)
        while not sta.isconnected():
            if time.ticks_diff(ende, time.ticks_ms()) <= 0:
                print("WLAN: Zeitueberschreitung")
                return False
            time.sleep(0.5)
    print("WLAN verbunden:", sta.ifconfig()[0])
    return True


def zeit_holen(versuche=5):
    for i in range(versuche):
        try:
            ntptime.settime()
            print("Zeit synchronisiert (UTC):", time.localtime())
            return True
        except Exception as e:
            print("NTP-Versuch", i + 1, "fehlgeschlagen:", e)
            time.sleep(3)
    return False


def _letzter_sonntag(jahr, monat):
    wd = time.localtime(time.mktime((jahr, monat, 31, 12, 0, 0, 0, 0)))[6]
    return 31 - ((wd + 1) % 7)


def _offset(utc):
    jahr = time.localtime(utc)[0]
    start = time.mktime((jahr, 3, _letzter_sonntag(jahr, 3), 1, 0, 0, 0, 0))
    ende = time.mktime((jahr, 10, _letzter_sonntag(jahr, 10), 1, 0, 0, 0, 0))
    return 7200 if start <= utc < ende else 3600


def lokalzeit():
    utc = time.time()
    return time.localtime(utc + _offset(utc))


def tage_seit_start():
    lz = lokalzeit()
    heute = time.mktime((lz[0], lz[1], lz[2], 0, 0, 0, 0, 0))
    start = time.mktime((STARTDATUM[0], STARTDATUM[1], STARTDATUM[2],
                         0, 0, 0, 0, 0))
    return (heute - start) // 86400


# ---------- Temperatur ----------
temp_wert = None
temp_zeit = 0


def temperatur(erzwingen=False):
    global temp_wert, temp_zeit
    if not erzwingen and temp_wert is not None:
        if time.time() - temp_zeit < WETTER_INTERVALL:
            return temp_wert
    try:
        import urequests
        url = ("https://api.open-meteo.com/v1/forecast"
               "?latitude=%s&longitude=%s&current=temperature_2m"
               % (BREITENGRAD, LAENGENGRAD))
        r = urequests.get(url)
        daten = r.json()
        r.close()
        temp_wert = daten["current"]["temperature_2m"]
        temp_zeit = time.time()
        print("Temperatur:", temp_wert)
    except Exception as e:
        print("Wetterabruf fehlgeschlagen:", e)
    return temp_wert


# ---------- Anzeigen ----------
def zeige_tage(n):
    if 0 <= n <= 999:
        s = "DAY%03d" % n
    else:
        s = "%6d" % n
    clear()
    text(s)
    show()


def zeige_nachricht():
    s = NACHRICHTEN[random.randrange(len(NACHRICHTEN))]
    print("Nachricht:", s)
    scrolle(s)


def baue_lauftext():
    lz = lokalzeit()
    t = temperatur()
    if t is None:
        s = "%02d:%02d    " % (lz[3], lz[4])
    else:
        s = "%02d:%02d    %d GRAD    " % (lz[3], lz[4], round(t))
    return [0] * BREITE + spalten(s)


def zeichne_lauftext(cols, pos):
    clear()
    for x in range(BREITE):
        v = cols[(pos + x) % len(cols)]
        for y in range(8):
            if v & (1 << y):
                pixel(x, y)
    show()


# ---------- Taster ----------
def druckart(t, fenster=DOPPEL_FENSTER):
    while t.value() == 0:
        time.sleep(0.02)
    ende = time.ticks_add(time.ticks_ms(), fenster)
    while time.ticks_diff(ende, time.ticks_ms()) > 0:
        if t.value() == 0:
            while t.value() == 0:
                time.sleep(0.02)
            return "doppel"
        time.sleep(0.02)
    return "einfach"


# ---------- Hauptprogramm ----------
init()

clear()
text("  SYNC")
show()

if not (wlan_verbinden() and zeit_holen()):
    clear()
    text("  ERR ")
    show()
    print("Keine Zeit verfuegbar - Neustart in 60 Sekunden")
    time.sleep(60)
    import machine
    machine.reset()

temperatur(True)

letzte_sync = time.time()
letzte_tage = None
letzte_minute = None
lauf_cols = None
lauf_pos = 0
neu_zeichnen = True

try:
    while True:
        # ----- Taster 1: Nachricht / Display aus -----
        if taster1.value() == 0:
            if druckart(taster1) == "doppel":
                display_umschalten()
            elif not display_aus:
                zeige_nachricht()
            neu_zeichnen = True

        # ----- Taster 2: Modus / Helligkeit -----
        if taster2.value() == 0:
            if druckart(taster2) == "doppel":
                naechste_helligkeit()
            else:
                modus = (modus + 1) % 3
                print("Modus:", modus)
                lauf_cols = None
                neu_zeichnen = True

        # ----- Anzeige -----
        if display_aus:
            time.sleep(0.1)
            continue

        if modus == MODUS_TAGE:
            n = tage_seit_start()
            if neu_zeichnen or n != letzte_tage:
                zeige_tage(n)
                letzte_tage = n
                neu_zeichnen = False
            time.sleep(0.1)

        elif modus == MODUS_UHR:
            lz = lokalzeit()
            if neu_zeichnen or lz[4] != letzte_minute:
                uhr_gross(lz[3], lz[4])
                letzte_minute = lz[4]
                neu_zeichnen = False
            time.sleep(0.1)

        else:
            if lauf_cols is None or lauf_pos >= len(lauf_cols):
                lauf_cols = baue_lauftext()
                lauf_pos = 0
                neu_zeichnen = False
            zeichne_lauftext(lauf_cols, lauf_pos)
            lauf_pos += 1
            time.sleep(TEMPO)

        # ----- Uhr nachziehen -----
        if time.time() - letzte_sync > 43200:
            if zeit_holen(2):
                letzte_sync = time.time()

except KeyboardInterrupt:
    aus()
