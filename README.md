# Pico opt-in HID automation

This project uses a Raspberry Pi Pico as a USB mouse and keyboard on Windows.
It starts and stops with a physical button. Use it only where automation
is permitted; it does not bypass authentication, anti-bot controls, or
monitoring.

**Status:** The scripts have not yet been run on a Pico or tested with Windows.
The user reported the bootloader as `UF2 bootloader v3.0`, model `Raspberry Pi
RP2`, and board ID `RPI-RP2`. Those identifiers do not establish the exact board
variant or installed firmware. No firmware was installed. Follow the steps
below on the other computer after confirming the board model.

## What you need

- An original Raspberry Pi Pico with RP2040. Check the board marking; a Pico W
  or Pico 2 needs its own matching CircuitPython firmware.
- A USB data cable, a Windows computer, a normally open momentary pushbutton,
  and jumper wires.
- An internet connection and either Git for Windows or a browser.

## 1. Get the files

With Git installed, open PowerShell in a folder where you want the project:

```powershell
git clone https://github.com/izviadauri-tbc/Auto-memory-doll.git
cd .\Auto-memory-doll
```

Alternatively, open https://github.com/izviadauri-tbc/Auto-memory-doll in a
browser, choose **Code > Download ZIP**, and extract the ZIP. Keep that folder
open: you will copy `boot.py` and `code.py` from it. To update a Git clone later,
run `git pull` inside the project folder.

## 2. Install CircuitPython

1. If the Pico already contains anything you need, back it up first. Installing
   firmware can replace existing firmware and may erase stored files.
2. Disconnect the Pico. Hold its **BOOTSEL** button while connecting it with
   the USB data cable, then release BOOTSEL. A removable drive named `RPI-RP2`
   should appear in File Explorer. Its drive letter can vary.
3. For an original RP2040 Pico, open
   https://circuitpython.org/board/raspberry_pi_pico/ and download the latest
   **stable** CircuitPython UF2. For a different model, choose that exact
   board's page instead; do not use the Pico UF2 for another board.
4. Copy the downloaded `.uf2` file to the root of `RPI-RP2`. It should
   disconnect and reappear as a drive named `CIRCUITPY`. Wait for that drive
   before continuing. If the copy is denied or `CIRCUITPY` does not appear,
   do not assume the installation worked.
5. Open `CIRCUITPY\boot_out.txt` to confirm the installed CircuitPython
   version and board. Use its major version for the next step.

## 3. Install the HID library

1. Open https://circuitpython.org/libraries and download the Adafruit
   CircuitPython library bundle matching the installed CircuitPython **major
   version**. Extract the ZIP on the computer.
2. In the extracted bundle, find `lib\adafruit_hid`. Copy that entire folder
   into `CIRCUITPY\lib`. Create `lib` if it does not already exist. The result
   should be `CIRCUITPY\lib\adafruit_hid`, containing library files such as
   `keyboard.mpy` and `keyboard_layout_us.mpy`.

## 4. Wire the toggle button

1. Disconnect the Pico from USB before wiring.
2. Connect one terminal of a **normally open** momentary pushbutton to `GP15`
   (physical pin 20) and the other terminal to `GND` (physical pin 18). Refer
   to the official Pico pinout to orient the board and identify the pins.
   The internal pull-up is enabled in software; do not connect external power
   to the button.
3. Leave the button released, then reconnect the Pico. It should show
   `CIRCUITPY` again.

## 5. Copy and configure the scripts

1. Back up any existing `CIRCUITPY\boot.py` and `CIRCUITPY\code.py` to a
   different folder on the computer.
2. Copy this project's `boot.py` and `code.py` to the root of `CIRCUITPY`,
   alongside `boot_out.txt`. `boot.py` configures the USB keyboard and
   absolute-coordinate mouse. Do not copy the files to `RPI-RP2`.
3. Edit `CIRCUITPY\code.py` with a plain-text editor. Configuration is at the
   top: `TEXT`, startup delay, button debounce, delay between sequences,
   number and extent of mouse excursions, movement duration, pauses, and typing delay. Keep the text
   within characters supported by a US keyboard. The default sequence is
   `"Hello there; This is a short note. Take care."`
4. Save the file, then unplug and reconnect the Pico. A USB restart is required
   for `boot.py` changes. Leave the button released while reconnecting.

## 6. Test and run

1. Use one primary display and the Windows **US keyboard layout**. Open a
   harmless blank text field first, and position it so its editable area
   covers the center of the screen. Close sensitive windows. The Pico cannot
   detect which application or input field has focus.
2. The device starts **off**. Wait at least 10 seconds after connecting, then
   release the button. Press it briefly (about half a second) and release it
   to turn automation **on**. The pointer first jumps to the midpoint, makes
   three randomized excursions, stops at the midpoint after each one, clicks
   once, and types the configured text. After each colon or semicolon, it
   presses Enter; periods are typed normally. It waits two seconds and repeats
   until turned off.
3. **Press and release the button again to turn automation off**, or unplug
   the Pico. Hold each press long enough to pass the configured 50 ms debounce;
   holding the button does not toggle repeatedly. The program checks for a stop
   during movement, pauses, and between characters, but a key or click already
   sent cannot be undone.
4. Only after the harmless test works, arrange the intended text input in
   **Auto memory doll** at the screen center and repeat. Do not leave the
   device unattended. Press again to stop before leaving the target field.

The Pico sends the exact HID midpoint `(16384, 16384)` for center stops.
Windows, display scaling, multiple monitors, remote desktops, and host HID
interpretation can affect the actual pixel. There is no host feedback or window
verification, so pixel-perfect placement and correct focus are **not**
guaranteed. If the cursor or text goes to the wrong place, press the button
again or unplug the Pico, and stop using the automation until you have
resolved the cause.

## Remove or recover

- To stop, press the button again or unplug the Pico.
- To remove the automation, open `CIRCUITPY`, delete `code.py` and `boot.py`
  or restore your backups, and unplug and reconnect. Keep the backups.
- If `CIRCUITPY` does not appear, disconnect the Pico and hold BOOTSEL while
  reconnecting to enter `RPI-RP2` again. Check the CircuitPython installation
  instructions for your exact board before reflashing. Reflashing can replace
  firmware and may erase files, so back up anything important first whenever
  the drive is accessible.
