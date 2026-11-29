"""Run an opted-in HID sequence after a startup delay."""

# Configuration: edit before copying to CIRCUITPY. Use a US keyboard layout.
STARTUP_DELAY_SECONDS = 30.0
BETWEEN_SEQUENCES_SECONDS = 2.0
TEXT = """package ge.tbc.lending.collection.listeners;

import ge.tbc.lending.collection.data.Constants;
import io.qameta.allure.Allure;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.testng.IInvokedMethod;
import org.testng.IInvokedMethodListener;
import org.testng.ITestListener;
import org.testng.ITestResult;

import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

/**
 * Combined TestNG listener that:
 *  - Uses IInvokedMethodListener.afterInvocation() to attach failure details to Allure
 *    BEFORE Allure closes its own test lifecycle context.
 *  - Uses ITestListener callbacks for SLF4J / file logging.
 */
public class FailureLogListener implements ITestListener, IInvokedMethodListener {

    private static final Logger logger = LoggerFactory.getLogger(FailureLogListener.class);
    private static final String LOGS_DIR = "logs/test-failures";
    private static final DateTimeFormatter TIMESTAMP_FORMATTER =
            DateTimeFormatter.ofPattern("yyyy-MM-dd_HH-mm-ss");

    // ---------------------------------------------------------------
    // IInvokedMethodListener — fires BEFORE Allure closes the context
    // ---------------------------------------------------------------

    @Override
    public void beforeInvocation(IInvokedMethod method, ITestResult testResult) {
        // nothing needed before
    }

    @Override
    public void afterInvocation(IInvokedMethod method, ITestResult testResult) {
        if (!Constants.DEBUGGING_MODE) return;

        // Only act on actual @Test methods that failed
        if (!method.isTestMethod()) {
            return;
        }
        if (testResult.getStatus() != ITestResult.FAILURE) {
            return;
        }

        String className  = testResult.getTestClass().getRealClass().getSimpleName();
        String methodName = testResult.getMethod().getMethodName();
        Throwable throwable = testResult.getThrowable();

        // Allure lifecycle is still open here — attachment succeeds
        attachFailureToAllure(className, methodName, throwable);
    }

    // ---------------------------------------------------------------
    // ITestListener — used for SLF4J / file logging only
    // ---------------------------------------------------------------

    @Override
    public void onTestStart(ITestResult result) {
        if (!Constants.DEBUGGING_MODE) return;
        logger.info(" TEST STARTED: {}.{}",
                result.getTestClass().getRealClass().getSimpleName(),
                result.getMethod().getMethodName());
    }

    @Override
    public void onTestSuccess(ITestResult result) {
        if (!Constants.DEBUGGING_MODE) return;
        logger.info(" TEST PASSED: {}.{} ({}ms)",
                result.getTestClass().getRealClass().getSimpleName(),
                result.getMethod().getMethodName(),
                result.getEndMillis() - result.getStartMillis());
    }

    @Override
    public void onTestFailure(ITestResult result) {
        if (!Constants.DEBUGGING_MODE) return;

        String className  = result.getTestClass().getRealClass().getSimpleName();
        String methodName = result.getMethod().getMethodName();
        Throwable throwable = result.getThrowable();

        logger.error(" TEST FAILED: {}.{} ({}ms)",
                className, methodName,
                result.getEndMillis() - result.getStartMillis());

        if (throwable != null) {
            logger.error("Failure reason: {}", throwable.getMessage());
            logger.error("Stack trace:", throwable);
        }

        // File log only (Allure attachment is handled in afterInvocation above)
        saveFailureLogToFile(className, methodName, throwable);
    }

    @Override
    public void onTestSkipped(ITestResult result) {
        String className  = result.getTestClass().getRealClass().getSimpleName();
        String methodName = result.getMethod().getMethodName();
        String reason = describeSkipReason(result);

        logger.warn(" TEST SKIPPED: {}.{} - reason: {}", className, methodName, reason);
        saveSkipLogToFile(className, methodName, reason, result.getThrowable());
    }

    @Override
    public void onTestFailedButWithinSuccessPercentage(ITestResult result) {
        if (!Constants.DEBUGGING_MODE) return;
        logger.warn(" TEST FAILED WITHIN SUCCESS PERCENTAGE: {}.{}",
                result.getTestClass().getRealClass().getSimpleName(),
                result.getMethod().getMethodName());
    }

    // ---------------------------------------------------------------
    // Private helpers
    // ---------------------------------------------------------------

    private void attachFailureToAllure(String className, String methodName, Throwable throwable) {
        if (throwable == null) {
            return;
        }
        try {
            String fullStackTrace = getStackTraceAsString(throwable);
            Allure.addAttachment(
                    "Failure Details - " + className + "." + methodName,
                    "text/plain",
                    "Failure Message:\n" + throwable.getMessage()
                            + "\n\nStack Trace:\n" + fullStackTrace
            );
        } catch (Exception e) {
            logger.error("Failed to attach failure details to Allure: {}", e.getMessage());
        }
    }

    private void saveFailureLogToFile(String className, String methodName, Throwable throwable) {
        try {
            File dir = new File(LOGS_DIR);
            if (!dir.exists()) {
                dir.mkdirs();
            }

            String timestamp = LocalDateTime.now().format(TIMESTAMP_FORMATTER);
            String fileName = className + "_" + methodName + "_" + timestamp + ".log";
            File logFile = new File(dir, fileName);

            try (FileWriter fw = new FileWriter(logFile)) {
                fw.write("=== TEST FAILURE LOG ===\n");
                fw.write("Timestamp : " + LocalDateTime.now() + "\n");
                fw.write("Test Class: " + className + "\n");
                fw.write("Test Method: " + methodName + "\n\n");

                if (throwable != null) {
                    fw.write("Failure Message:\n");
                    fw.write(throwable.getMessage() + "\n\n");
                    fw.write("Stack Trace:\n");
                    fw.write(getStackTraceAsString(throwable));
                } else {
                    fw.write("No throwable captured.\n");
                }
            }

            logger.info("Failure log saved to: {}", logFile.getAbsolutePath());
        } catch (IOException e) {
            logger.error("Failed to save failure log file: {}", e.getMessage());
        }
    }

    private String describeSkipReason(ITestResult result) {
        Throwable throwable = result.getThrowable();
        if (throwable != null && throwable.getMessage() != null) {
            return throwable.getMessage();
        }
        StringBuilder sb = new StringBuilder();
        String[] dependsOn = result.getMethod().getMethodsDependedUpon();
        if (dependsOn != null && dependsOn.length > 0) {
            sb.append("depends on: ").append(String.join(", ", dependsOn)).append("; ");
        }
        String[] groups = result.getMethod().getGroupsDependedUpon();
        if (groups != null && groups.length > 0) {
            sb.append("depends on groups: ").append(String.join(", ", groups)).append("; ");
        }
        sb.append("no exception captured (possible causes: failed dependency/config method, "
                + "or unused scheduled scenario retry placeholder)");
        return sb.toString();
    }

    private void saveSkipLogToFile(String className, String methodName, String reason, Throwable throwable) {
        try {
            File dir = new File("logs/test-skips");
            if (!dir.exists()) {
                dir.mkdirs();
            }
            String timestamp = LocalDateTime.now().format(TIMESTAMP_FORMATTER);
            File logFile = new File(dir, className + "_" + methodName + "_" + timestamp + ".log");

            try (FileWriter fw = new FileWriter(logFile)) {
                fw.write("=== TEST SKIPPED LOG ===\n");
                fw.write("Timestamp : " + LocalDateTime.now() + "\n");
                fw.write("Test Class: " + className + "\n");
                fw.write("Test Method: " + methodName + "\n");
                fw.write("Skip reason: " + reason + "\n");
                if (throwable != null) {
                    fw.write("\nStack Trace:\n");
                    fw.write(getStackTraceAsString(throwable));
                }
            }
            logger.info("Skip log saved to: {}", logFile.getAbsolutePath());
        } catch (IOException e) {
            logger.error("Failed to save skip log file: {}", e.getMessage());
        }
    }

    private String getStackTraceAsString(Throwable throwable) {
        StringWriter sw = new StringWriter();
        throwable.printStackTrace(new PrintWriter(sw));
        return sw.toString();
    }
}

"""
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
