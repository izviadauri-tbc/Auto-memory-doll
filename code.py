"""Run an opted-in HID sequence after a startup delay."""

# Configuration: edit before copying to CIRCUITPY. Use a US keyboard layout.
STARTUP_DELAY_SECONDS = 30.0
BETWEEN_SEQUENCES_SECONDS = 2.0
TEXT = """The happiness of your life depends upon the quality of your thoughts. Everything we hear is an opinion, not a fact. Everything we see is a perspective, not the truth. If you are distressed by anything external, the pain is not due to the thing itself, but to your estimate of it; and this you have the power to revoke at any moment. When you arise in the morning, think of what a precious privilege it is to be alive - to breathe, to think, to enjoy, to love. It never ceases to amaze me: we all love ourselves more than other people, but care more about their opinions than our own. The object of life is not to be on the side of the majority, but to escape finding oneself in the ranks of the insane. The opinion of 10,000 men is of no value if none of them know anything about the subject. The things you think about determine the quality of your mind. Your soul takes on the color of your thoughts.Think of all the years passed by in which you said to yourself: I'll do it tomorrow, and how the gods have again and again granted you periods of grace of which you have not availed yourself. It is time to realize that you are a member of the Universe, that you are born of Nature itself, and to know that a limit has been set to your time. Use every moment wisely, to perceive your inner refulgence, or 'twill be gone and nevermore within your reach. Do not be wise in words - be wise in deeds. There is but one thing of real value - to cultivate truth and justice, and to live without anger in the midst of lying and unjust men. You always own the option of having no opinion. There is never any need to get worked up or to trouble your soul about things you can't control. These things are not asking to be judged by you. Leave them alone. Live a good life. If there are gods and they are just, then they will not care how devout you have been, but will welcome you based on the virtues you have lived by. If there are gods, but unjust, then you should not want to worship them. If there are no gods, then you will be gone, but will have lived a noble life that will live on in the memories of your loved ones. What we do in life ripples in eternity. Your days are numbered. Use them to throw open the windows of your soul to the sun. If you do not, the sun will soon set, and you with it. Adapt yourself to the life you have been given; and truly love the people with whom destiny has surrounded you. Waste no more time arguing what a good man should be. Be one. It is not death that a man should fear, but he should fear never beginning to live. Say to yourself in the early morning: I shall meet today ungrateful, violent, treacherous, envious, uncharitable men. All of these things have come upon them through ignorance of real good and ill... I can neither be harmed by any of them, for no man will involve me in wrong, nor can I be angry with my kinsman or hate him; for we have come into the world to work together. Our life is what our thoughts make it. Give yourself a gift: the present moment. The best revenge is not to be like your enemy. Death smiles at us all, all a man can do is smile back. Life is short. Do not forget about the most important things in our life, living for other people and doing good for them."""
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
