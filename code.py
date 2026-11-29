"""Run an opted-in HID sequence after a startup delay."""

# Configuration: edit before copying to CIRCUITPY. Use a US keyboard layout.
STARTUP_DELAY_SECONDS = 30.0
BETWEEN_SEQUENCES_SECONDS = 2.0
TEXT = "Hello there; This is a short note. Take care."
EXCURSIONS = 3
MAX_OFFSET = 6000  # Absolute HID units, out of 32767 per axis.
CLICK_HALF_WIDTH = 900
CLICK_HALF_HEIGHT = 1400
MOVE_SECONDS = (0.25, 0.9)
DASH_SECONDS = (0.08, 0.18)
DASH_PROBABILITY = 0.3
CURVE_STRENGTH = (0.2, 0.6)
PAUSE_SECONDS = (0.1, 0.5)
LETTER_DELAY_SECONDS = (0.015, 0.04)
SPACE_DELAY_SECONDS = (0.08, 0.2)
SENTENCE_DELAY_SECONDS = (0.35, 0.8)

import random
import struct
import time

import usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode


CENTER = 16384
MAX_COORD = 32767
MOVE_INTERVAL_SECONDS = 0.02

keyboard = Keyboard(usb_hid.devices)
layout = KeyboardLayoutUS(keyboard)
mouse = next(
    device for device in usb_hid.devices
    if device.usage_page == 0x01 and device.usage == 0x02
)
x = CENTER
y = CENTER


def send_mouse(buttons=0):
    mouse.send_report(struct.pack("<BHH", buttons, x, y))


def move_to(target_x, target_y):
    global x, y
    start_x, start_y = x, y
    dx, dy = target_x - start_x, target_y - start_y
    curvature = random.uniform(*CURVE_STRENGTH) * random.choice((-1, 1))
    control_x = (start_x + target_x) / 2 - dy * curvature
    control_y = (start_y + target_y) / 2 + dx * curvature
    duration_range = DASH_SECONDS if random.random() < DASH_PROBABILITY else MOVE_SECONDS
    duration = random.uniform(*duration_range)
    started = time.monotonic()
    while True:
        progress = min(1.0, (time.monotonic() - started) / duration)
        # Ease along a quadratic curve; the final report lands on the target.
        eased = progress * progress * (3.0 - 2.0 * progress)
        remaining = 1.0 - eased
        x = max(0, min(MAX_COORD, round(
            remaining * remaining * start_x + 2 * remaining * eased * control_x + eased * eased * target_x
        )))
        y = max(0, min(MAX_COORD, round(
            remaining * remaining * start_y + 2 * remaining * eased * control_y + eased * eased * target_y
        )))
        send_mouse()
        if progress >= 1.0:
            return
        time.sleep(MOVE_INTERVAL_SECONDS)


def run_once():
    global x, y
    # No host cursor position is available, so the first report may jump.
    x, y = CENTER, CENTER
    send_mouse()
    time.sleep(random.uniform(*PAUSE_SECONDS))
    for _ in range(EXCURSIONS):
        target_x = max(0, min(MAX_COORD, CENTER + random.randint(-MAX_OFFSET, MAX_OFFSET)))
        target_y = max(0, min(MAX_COORD, CENTER + random.randint(-MAX_OFFSET, MAX_OFFSET)))
        move_to(target_x, target_y)
        time.sleep(random.uniform(*PAUSE_SECONDS))
        move_to(CENTER, CENTER)
        time.sleep(random.uniform(*PAUSE_SECONDS))
    click_x = max(0, min(MAX_COORD, CENTER + random.randint(-CLICK_HALF_WIDTH, CLICK_HALF_WIDTH)))
    click_y = max(0, min(MAX_COORD, CENTER + random.randint(-CLICK_HALF_HEIGHT, CLICK_HALF_HEIGHT)))
    move_to(click_x, click_y)
    time.sleep(random.uniform(*PAUSE_SECONDS))
    try:
        send_mouse(1)
        time.sleep(0.06)
    finally:
        send_mouse()
    line_start = False
    for character in TEXT:
        if line_start and character == " ":
            continue
        layout.write(character)
        if character in ".:;":
            keyboard.press(Keycode.ENTER)
            keyboard.release_all()
            line_start = True
        else:
            line_start = False
        if character == ".":
            delay = SENTENCE_DELAY_SECONDS
        elif character == " ":
            delay = SPACE_DELAY_SECONDS
        else:
            delay = LETTER_DELAY_SECONDS
        time.sleep(random.uniform(*delay))


print("HID starts automatically after the startup delay. Unplug to stop.")
try:
    time.sleep(STARTUP_DELAY_SECONDS)
    while True:
        run_once()
        time.sleep(BETWEEN_SEQUENCES_SECONDS)
finally:
    keyboard.release_all()
