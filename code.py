"""Toggle an opted-in HID sequence with a GP15-to-GND button."""

# Configuration: edit before copying to CIRCUITPY. Use a US keyboard layout.
STARTUP_DELAY_SECONDS = 10.0
BUTTON_DEBOUNCE_SECONDS = 0.05
BETWEEN_SEQUENCES_SECONDS = 2.0
TEXT = "Hello there; This is a short note. Take care."
EXCURSIONS = 3
MAX_OFFSET = 6000  # Absolute HID units, out of 32767 per axis.
MOVE_SECONDS = (0.25, 0.9)
PAUSE_SECONDS = (0.1, 0.5)
KEY_DELAY_SECONDS = (0.05, 0.14)

import random
import struct
import time

import board
import digitalio
import usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode


CENTER = 16384
MAX_COORD = 32767
POLL_SECONDS = 0.02

button = digitalio.DigitalInOut(board.GP15)
button.direction = digitalio.Direction.INPUT
button.pull = digitalio.Pull.UP
keyboard = Keyboard(usb_hid.devices)
layout = KeyboardLayoutUS(keyboard)
mouse = next(
    device for device in usb_hid.devices
    if device.usage_page == 0x01 and device.usage == 0x02
)
x = CENTER
y = CENTER
armed = False
# Require a stable release before accepting the first press after startup.
raw_pressed = True
stable_pressed = True
raw_changed_at = time.monotonic()


class Disarmed(Exception):
    pass


def poll_button():
    global armed, raw_pressed, stable_pressed, raw_changed_at
    now = time.monotonic()
    pressed = not button.value
    if pressed != raw_pressed:
        raw_pressed = pressed
        raw_changed_at = now
    if pressed != stable_pressed and now - raw_changed_at >= BUTTON_DEBOUNCE_SECONDS:
        stable_pressed = pressed
        if pressed:
            armed = not armed
            print("Armed." if armed else "Disarmed.")
    return armed


def require_armed():
    if not poll_button():
        raise Disarmed()


def wait_armed(seconds):
    end = time.monotonic() + seconds
    while True:
        require_armed()
        remaining = end - time.monotonic()
        if remaining <= 0:
            return
        time.sleep(min(POLL_SECONDS, remaining))


def send_mouse(buttons=0):
    mouse.send_report(struct.pack("<BHH", buttons, x, y))


def move_to(target_x, target_y):
    global x, y
    start_x, start_y = x, y
    duration = random.uniform(*MOVE_SECONDS)
    started = time.monotonic()
    while True:
        require_armed()
        progress = min(1.0, (time.monotonic() - started) / duration)
        # Smooth acceleration and deceleration; the final report is exact.
        eased = progress * progress * (3.0 - 2.0 * progress)
        x = round(start_x + (target_x - start_x) * eased)
        y = round(start_y + (target_y - start_y) * eased)
        send_mouse()
        if progress >= 1.0:
            return
        wait_armed(POLL_SECONDS)


def run_once():
    global x, y
    require_armed()
    # No host cursor position is available, so the first report may jump.
    x, y = CENTER, CENTER
    send_mouse()
    wait_armed(random.uniform(*PAUSE_SECONDS))
    for _ in range(EXCURSIONS):
        target_x = max(0, min(MAX_COORD, CENTER + random.randint(-MAX_OFFSET, MAX_OFFSET)))
        target_y = max(0, min(MAX_COORD, CENTER + random.randint(-MAX_OFFSET, MAX_OFFSET)))
        move_to(target_x, target_y)
        wait_armed(random.uniform(*PAUSE_SECONDS))
        move_to(CENTER, CENTER)
        wait_armed(random.uniform(*PAUSE_SECONDS))
    require_armed()
    try:
        send_mouse(1)
        wait_armed(0.06)
    finally:
        send_mouse()
    for character in TEXT:
        require_armed()
        layout.write(character)
        if character in ":;":
            require_armed()
            keyboard.press(Keycode.ENTER)
            keyboard.release_all()
        wait_armed(random.uniform(*KEY_DELAY_SECONDS))


print("HID idle. Release the GP15 button, then press to arm.")
time.sleep(STARTUP_DELAY_SECONDS)
while True:
    while not poll_button():
        time.sleep(POLL_SECONDS)
    try:
        run_once()
        wait_armed(BETWEEN_SEQUENCES_SECONDS)
    except Disarmed:
        pass
    finally:
        keyboard.release_all()
