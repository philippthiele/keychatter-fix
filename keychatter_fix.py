#!/usr/bin/env python3
"""Per-key keyboard chatter fix for Linux.

Grabs a keyboard device exclusively and re-emits events through a virtual
uinput device, suppressing rapid key-down events that occur within a
configurable threshold after key-up for specified keys only.
"""

import argparse
import glob
import logging
import os
import sys
import time

import libevdev

logger = logging.getLogger("keychatter-fix")


def find_keyboard():
    """Auto-detect a keyboard device from /dev/input/by-id/."""
    candidates = sorted(glob.glob("/dev/input/by-id/*-event-kbd"))
    if not candidates:
        sys.exit("error: no keyboard found in /dev/input/by-id/")
    return candidates[0]


def parse_keys(keys_str):
    """Parse comma-separated KEY_* names into libevdev event codes."""
    codes = []
    for name in keys_str.split(","):
        name = name.strip()
        code = libevdev.evbit(name)
        if code is None:
            sys.exit(f"error: unknown key name '{name}'")
        codes.append(code)
    return codes


def run(device_path, threshold_ms, keys, verbose):
    threshold = threshold_ms / 1000.0

    fd = open(device_path, "rb")
    dev = libevdev.Device(fd)
    dev.grab()

    uidev = dev.create_uinput_device()
    logger.info("listening on '%s' (%s)", dev.name, device_path)
    logger.info("virtual device: %s", uidev.devnode)
    logger.info("debouncing %d key(s) with %d ms threshold",
                len(keys), threshold_ms)

    key_names = {k: k.name for k in keys}
    keys_set = set(keys)
    last_up = {}    # key -> timestamp of last key-up
    pressed = set() # keys currently considered pressed

    try:
        while True:
            for ev in dev.events():
                if ev.matches(libevdev.EV_KEY) and ev.code in keys_set:
                    if ev.value == 0:  # key-up
                        last_up[ev.code] = time.monotonic()
                        if ev.code in pressed:
                            pressed.discard(ev.code)
                            uidev.send_events([ev])
                        # else: suppress orphan key-up
                    elif ev.value == 1:  # key-down
                        t = last_up.get(ev.code)
                        if t is not None and (time.monotonic() - t) < threshold:
                            if verbose:
                                logger.info("filtered chatter: %s (%.1f ms)",
                                            key_names[ev.code],
                                            (time.monotonic() - t) * 1000)
                        else:
                            pressed.add(ev.code)
                            uidev.send_events([ev])
                    else:  # key-repeat (value == 2)
                        if ev.code in pressed:
                            uidev.send_events([ev])
                else:
                    uidev.send_events([ev])
    except KeyboardInterrupt:
        pass
    finally:
        fd.close()


def main():
    parser = argparse.ArgumentParser(
        description="Per-key keyboard chatter fix for Linux")
    parser.add_argument("-k", "--keyboard",
                        help="device path or name from /dev/input/by-id/")
    parser.add_argument("-t", "--threshold", type=int, default=30,
                        help="debounce threshold in ms (default: 30)")
    parser.add_argument("--keys", required=True,
                        help="comma-separated KEY_* names to debounce")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="log filtered events")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(message)s",
        datefmt="%H:%M:%S",
    )

    device_path = args.keyboard
    if device_path is None:
        device_path = find_keyboard()
    elif not device_path.startswith("/"):
        device_path = f"/dev/input/by-id/{device_path}"

    if not os.path.exists(device_path):
        sys.exit(f"error: device not found: {device_path}")

    run(device_path, args.threshold, parse_keys(args.keys), args.verbose)


if __name__ == "__main__":
    main()
