# keychatter-fix

Per-key keyboard chatter fix for Linux. Suppresses rapid double-typing (key chatter) on specified keys only, leaving all other keys completely unaffected.

Unlike global debounce tools that add latency to every keypress, this tool targets only the keys that actually chatter — so healthy keys have zero added input lag.

## Installation

Requires Python 3 and `libevdev`:

```bash
sudo apt install python3-libevdev
```

Or via pip:

```bash
pip install libevdev
```

## Usage

```bash
sudo python3 keychatter_fix.py --keys KEY_N,KEY_E -t 30 -v
```

The script must run as root (or with access to `/dev/input/` and `/dev/uinput`).

### Options

| Flag | Description |
|---|---|
| `--keys` | Comma-separated list of `KEY_*` names to debounce (required) |
| `-t, --threshold` | Debounce threshold in milliseconds (default: 30) |
| `-k, --keyboard` | Device path or name from `/dev/input/by-id/` (auto-detected if omitted) |
| `-v, --verbose` | Log filtered (suppressed) events to stderr |

### Finding your keyboard device

```bash
ls /dev/input/by-id/*-event-kbd
```

Pick the one matching your keyboard. You can pass just the filename:

```bash
sudo python3 keychatter_fix.py -k usb-Logitech_G613_-event-kbd --keys KEY_N
```

### Identifying chattering keys

Run with `-v` and type normally. When a key chatters, you'll see it logged:

```
12:34:56 keychatter-fix filtered chatter: KEY_N (12.3 ms)
```

Start with a generous `--keys` list and a low threshold, then narrow down.

## systemd service

To run automatically at boot:

1. Copy the service file:
   ```bash
   sudo cp keychatter-fix.service /etc/systemd/system/
   ```

2. Edit the service to set your path and keys:
   ```bash
   sudo systemctl edit --full keychatter-fix
   ```

3. Enable and start:
   ```bash
   sudo systemctl enable --now keychatter-fix
   ```

Check status with `sudo systemctl status keychatter-fix`.

### Adding or removing keys

To change which keys are debounced or adjust the threshold, edit the service file:

```bash
sudo systemctl edit --full keychatter-fix
```

Update the `--keys` list or `-t` value in the `ExecStart=` line, then reload and restart:

```bash
sudo systemctl daemon-reload
sudo systemctl restart keychatter-fix
```

## Common key names

| Key | Name |
|---|---|
| A–Z | `KEY_A` .. `KEY_Z` |
| 0–9 | `KEY_0` .. `KEY_9` |
| Space | `KEY_SPACE` |
| Enter | `KEY_ENTER` |
| Backspace | `KEY_BACKSPACE` |
| Tab | `KEY_TAB` |
| Shift | `KEY_LEFTSHIFT`, `KEY_RIGHTSHIFT` |
| Ctrl | `KEY_LEFTCTRL`, `KEY_RIGHTCTRL` |
| Alt | `KEY_LEFTALT`, `KEY_RIGHTALT` |

Full list: run `python3 -c "import libevdev; [print(c.name) for c in libevdev.EV_KEY.codes]"`.

## How it works

The script grabs the physical keyboard device exclusively and creates a virtual device via uinput. All events are forwarded immediately, except for key-down events on monitored keys that occur within the threshold window after the last key-up — those are suppressed as chatter.

## Credits

Filtering approach based on [KeyboardChatteringFix-Linux](https://github.com/finkrer/KeyboardChatteringFix-Linux).

## License

MIT
