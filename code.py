"""Hold a GP15-to-GND button to run one opted-in HID sequence."""

# Configuration: edit before copying to CIRCUITPY. Use a US keyboard layout.
STARTUP_DELAY_SECONDS = 10.0
ARM_HOLD_SECONDS = 2.0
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


class Disarmed(Exception):
    pass


def require_held():
    if button.value:
        raise Disarmed()


def wait_held(seconds):
    end = time.monotonic() + seconds
    while True:
        require_held()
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
        require_held()
        progress = min(1.0, (time.monotonic() - started) / duration)
        # Smooth acceleration and deceleration; the final report is exact.
        eased = progress * progress * (3.0 - 2.0 * progress)
        x = round(start_x + (target_x - start_x) * eased)
        y = round(start_y + (target_y - start_y) * eased)
        send_mouse()
        if progress >= 1.0:
            return
        wait_held(POLL_SECONDS)


def run_once():
    global x, y
    require_held()
    # No host cursor position is available, so the first report may jump.
    x, y = CENTER, CENTER
    send_mouse()
    wait_held(random.uniform(*PAUSE_SECONDS))
    for _ in range(EXCURSIONS):
        target_x = max(0, min(MAX_COORD, CENTER + random.randint(-MAX_OFFSET, MAX_OFFSET)))
        target_y = max(0, min(MAX_COORD, CENTER + random.randint(-MAX_OFFSET, MAX_OFFSET)))
        move_to(target_x, target_y)
        wait_held(random.uniform(*PAUSE_SECONDS))
        move_to(CENTER, CENTER)
        wait_held(random.uniform(*PAUSE_SECONDS))
    require_held()
    try:
        send_mouse(1)
        wait_held(0.06)
    finally:
        send_mouse()
    for character in TEXT:
        require_held()
        layout.write(character)
        if character in ":;":
            require_held()
            keyboard.press(Keycode.ENTER)
            keyboard.release_all()
        wait_held(random.uniform(*KEY_DELAY_SECONDS))


print("HID idle. Release the GP15 button, then hold it to arm.")
time.sleep(STARTUP_DELAY_SECONDS)
while True:
    # A release is required before each run, including after boot or completion.
    while not button.value:
        time.sleep(POLL_SECONDS)
    while button.value:
        time.sleep(POLL_SECONDS)
    try:
        wait_held(ARM_HOLD_SECONDS)
        print("Armed: keep holding; release to stop.")
        run_once()
        print("Sequence complete. Release the button to reset.")
    except Disarmed:
        print("Disarmed.")
    finally:
        keyboard.release_all()
