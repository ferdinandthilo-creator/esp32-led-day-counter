# ESP32 LED Day Counter

A small desk display that counts the days since a date you choose. It also works as a clock, shows the outdoor temperature and scrolls short messages at the press of a button.

Built with an ESP32, three MAX7219 LED matrices and MicroPython, without a display library: the framebuffer, both fonts and the scrolling text are part of `main.py`.

![Three red LED matrices showing DAY 361, connected to an ESP32 and two push buttons](images/day-counter.jpg)

## Features

- **Day counter:** shows `DAY361`-style output and updates at midnight
- **Clock:** large HH:MM digits, synchronised over NTP
- **Time and temperature:** scrolling text with live data from [Open-Meteo](https://open-meteo.com/) (no API key needed)
- **Messages:** one button press scrolls a random message
- **Daylight saving time:** calculated on the device for Central European Time

## Controls

| Button | Single press | Double press |
|---|---|---|
| 1 (GPIO 27) | Show a random message | Turn the display off or on |
| 2 (GPIO 26) | Next mode: days, clock, time and temperature | Next brightness level (4 levels) |

## Hardware

- ESP32 development board
- 3 × MAX7219 8×8 LED matrix modules, daisy-chained
- 2 × push buttons
- Jumper wires and a USB power supply

| ESP32 | Connects to |
|---|---|
| GPIO 23 | DIN of the first module |
| GPIO 18 | CLK |
| GPIO 21 | CS |
| 5V (VIN) | VCC |
| GND | GND of the modules and one side of each button |
| GPIO 27 | Button 1 |
| GPIO 26 | Button 2 |

Connect DOUT of each module to DIN of the next one. The buttons use the internal pull-up resistors, so no extra resistors are needed.

## Setup

1. Flash [MicroPython](https://micropython.org/download/ESP32_GENERIC/) onto the ESP32.
2. Fill in the settings at the top of `main.py`:

   | Setting | Meaning |
   |---|---|
   | `WLAN_SSID`, `WLAN_PASSWORT` | Wi-Fi name and password |
   | `STARTDATUM` | Start date, for example `(2026, 1, 1)` |
   | `BREITENGRAD`, `LAENGENGRAD` | Latitude and longitude for the temperature |

3. Copy the file to the board and restart it:

   ```bash
   mpremote cp main.py :main.py
   mpremote reset
   ```

The temperature needs the `urequests` module. If your firmware does not include it, install it with `mpremote mip install urequests` while the board is connected to Wi-Fi. Without it, the display shows only the time.

If the text appears rotated or in the wrong order, adjust `ROTATION` and `UMGEKEHRT`.

> Do not commit your real Wi-Fi password or location.

## How it works

- **Drawing:** all output goes into a 24×8 framebuffer. `show()` rotates the pixels for each module and sends the eight rows over SPI.
- **Fonts:** a 3×5 font for text and a 5×7 font for the clock, both stored as bit patterns.
- **Reliability:** SPI runs at a low 250 kHz, and the setup sequence is sent three times at startup.
- **Network:** the time is synchronised again every 12 hours. The temperature is refreshed every 15 minutes while the scrolling mode is active, and if a request fails, the last value stays on the display.

The code comments and the text on the display are in German.

## License

[MIT](LICENSE)
