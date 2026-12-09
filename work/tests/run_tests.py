"""Simulated tests for the firmware and the app blocks. No hardware is involved.

Usage (from the project folder):
    work\\tools\\venv\\Scripts\\python work\\tests\\run_tests.py

Needs the 'ziglang' package (a C++ compiler) in the Python environment used.
"""
import os
import random
import re
import subprocess
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
INO = os.path.join(ROOT, "RCCar_FINAL", "RCCar_FINAL.ino")
AIA = os.path.join(ROOT, "ArduinoRCCarController_FINAL.aia")
BUILD = os.path.join(HERE, "build")
sys.path.insert(0, HERE)
from blocksim import App  # noqa: E402


def build_sim(name, source_text):
    os.makedirs(BUILD, exist_ok=True)
    ino_copy = os.path.join(BUILD, name + "_sketch.inc")
    open(ino_copy, "w", encoding="utf-8").write(source_text)
    wrapper = os.path.join(BUILD, name + ".cpp")
    open(wrapper, "w", encoding="utf-8").write(
        '#include "Arduino.h"\n#include "%s_sketch.inc"\n#include "../sim_main.cpp"\n' % name)
    exe = os.path.join(BUILD, name + ".exe")
    cmd = [sys.executable, "-m", "ziglang", "c++", "-std=c++17", "-O1", "-Wall", "-Wextra",
           "-I", os.path.join(HERE, "mock"), "-I", BUILD, wrapper, "-o", exe]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise SystemExit("host build of the sketch failed")
    if r.stderr.strip():
        print("host compiler warnings:\n" + r.stderr)
    return exe


def sim(exe, script):
    """script: list of 'rx <ms> <chars>' / 'at <ms>' / 'start <ms>' lines -> list of pin dicts."""
    r = subprocess.run([exe], input="\n".join(script) + "\n", capture_output=True, text=True, check=True)
    out = []
    for line in r.stdout.splitlines():
        d = dict(kv.split("=") for kv in line.split())
        out.append({k: (v if k == "modes" else int(v)) for k, v in d.items()})
    return out


def pins(s):
    return (s["D5"], s["D6"], s["D7"], s["D8"], s["D9"], s["D3"])


# Expected (D5, D6, D7, D8, head D9, back D3)
STOP_DAY = (0, 0, 0, 0, 0, 0)
STOP_NIGHT = (0, 0, 0, 0, 50, 0)
FWD_DAY = (255, 0, 0, 0, 255, 0)
FWD_NIGHT = (255, 0, 0, 0, 255, 50)
BACK_DAY = (0, 255, 0, 0, 0, 255)
BACK_NIGHT = (0, 255, 0, 0, 50, 255)

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def eq(a, b, what=""):
    assert a == b, "%s: got %r, expected %r" % (what, a, b)


# =========================================================== firmware (simulated)
@test
def fw_startup_everything_off_and_pins_configured(exe):
    s = sim(exe, ["at 0", "at 5000"])
    eq(pins(s[0]), STOP_DAY, "pins at start")
    eq(s[0]["modes"], "111111", "all six pins set as OUTPUT")
    eq(s[0]["baud"], 9600, "Bluetooth baud")
    eq(pins(s[1]), STOP_DAY, "pins after 5 s with no commands")


@test
def fw_F_forward(exe):
    eq(pins(sim(exe, ["rx 10 F", "at 20"])[0]), FWD_DAY)


@test
def fw_B_backward(exe):
    eq(pins(sim(exe, ["rx 10 B", "at 20"])[0]), BACK_DAY)


@test
def fw_S_stops_drive_and_steering(exe):
    s = sim(exe, ["rx 10 F", "rx 20 L", "at 30", "rx 40 S", "at 41"])
    eq(pins(s[0]), (255, 0, 255, 0, 255, 0), "driving and steering")
    eq(pins(s[1]), STOP_DAY, "after S")


@test
def fw_L_is_a_250ms_pulse(exe):
    s = sim(exe, ["rx 10 L", "at 11", "at 259", "at 261"])
    eq(pins(s[0])[2:4], (255, 0), "left on")
    eq(pins(s[1])[2:4], (255, 0), "left still on at 249 ms")
    eq(pins(s[2])[2:4], (0, 0), "left off after 250 ms")


@test
def fw_R_is_a_250ms_pulse(exe):
    s = sim(exe, ["rx 10 R", "at 11", "at 259", "at 261"])
    eq(pins(s[0])[2:4], (0, 255))
    eq(pins(s[1])[2:4], (0, 255))
    eq(pins(s[2])[2:4], (0, 0))


@test
def fw_L_then_R_switches_direction(exe):
    eq(pins(sim(exe, ["rx 10 L", "rx 50 R", "at 51"])[0])[2:4], (0, 255))


@test
def fw_F_then_B_switches_direction(exe):
    eq(pins(sim(exe, ["rx 10 F", "rx 50 B", "at 51"])[0]), BACK_DAY)


@test
def fw_lowercase_commands_accepted(exe):
    s = sim(exe, ["rx 10 f", "at 11", "rx 20 s", "at 21", "rx 30 b", "at 31", "rx 40 n", "at 41",
                  "rx 50 s", "rx 51 l", "at 52", "rx 60 r", "at 61", "rx 70 d", "rx 71 s", "at 72"])
    eq(pins(s[0]), FWD_DAY)
    eq(pins(s[1]), STOP_DAY)
    eq(pins(s[2]), BACK_DAY)
    eq(pins(s[3]), BACK_NIGHT)
    eq(pins(s[4])[2:4], (255, 0))
    eq(pins(s[5])[2:4], (0, 255))
    eq(pins(s[6]), STOP_DAY)


@test
def fw_night_mode_lights_in_every_state(exe):
    s = sim(exe, ["rx 10 N", "at 11", "rx 20 F", "at 21", "rx 30 B", "at 31", "rx 40 S", "at 41",
                  "rx 50 D", "at 51"])
    eq(pins(s[0]), STOP_NIGHT, "night, stopped")
    eq(pins(s[1]), FWD_NIGHT, "night, forward")
    eq(pins(s[2]), BACK_NIGHT, "night, backward")
    eq(pins(s[3]), STOP_NIGHT, "night, stopped again")
    eq(pins(s[4]), STOP_DAY, "back to day")


@test
def fw_mode_change_while_moving_does_not_stop_the_car(exe):
    s = sim(exe, ["rx 10 F", "rx 20 N", "at 21", "rx 30 D", "at 31", "rx 40 B", "rx 50 N", "at 51"])
    eq(pins(s[0]), FWD_NIGHT)
    eq(pins(s[1]), FWD_DAY)
    eq(pins(s[2]), BACK_NIGHT)


@test
def fw_mode_commands_do_not_feed_the_timeout(exe):
    s = sim(exe, ["rx 10 F", "rx 300 N", "rx 500 D", "at 609", "at 612"])
    eq(pins(s[0]), FWD_DAY)
    eq(pins(s[1]), STOP_DAY)


@test
def fw_invalid_characters_ignored_and_do_not_feed_timeout(exe):
    s = sim(exe, ["rx 10 F", "rx 100 X", "rx 150 _", "rx 200 7", "rx 400 ?", "at 401", "at 612"])
    eq(pins(s[0]), FWD_DAY, "still forward after junk")
    eq(pins(s[1]), STOP_DAY, "junk did not keep the car alive")


@test
def fw_timeout_stops_drive_after_600ms(exe):
    s = sim(exe, ["rx 10 F", "at 609", "at 612", "at 5000"])
    eq(pins(s[0]), FWD_DAY, "599 ms after the command")
    eq(pins(s[1]), STOP_DAY, "602 ms after the command")
    eq(pins(s[2]), STOP_DAY)


@test
def fw_timeout_in_night_mode_leaves_low_headlights(exe):
    eq(pins(sim(exe, ["rx 5 N", "rx 10 B", "at 700"])[0]), STOP_NIGHT)


@test
def fw_heartbeat_keeps_driving_then_timeout(exe):
    script = ["rx %d F" % t for t in range(10, 3011, 200)] + ["at 3200", "at 3609", "at 3612"]
    s = sim(exe, script)
    eq(pins(s[0]), FWD_DAY)
    eq(pins(s[1]), FWD_DAY)
    eq(pins(s[2]), STOP_DAY)


@test
def fw_steering_held_by_heartbeat_then_released(exe):
    script = ["rx %d L" % t for t in range(10, 1011, 200)]
    script += ["at %d" % t for t in (1200, 1259, 1261)]
    s = sim(exe, script)
    eq(pins(s[0])[2:4], (255, 0))
    eq(pins(s[1])[2:4], (255, 0))
    eq(pins(s[2])[2:4], (0, 0), "released 250 ms after the last L")


@test
def fw_steering_never_gaps_while_held(exe):
    script = []
    for t in range(10, 2011, 200):
        script += ["rx %d L" % t, "at %d" % (t + 1), "at %d" % (t + 199)]
    for st in sim(exe, script):
        eq(pins(st)[2:4], (255, 0), "t=%d" % st["t"])


@test
def fw_steering_pulse_while_driving_keeps_drive_on(exe):
    s = sim(exe, ["rx 10 F", "rx 100 L", "at 200", "at 360", "at 699", "at 702"])
    eq(pins(s[0]), (255, 0, 255, 0, 255, 0))
    eq(pins(s[1]), FWD_DAY, "steering expired, still driving")
    eq(pins(s[2]), FWD_DAY)
    eq(pins(s[3]), STOP_DAY, "timeout 600 ms after the last command")


@test
def fw_SF_releases_steering_and_keeps_driving(exe):
    s = sim(exe, ["rx 10 F", "rx 100 L", "rx 150 SF", "at 151"])
    eq(pins(s[0]), FWD_DAY)


@test
def fw_SL_stops_drive_and_keeps_steering(exe):
    s = sim(exe, ["rx 10 F", "rx 100 L", "rx 150 SL", "at 151"])
    eq(pins(s[0]), (0, 0, 255, 0, 0, 0))


@test
def fw_millis_rollover(exe):
    # the 32-bit millisecond counter wraps 296 ms after this start value
    s = sim(exe, ["start 4294967000", "rx 10 F", "rx 200 F", "rx 250 L", "at 290", "at 310",
                  "rx 400 F", "at 499", "at 502", "at 999", "at 1002"])
    eq(pins(s[0]), (255, 0, 255, 0, 255, 0), "before wrap")
    eq(pins(s[1]), (255, 0, 255, 0, 255, 0), "just after wrap")
    eq(pins(s[2]), (255, 0, 255, 0, 255, 0), "steering 249 ms")
    eq(pins(s[3]), FWD_DAY, "steering expired across the wrap")
    eq(pins(s[4]), FWD_DAY)
    eq(pins(s[5]), STOP_DAY, "timeout across the wrap")


@test
def fw_fuzz_never_drives_both_sides_and_always_stops(exe):
    rng = random.Random(1234)
    for _ in range(20):
        t, script = 0, []
        for _ in range(200):
            t += rng.randint(1, 400)
            script += ["rx %d %s" % (t, rng.choice("FBLRSDNfblrsdnXq_")), "at %d" % (t + 1)]
        script += ["at %d" % (t + 700)]
        states = sim(exe, script)
        for st in states:
            assert not (st["D5"] and st["D6"]), "both drive pins high at t=%d" % st["t"]
            assert not (st["D7"] and st["D8"]), "both steering pins high at t=%d" % st["t"]
        eq(pins(states[-1])[:4], (0, 0, 0, 0), "motors off after 700 ms of silence")


# =========================================================== app blocks (simulated)
def connected_app(night=False):
    a = App(AIA)
    a.fire("Screen1", "Initialize")
    a.props[("swDayNight", "On")] = night
    a.fire("ConnectToCar", "BeforePicking")
    a.props[("ConnectToCar", "Selection")] = a.props[("ConnectToCar", "Elements")][0]
    a.fire("ConnectToCar", "AfterPicking")
    return a


def status(a):
    return (a.props[("lblStatus", "Text")], a.props[("lblStatus", "TextColor")])


@test
def app_initialize_sets_status_mode_and_asks_permission(_):
    a = App(AIA)
    a.fire("Screen1", "Initialize")
    eq(status(a), ("Disconnected", "red"))
    eq(a.props[("lblMode", "Text")], "Mode: Day")
    eq(a.permission_requests, ["android.permission.BLUETOOTH_CONNECT"])
    a.fire("Screen1", "PermissionGranted", permissionName="BLUETOOTH_CONNECT")
    eq(a.permission_requests[-1], "android.permission.BLUETOOTH_SCAN")
    a.fire("Screen1", "PermissionGranted", permissionName="BLUETOOTH_SCAN")
    eq(len(a.permission_requests), 2, "no permission request loop")
    a.fire("Screen1", "PermissionDenied", component="Screen1", functionName="AskForPermission",
           permissionName="BLUETOOTH_CONNECT")
    eq(len(a.alerts), 1, "denial shows a message")


@test
def app_nothing_is_sent_while_disconnected(_):
    a = App(AIA)
    a.fire("Screen1", "Initialize")
    for b in ("btnForward", "btnBackward", "btnLeft", "btnRight"):
        a.fire(b, "TouchDown")
        a.fire(b, "TouchUp")
    a.fire("btnStop", "Click")
    a.fire("swDayNight", "Changed")
    a.fire("btnDisconnect", "Click")
    for _ in range(5):
        a.time += 200
        a.tick()
    eq(a.sent, [], "bytes sent while disconnected")
    eq(len(a.alerts), 5, "one 'not connected' message per press")
    eq((a.globals["driveCmd"], a.globals["steerCmd"]), ("S", "S"))


@test
def app_before_picking_handles_bluetooth_problems(_):
    a = App(AIA)
    a.bt_available = False
    a.fire("ConnectToCar", "BeforePicking")
    eq(len(a.alerts), 1, "no Bluetooth")
    a.bt_available, a.bt_enabled = True, False
    a.fire("ConnectToCar", "BeforePicking")
    eq(len(a.alerts), 2, "Bluetooth off")
    a.bt_enabled, a.paired = True, []
    a.fire("ConnectToCar", "BeforePicking")
    eq(len(a.dialogs), 1, "no paired devices")
    a.paired = ["00:11:22:33:44:55 HC-05", "AA:BB:CC:DD:EE:FF Headset"]
    a.fire("ConnectToCar", "BeforePicking")
    eq(a.props[("ConnectToCar", "Elements")], a.paired)
    eq(len(a.dialogs), 1)


@test
def app_connect_success_sends_stop_and_mode(_):
    a = connected_app()
    eq(status(a), ("Connected", "green"))
    eq(a.sent_text(), "SD")
    eq(a.props[("ConnectToCar", "Enabled")], True)
    eq(connected_app(night=True).sent_text(), "SN")


@test
def app_connect_failure_is_reported_and_not_shown_as_connected(_):
    a = App(AIA)
    a.fire("Screen1", "Initialize")
    a.connect_result = False
    a.fire("ConnectToCar", "BeforePicking")
    a.props[("ConnectToCar", "Selection")] = a.paired[0]
    a.fire("ConnectToCar", "AfterPicking")
    eq(status(a), ("Connection Failed", "red"))
    eq(a.globals["connected"], False)
    eq(len(a.alerts), 1, "exactly one message (error 507 is not reported twice)")
    eq(a.props[("ConnectToCar", "Enabled")], True)
    a.fire("btnForward", "TouchDown")
    eq(a.sent, [])


@test
def app_empty_selection_does_nothing(_):
    a = App(AIA)
    a.fire("Screen1", "Initialize")
    a.fire("ConnectToCar", "AfterPicking")
    eq(status(a), ("Disconnected", "red"))
    eq(a.link_up, False)


@test
def app_hold_and_release_each_direction(_):
    for b, c in (("btnForward", "F"), ("btnBackward", "B"), ("btnLeft", "L"), ("btnRight", "R")):
        a = connected_app()
        a.goto(1000)
        a.fire(b, "TouchDown")
        for _ in range(3):
            a.time += 200
            a.tick()
        a.fire(b, "TouchUp")
        eq(a.sent_text(1000), c * 4 + "S", b)
        a.time += 200
        a.tick()
        eq(a.sent_text(1000), c * 4 + "SS", "idle heartbeat is S")


@test
def app_drive_and_steer_together(_):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    a.fire("btnLeft", "TouchDown")
    a.time += 200
    a.tick()
    eq(a.sent_text(1000), "FLFL", "both letters in the heartbeat")
    mark = a.time = a.time + 50
    a.fire("btnLeft", "TouchUp")
    eq(a.sent_text(mark), "SF", "steering released, drive restored")
    a.time += 150
    a.tick()
    eq(a.sent_text(mark), "SFF")
    mark = a.time = a.time + 50
    a.fire("btnRight", "TouchDown")
    a.fire("btnForward", "TouchUp")
    eq(a.sent_text(mark), "RSR", "drive released, steering restored")
    a.fire("btnRight", "TouchUp")
    eq(a.sent_text(mark), "RSRS")
    eq((a.globals["driveCmd"], a.globals["steerCmd"]), ("S", "S"))


@test
def app_stop_button_clears_everything(_):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    a.fire("btnLeft", "TouchDown")
    a.fire("btnStop", "Click")
    a.time += 200
    a.tick()
    eq(a.sent_text(1000), "FLSS")
    eq(a.alerts, [])


@test
def app_day_night_switch(_):
    a = connected_app()
    a.goto(1000)
    a.props[("swDayNight", "On")] = True
    a.fire("swDayNight", "Changed")
    eq(a.props[("lblMode", "Text")], "Mode: Night")
    a.props[("swDayNight", "On")] = False
    a.fire("swDayNight", "Changed")
    eq(a.props[("lblMode", "Text")], "Mode: Day")
    eq(a.sent_text(1000), "ND")


@test
def app_disconnect_button_stops_then_closes(_):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    a.fire("btnDisconnect", "Click")
    eq(a.sent_text(1000), "FS")
    eq(a.link_up, False)
    eq(status(a), ("Disconnected", "red"))
    a.time += 200
    a.tick()
    a.fire("btnForward", "TouchDown")
    eq(a.sent_text(1000), "FS", "nothing after disconnect")


@test
def app_link_loss_is_detected_and_reported_once(_):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    a.link_dead = True
    a.time += 200
    a.tick()
    eq(status(a), ("Disconnected", "red"))
    eq(a.globals["connected"], False)
    eq((a.globals["driveCmd"], a.globals["steerCmd"]), ("S", "S"))
    eq(len(a.alerts), 1)
    for _ in range(5):
        a.time += 200
        a.tick()
    a.fire("btnForward", "TouchUp")
    eq(len(a.alerts), 1, "no repeated messages")
    eq(a.sent_text(1000), "F")


@test
def app_link_loss_while_idle_is_detected_by_heartbeat(_):
    a = connected_app()
    a.link_dead = True
    a.time += 200
    a.tick()
    eq(status(a), ("Disconnected", "red"))


@test
def app_reconnect_after_loss_starts_clean(_):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    a.fire("btnLeft", "TouchDown")
    a.link_dead = True
    a.time += 200
    a.tick()
    a.goto(a.time + 3000)
    mark = a.time
    a.fire("ConnectToCar", "BeforePicking")
    a.fire("ConnectToCar", "AfterPicking")
    eq(status(a), ("Connected", "green"))
    a.time += 200
    a.tick()
    a.time += 200
    a.tick()
    eq(a.sent_text(mark), "SDSS", "no stale F or L after reconnecting")


@test
def app_picking_again_while_connected_stops_first(_):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    a.fire("ConnectToCar", "AfterPicking")
    eq(a.sent_text(1000), "FSSD")


@test
def app_held_command_is_dropped_after_the_app_was_paused(_):
    a = connected_app()
    a.goto(1000)
    a.tick()
    a.fire("btnForward", "TouchDown")
    a.time += 200
    a.tick()
    mark = a.time = a.time + 5000   # timer did not run for 5 s; no TouchUp arrived
    a.tick()
    a.time += 200
    a.tick()
    eq(a.sent_text(mark), "SSS", "no F after resuming")
    eq(a.globals["driveCmd"], "S")


@test
def app_other_errors_are_shown(_):
    a = connected_app()
    a.error(999, "something else")
    eq(len(a.alerts), 1)
    assert "999" in a.alerts[0]
    eq(status(a), ("Connected", "green"))


@test
def app_only_protocol_letters_are_ever_sent(_):
    rng = random.Random(99)
    a = connected_app()
    buttons = ["btnForward", "btnBackward", "btnLeft", "btnRight"]
    for _ in range(3000):
        a.time += rng.randint(1, 250)
        r = rng.random()
        if r < 0.5:
            a.fire(rng.choice(buttons), rng.choice(["TouchDown", "TouchUp"]))
        elif r < 0.8:
            a.tick()
        elif r < 0.85:
            a.fire("btnStop", "Click")
        elif r < 0.9:
            a.props[("swDayNight", "On")] = not a.props[("swDayNight", "On")]
            a.fire("swDayNight", "Changed")
        elif r < 0.93:
            a.link_dead = True
        elif r < 0.97:
            a.fire("ConnectToCar", "AfterPicking")
        else:
            a.fire("btnDisconnect", "Click")
    assert a.sent, "fuzz produced no traffic"
    assert re.fullmatch(r"[FBLRSND]+", a.sent_text()), "unexpected characters sent"
    for _, t in a.sent:
        eq(len(t), 1, "single-character writes")


# =========================================================== app + firmware together (simulated)
def replay(exe, app, checks):
    script = ["rx %d %s" % (t, c) for t, c in app.sent]
    merged = sorted(script + ["at %d" % t for t in checks], key=lambda l: (int(l.split()[1]), l[0] == "a"))
    return sim(exe, merged)


@test
def e2e_hold_forward_then_release(exe):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    for _ in range(10):
        a.time += 200
        a.tick()
    a.time += 100
    a.fire("btnForward", "TouchUp")   # t = 3100
    s = replay(exe, a, [999, 1001, 2990, 3099, 3101])
    eq(pins(s[0]), STOP_DAY)
    eq(pins(s[1]), FWD_DAY)
    eq(pins(s[2]), FWD_DAY, "still driving after 2 s (heartbeat beats the timeout)")
    eq(pins(s[3]), FWD_DAY)
    eq(pins(s[4]), STOP_DAY, "stops on release")


@test
def e2e_steer_while_driving(exe):
    a = connected_app()
    a.goto(1000)
    a.fire("btnForward", "TouchDown")
    a.time = 1100
    a.fire("btnLeft", "TouchDown")
    for t in (1200, 1400, 1600):
        a.time = t
        a.tick()
    a.time = 1700
    a.fire("btnLeft", "TouchUp")
    a.time = 1800
    a.tick()
    s = replay(exe, a, [1650, 1701, 1850])
    eq(pins(s[0]), (255, 0, 255, 0, 255, 0), "driving and steering")
    eq(pins(s[1]), FWD_DAY, "steering released at once, still driving")
    eq(pins(s[2]), FWD_DAY)


@test
def e2e_link_loss_stops_the_car_within_timeout(exe):
    a = connected_app(night=True)
    a.goto(1000)
    a.fire("btnBackward", "TouchDown")
    for t in (1200, 1400):
        a.time = t
        a.tick()
    a.link_dead = True                # phone out of range from t=1400
    for t in (1600, 1800, 2000):
        a.time = t
        a.tick()
    s = replay(exe, a, [1500, 1999, 2002])
    eq(pins(s[0]), BACK_NIGHT)
    eq(pins(s[1]), BACK_NIGHT, "599 ms after the last received command")
    eq(pins(s[2]), STOP_NIGHT, "firmware timeout stopped the car")
    eq(status(a), ("Disconnected", "red"))


@test
def e2e_app_paused_while_holding(exe):
    a = connected_app()
    a.goto(1000)
    a.tick()
    a.fire("btnForward", "TouchDown")
    a.time = 1200
    a.tick()
    a.time = 9000                     # app in background, timer frozen
    a.tick()
    s = replay(exe, a, [1700, 1802, 9001, 9500])
    eq(pins(s[0]), FWD_DAY)
    eq(pins(s[1]), STOP_DAY, "firmware timeout while the app was paused")
    eq(pins(s[2]), STOP_DAY, "car does not restart when the app resumes")
    eq(pins(s[3]), STOP_DAY)


def main():
    src = open(INO, encoding="utf-8").read()
    exe = build_sim("sim_softserial", src)
    assert "#define USE_SOFTWARE_SERIAL 1" in src
    exe_hw = build_sim("sim_hwserial", src.replace("#define USE_SOFTWARE_SERIAL 1", "#define USE_SOFTWARE_SERIAL 0"))
    failed = 0
    runs = [(t, exe, "") for t in TESTS] + [(t, exe_hw, " [D0/D1 build]") for t in TESTS if t.__name__.startswith("fw_")]
    for fn, e, tag in runs:
        try:
            fn(e)
            print("PASS  %s%s" % (fn.__name__, tag))
        except Exception:
            failed += 1
            print("FAIL  %s%s" % (fn.__name__, tag))
            traceback.print_exc()
    print("\n%d run, %d passed, %d failed" % (len(runs), len(runs) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
