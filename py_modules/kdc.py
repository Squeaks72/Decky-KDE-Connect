"""Runs KDE Connect's daemon inside the gamescope session and talks to it over D-Bus. No Decky imports.

gamescope's Xwayland servers pass synthetic input to the compositor, so a single daemon on Steam's display
controls whatever has focus: it never has to be restarted when a game starts.
"""
import json, os, re, subprocess

UNIT = "decky-kdeconnect.service"
DEST, ROOT = "org.kde.kdeconnect", "/modules/kdeconnect"
DAEMON, DEVICE = "org.kde.kdeconnect.daemon", "org.kde.kdeconnect.device"
ID = re.compile(r"[A-Za-z0-9_]+")
ACTIONS = {"pair": "requestPairing", "accept": "acceptPairing", "cancel": "cancelPairing", "unpair": "unpair"}


class KdcError(Exception):
    pass


def environment():
    """Decky's own environment points at its bundled libraries, which break system programs."""
    run = f"/run/user/{os.getuid()}"
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("LD_", "PYTHON", "_MEI", "_PYI")) and k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    env.update(PATH="/usr/local/bin:/usr/bin:/bin", XDG_RUNTIME_DIR=run, DBUS_SESSION_BUS_ADDRESS=f"unix:path={run}/bus")
    return env


def run(*cmd):
    try:
        return subprocess.run(cmd, env=environment(), capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise KdcError(f"{cmd[0]}: {e}")


def game_display():
    """Steam's X display, or "" outside Game Mode (the file can be stale, so ask the X server itself)."""
    try:
        with open(f"/run/user/{os.getuid()}/gamescope-environment") as f:
            display = dict(line.strip().split("=", 1) for line in f if "=" in line).get("DISPLAY", "")
    except OSError:
        return ""
    if not re.fullmatch(r":\d+(\.\d+)?", display):
        return ""
    r = run("xprop", "-display", display, "-root", "GAMESCOPE_PID")
    return display if r.returncode == 0 and "=" in r.stdout else ""


def running():
    return run("systemctl", "--user", "is-active", "--quiet", UNIT).returncode == 0


def start(display):
    r = run("systemd-run", "--user", "--collect", "--quiet", f"--unit={UNIT}", "--description=KDE Connect (Game Mode)",
            "-E", f"DISPLAY={display}", "-E", "QT_QPA_PLATFORM=xcb", "-E", "XDG_SESSION_TYPE=x11",
            "/usr/bin/kdeconnectd", "--replace")
    if r.returncode:
        raise KdcError(r.stderr.strip() or "KDE Connect did not start")


def stop():
    if running():
        run("systemctl", "--user", "stop", UNIT)


def sync(enabled):
    """Make the daemon match the switch. Outside Game Mode the desktop runs its own, so ours stays away."""
    display = game_display() if enabled else ""
    if display and not running():
        start(display)
    elif not display:
        stop()
    return bool(display)


def _call(path, interface, method, *args):
    r = run("busctl", "--user", "--json=short", "--auto-start=no", "call", DEST, path, interface, method, *args)
    if r.returncode:
        raise KdcError(r.stderr.strip() or f"{method} failed")
    return json.loads(r.stdout)["data"] if r.stdout.strip() else None


def devices():
    found = []
    for i in _call(ROOT, DAEMON, "devices", "bb", "false", "false")[0]:
        try:
            props = _call(f"{ROOT}/devices/{i}", "org.freedesktop.DBus.Properties", "GetAll", "s", DEVICE)[0]
        except KdcError:
            continue                        # it went away after it was listed
        p = {k: v["data"] for k, v in props.items()}
        if p["isReachable"] or p["isPaired"]:
            found.append({"id": i, "name": p["name"], "reachable": p["isReachable"], "paired": p["isPaired"],
                          "requested": p["isPairRequested"], "incoming": p["isPairRequestedByPeer"],
                          "key": p["verificationKey"]})
    return sorted(found, key=lambda d: (not d["paired"], d["name"].lower()))


def act(device, action):
    if not ID.fullmatch(device) or action not in ACTIONS:
        raise KdcError("Unknown device or action")
    _call(f"{ROOT}/devices/{device}", DEVICE, ACTIONS[action])


def refresh():
    _call(ROOT, DAEMON, "forceOnNetworkChange")
