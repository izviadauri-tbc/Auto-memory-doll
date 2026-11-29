# Pico opt-in HID automation

This project uses a Raspberry Pi Pico as a USB mouse and keyboard on Windows.
It starts automatically after a delay and repeats until unplugged. Use it only
where automation is permitted; it does not bypass authentication, anti-bot
controls, or monitoring.

**Important:** Once installed, the automation starts automatically whenever
`code.py` runs, including after reconnecting or saving the script. It does not
check the active window. Disconnect the Pico to stop; unplugging can interrupt
an action, and input already sent cannot be undone.

**Status:** The user reported an earlier version worked on their Pico;
the latest motion and typing changes have not been tested on hardware. The
reported bootloader was `UF2 bootloader v3.0`, model `Raspberry Pi RP2`, and
board ID `RPI-RP2`. Those identifiers do not establish the exact board variant
or installed firmware.

## What you need

- An original Raspberry Pi Pico with RP2040. Check the board marking; a Pico W
  or Pico 2 needs its own matching CircuitPython firmware.
- A USB data cable and a Windows computer. No external button or wiring is
  required.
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

## 4. Copy and configure the scripts

1. Back up any existing `CIRCUITPY\boot.py` and `CIRCUITPY\code.py` to a
   different folder on the computer.
2. Before copying, edit the project's `code.py` with a plain-text editor.
   Configuration is at the top: `TEXT`, startup delay, delay between sequences,
   movement-chain and click-area sizes, movement patterns, and typing delays.
   `TIME_SCALE = 1.5` makes configured timing approximately 50% longer, so the
   30-second startup setting becomes **45 seconds**. Movement breaks add time
   beyond this multiplier. The configured `TEXT` is a Python raw triple-quoted
   string, so backslashes are preserved; take care when editing its delimiters.
3. Prepare the harmless test field described below before copying the files:
   CircuitPython can restart `code.py` when files are saved and start the delay.
   Copy this project's `boot.py` and `code.py` to the root of `CIRCUITPY`,
   alongside `boot_out.txt`. `boot.py` configures the USB keyboard and
   absolute-coordinate mouse. Do not copy the files to `RPI-RP2`.
4. Unplug and reconnect the Pico so `boot.py` takes effect. Be ready for
   automatic input after the delay; unplug if you are not ready.

## 5. Test and run

1. Use one primary display and the Windows **US keyboard layout**. Open a
   harmless blank text field first, and position it so its editable area
   covers the full configured click area around the center of the screen.
   Close sensitive windows. The Pico cannot detect which application or
   input field has focus.
2. After `code.py` starts, it waits 45 seconds by default, then starts without
   a button press. The pointer first jumps to the midpoint, makes chains of
   straight, curved and zigzag movements, returning to the midpoint after
   each chain, then moves to a random point near the center and clicks once.
   It sends Ctrl+A, releases Ctrl, and presses Right to move the caret to the
   end; this depends on the target application and the focused field. It types
   the configured text, occasionally moving the pointer without clicking, and
   presses Enter three times after the text. Then it waits and repeats.
   It does not insert Enter or punctuation after periods, colons or semicolons
   inside the text. Newlines already in `TEXT` are typed as Enter.
3. **Unplug the Pico to stop.** Unplugging can interrupt movement, a click, or
   typing; the device cannot send a release report after it loses power. Input
   already sent cannot be undone. Finish any file writes before unplugging to
   reduce the risk of filesystem corruption.
4. Only after the harmless test works, arrange the intended text input in
   **Auto memory doll** at the screen center and repeat. Do not leave the
   device unattended. Unplug before leaving the target field.

The Pico sends the exact HID midpoint `(16384, 16384)` for center stops.
Windows, display scaling, multiple monitors, remote desktops, and host HID
interpretation can affect the actual pixel. There is no host feedback or window
verification, so pixel-perfect placement and correct focus are **not**
guaranteed. If the cursor or text goes to the wrong place, unplug the Pico and
stop using the automation until you have resolved the cause.

### Calibrate the click area

`CLICK_HALF_WIDTH` and `CLICK_HALF_HEIGHT` in `code.py` set the horizontal and
vertical **half-size** of the random rectangle in HID units, not centimeters.
The default values, 900 and 1400, cover 1,801 possible horizontal and 2,801
vertical integer coordinates. Their physical size depends on the display and
how Windows maps HID coordinates.

For a rough starting estimate, measure the display's active width and height in
centimeters. For a desired 2.5 cm wide and 2.5 cm tall click area, set each
half-size to approximately `32767 * 2.5 / (2 * display_dimension_cm)`.
For example, a 50 cm wide by 28 cm tall display gives about 819 for
`CLICK_HALF_WIDTH` and 1463 for `CLICK_HALF_HEIGHT`. These estimates assume the
HID range maps to the entire display; scaling, multiple monitors, remote
desktops and other host behavior can change the result. Test with a harmless
field large enough to contain the area and adjust the settings as needed.
The movement chains can go outside the click area.

### Text and keyboard limitations

The script sends the configured text without adding or removing supported
characters. A US keyboard layout cannot type every Unicode character: the
script replaces unsupported characters with entries from `SYMBOL_SUBSTITUTIONS`
in `code.py`, or `?` for any other unsupported character. For example, an em
dash becomes a hyphen, curly quotes become straight quotes, and an ellipsis
becomes three periods. Replacements do not alter the stored `TEXT`. Each
distinct substitution and its count is printed to the CircuitPython serial
console before the startup delay; review that output if exact characters
matter. Python's raw triple-quoted string preserves backslash characters.

The host application can still change text through auto-indent, autocorrect,
keyboard layout differences, or interpretation of control keys such as Tab.
Ctrl+A and Right only place the caret as intended when the correct editable
field is focused and the application handles those keys normally. Test in a
harmless field first; the Pico cannot verify focus or resulting text.

## Remove or recover

- To stop, unplug the Pico.
- To remove the automation, open `CIRCUITPY`, delete `code.py` and `boot.py`
  or restore your backups, and unplug and reconnect. Keep the backups.
- To enter firmware installation mode manually, disconnect the Pico, hold its
  built-in BOOTSEL button while reconnecting the USB cable, then release the
  button. The `RPI-RP2` drive should appear. Check the CircuitPython
  installation instructions for your exact board before reflashing.
  Reflashing can replace firmware and may erase files, so back up anything
  important first whenever the drive is accessible.
