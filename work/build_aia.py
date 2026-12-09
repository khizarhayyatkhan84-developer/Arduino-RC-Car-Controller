"""Build ArduinoRCCarController_v2.aia from the extracted original export.

Usage: python -I build_aia.py <extracted_src_dir> <output_aia>
"""
import json
import sys
import zipfile
from xml.sax.saxutils import escape

SRC, OUT = sys.argv[1], sys.argv[2]
OLD_NAME = "ArduinoRCCarController_copy"
NEW_NAME = "ArduinoRCCarController_FINAL"

NAVY, PANEL, TEAL, RED, WHITE, NONE = (
    "&HFF101B2D", "&HFF1B2A40", "&HFF20B8A5", "&HFFE74C3C", "&HFFFFFFFF", "&H00FFFFFF")
CENTER_H, CENTER_V = "3", "2"


def pct(n):
    return str(-1000 - n)


# ---------------------------------------------------------------- Designer
_uuid = [700100100]


def comp(name, ctype, version, children=None, **props):
    _uuid[0] += 7919
    d = {"$Name": name, "$Type": ctype, "$Version": str(version)}
    d.update(props)
    d["Uuid"] = str(_uuid[0])
    if children:
        d["$Components"] = children
    return d


def spacer(name, height=None, width=None):
    p = {"Text": ""}
    if height:
        p["Height"] = str(height)
    if width:
        p["Width"] = str(width)
    return comp(name, "Label", 6, **p)


def hz(name, children, **props):
    return comp(name, "HorizontalArrangement", 4, children,
                AlignHorizontal=CENTER_H, AlignVertical=CENTER_V, **props)


def button(name, text, color, width, height, size="16"):
    return comp(name, "Button", 8, BackgroundColor=color, FontBold="True", FontSize=size,
                Height=height, Width=width, Shape="1", Text=text, TextColor=WHITE)


def find_scm(path):
    s = open(path, encoding="utf-8").read()
    return json.loads(s[s.index("$JSON") + 5:s.rindex("|#")])


import glob
import os

scm_path = glob.glob(os.path.join(SRC, "src", "appinventor", "*", OLD_NAME, "Screen1.scm"))[0]
account = os.path.basename(os.path.dirname(os.path.dirname(scm_path)))
form = find_scm(scm_path)
P = form["Properties"]

# Existing components are kept (names, Uuids, properties).
existing = {}


def walk(c):
    for ch in c.get("$Components", []):
        existing[ch["$Name"]] = ch
        walk(ch)


walk(P)
vaMain, lblTitle, lblSubtitle = existing["vaMain"], existing["lblTitle"], existing["lblSubtitle"]

# Screen1: keep what is there, drop the toolkit subset (it hid the whole
# Connectivity palette, including BluetoothClient), add theme colours.
P.pop("BlocksToolkit", None)
P["AccentColor"] = TEAL
P["PrimaryColor"] = NAVY
P["PrimaryColorDark"] = NAVY
P["AppName"] = "Arduino RC Car Controller"

# vaMain: automatic height (fill-parent height is not honoured on a scrollable screen).
vaMain.pop("Height", None)
vaMain.pop("AlignVertical", None)

vaMain["$Components"] = [
    lblTitle,
    lblSubtitle,  # was a direct child of Screen1 in the export; moved inside vaMain
    spacer("sp1", height=16),
    hz("hzConnect", [
        comp("ConnectToCar", "ListPicker", 10, BackgroundColor=TEAL, FontBold="True",
             FontSize="15", Height="50", Width=pct(45), Shape="1", Text="Connect to Car",
             TextColor=WHITE, Title="Select your HC-05",
             ItemBackgroundColor=NAVY, ItemTextColor=WHITE),
        spacer("spC", width=10),
        comp("btnDisconnect", "Button", 8, BackgroundColor=NAVY, FontSize="15",
             Height="50", Width=pct(40), Shape="1", Text="Disconnect", TextColor=WHITE),
    ], BackgroundColor=PANEL, Width=pct(95), Height="70"),
    spacer("spS", height=6),
    hz("hzStatus", [
        comp("lblStatusCaption", "Label", 6, FontSize="15", Text="Status:  ", TextColor=WHITE),
        comp("lblStatus", "Label", 6, FontBold="True", FontSize="15", Text="Disconnected",
             TextColor="&HFFFF0000"),
    ], BackgroundColor=PANEL, Width=pct(95), Height="40"),
    spacer("sp2", height=16),
    hz("hzRowTop", [button("btnForward", "FORWARD", TEAL, pct(32), pct(12))], Width="-2"),
    spacer("sp3", height=8),
    hz("hzRowMid", [
        button("btnLeft", "LEFT", TEAL, pct(28), pct(12)),
        spacer("spL", width=10),
        button("btnStop", "STOP", RED, pct(30), pct(14), size="20"),
        spacer("spR", width=10),
        button("btnRight", "RIGHT", TEAL, pct(28), pct(12)),
    ], Width="-2"),
    spacer("sp4", height=8),
    hz("hzRowBottom", [button("btnBackward", "BACK", TEAL, pct(32), pct(12))], Width="-2"),
    spacer("sp5", height=16),
    hz("hzMode", [
        comp("swDayNight", "Switch", 1, FontSize="15", Text="Night Mode", TextColor=WHITE,
             ThumbColorActive=TEAL, TrackColorActive=NAVY),
        spacer("spM", width=10),
        comp("lblMode", "Label", 6, FontBold="True", FontSize="15", Text="Mode: Day",
             TextColor=WHITE),
    ], BackgroundColor=PANEL, Width=pct(95), Height="60"),
]

P["$Components"] = [
    vaMain,
    comp("BluetoothClient1", "BluetoothClient", 8, DisconnectOnError="True"),
    comp("Clock1", "Clock", 4, TimerAlwaysFires="False", TimerInterval="200"),
    comp("Notifier1", "Notifier", 7),
]

scm_text = "#|\n$JSON\n" + json.dumps(form, separators=(",", ":"), ensure_ascii=False) + "\n|#"

# ---------------------------------------------------------------- Blocks
TYPES = {}


def reg(c):
    TYPES[c["$Name"]] = c["$Type"]
    for ch in c.get("$Components", []):
        reg(ch)


reg(P)
TYPES["Screen1"] = "Form"
_id = [0]


def blk(btype, inner, top=None):
    _id[0] += 1
    pos = ' x="%d" y="%d"' % top if top else ""
    return '<block type="%s" id="rc%04d"%s>%s</block>' % (btype, _id[0], pos, inner)


def field(n, v):
    return '<field name="%s">%s</field>' % (n, escape(str(v)))


def val(n, b):
    return '<value name="%s">%s</value>' % (n, b)


def stmt(n, blocks):
    return '<statement name="%s">%s</statement>' % (n, seq(blocks)) if blocks else ""


def seq(blocks):
    """Chain statement blocks with <next>."""
    out = ""
    for b in reversed(blocks):
        if out:
            assert b.endswith("</block>")
            b = b[:-len("</block>")] + "<next>" + out + "</next></block>"
        out = b
    return out


def text(s):
    return blk("text", field("TEXT", s))


def num(n):
    return blk("math_number", field("NUM", n))


def true():
    return blk("logic_boolean", field("BOOL", "TRUE"))


def false():
    return blk("logic_false", field("BOOL", "FALSE"))


def not_(b):
    return blk("logic_negate", val("BOOL", b))


def minus(a, b):
    return blk("math_subtract", val("A", a) + val("B", b))


def and_(a, b):
    return blk("logic_operation", field("OP", "AND") + val("A", a) + val("B", b))


def eq(a, b):
    return blk("logic_compare", field("OP", "EQ") + val("A", a) + val("B", b))


def neq(a, b):
    return blk("logic_compare", field("OP", "NEQ") + val("A", a) + val("B", b))


def or_(a, b):
    return blk("logic_or", field("OP", "OR") + val("A", a) + val("B", b))


def num_cmp(op, a, b):
    return blk("math_compare", field("OP", op) + val("A", a) + val("B", b))


def join(*parts):
    return blk("text_join", '<mutation items="%d"></mutation>' % len(parts)
               + "".join(val("ADD%d" % i, p) for i, p in enumerate(parts)))


def is_empty_text(b):
    return blk("text_isEmpty", val("VALUE", b))


def contains(t, piece):
    return blk("text_contains", '<mutation mode="CONTAINS"></mutation>' + field("OP", "CONTAINS")
               + val("TEXT", t) + val("PIECE", piece))


def list_empty(b):
    return blk("lists_is_empty", val("LIST", b))


def red():
    return blk("color_red", field("COLOR", "#ff0000"))


def green():
    return blk("color_green", field("COLOR", "#00ff00"))


def gget(name):
    return blk("lexical_variable_get", field("VAR", "global " + name))


def gset(name, b):
    return blk("lexical_variable_set", field("VAR", "global " + name) + val("VALUE", b))


def pget(name):  # procedure parameter
    return blk("lexical_variable_get", field("VAR", name))


def eget(name):  # event parameter
    return blk("lexical_variable_get",
               '<mutation><eventparam name="%s"></eventparam></mutation>' % name + field("VAR", name))


def _cmut(c, extra):
    return '<mutation component_type="%s" %s is_generic="false" instance_name="%s"></mutation>' % (
        TYPES[c], extra, c)


def prop_get(c, p):
    return blk("component_set_get", _cmut(c, 'set_or_get="get" property_name="%s"' % p)
               + field("COMPONENT_SELECTOR", c) + field("PROP", p))


def prop_set(c, p, b):
    return blk("component_set_get", _cmut(c, 'set_or_get="set" property_name="%s"' % p)
               + field("COMPONENT_SELECTOR", c) + field("PROP", p) + val("VALUE", b))


def call(c, m, *args):
    return blk("component_method", _cmut(c, 'method_name="%s"' % m)
               + field("COMPONENT_SELECTOR", c)
               + "".join(val("ARG%d" % i, a) for i, a in enumerate(args)))


def if_(branches, else_=None):
    """branches: [(cond, [stmts]), ...]"""
    mut = ""
    if len(branches) > 1 or else_ is not None:
        mut = "<mutation"
        if len(branches) > 1:
            mut += ' elseif="%d"' % (len(branches) - 1)
        if else_ is not None:
            mut += ' else="1"'
        mut += "></mutation>"
    body = mut
    for i, (c, s) in enumerate(branches):
        body += val("IF%d" % i, c) + stmt("DO%d" % i, s)
    if else_ is not None:
        body += stmt("ELSE", else_)
    return blk("controls_if", body)


PROCS = {}


def proc_call(name, *args):
    params = PROCS[name]
    assert len(params) == len(args), name
    mut = '<mutation name="%s">%s</mutation>' % (
        name, "".join('<arg name="%s"></arg>' % p for p in params))
    return blk("procedures_callnoreturn", mut + field("PROCNAME", name)
               + "".join(val("ARG%d" % i, a) for i, a in enumerate(args)))


TOP = []
_cols = {0: 20, 1: 20}


def top(make, col, height):
    pos = (20 + col * 700, _cols[col])
    _cols[col] += height
    TOP.append(make(pos))


def gvar(name, b, h=40):
    top(lambda pos: blk("global_declaration", field("NAME", name) + val("VALUE", b), pos), 0, h)


def proc(name, params, body, h):
    PROCS[name] = params
    mut = "<mutation>%s</mutation>" % "".join('<arg name="%s"></arg>' % p for p in params)
    inner = (mut + field("NAME", name)
             + "".join(field("VAR%d" % i, p) for i, p in enumerate(params)))
    top(lambda pos: blk("procedures_defnoreturn", inner + stmt("STACK", body()), pos), 0, h)


def event(c, e, body, h):
    mut = '<mutation component_type="%s" is_generic="false" instance_name="%s" event_name="%s"></mutation>' % (
        TYPES[c], c, e)
    top(lambda pos: blk("component_event", mut + field("COMPONENT_SELECTOR", c) + stmt("DO", body), pos), 1, h)


BT = "BluetoothClient1"
connected_now = lambda: prop_get(BT, "IsConnected")
send = lambda b: call(BT, "SendText", b)
alert = lambda b: call("Notifier1", "ShowAlert", b)

gvar("connected", false())
gvar("driveCmd", text("S"))
gvar("steerCmd", text("S"))
gvar("lastTick", num(0), 60)

proc("SetStatus", ["text", "color"], lambda: [
    prop_set("lblStatus", "Text", pget("text")),
    prop_set("lblStatus", "TextColor", pget("color")),
], 120)

def _axis_proc(name, var):
    proc(name, ["cmd"], lambda: [
        if_([(connected_now(), [
            gset(var, pget("cmd")),
            send(pget("cmd")),
        ])], else_=[alert(text("Not connected - tap Connect to Car"))]),
    ], 200)


_axis_proc("Drive", "driveCmd")   # F / B
_axis_proc("Steer", "steerCmd")   # L / R

# S stops both motors in the firmware, so re-send the steering command if it is still held.
proc("ReleaseDrive", [], lambda: [
    gset("driveCmd", text("S")),
    if_([(connected_now(), [
        send(text("S")),
        if_([(neq(gget("steerCmd"), text("S")), [send(gget("steerCmd"))])]),
    ])]),
], 240)

# S is the only command that releases steering at once; it also stops the drive
# motor, so the drive command is re-sent straight after it if still held.
proc("ReleaseSteer", [], lambda: [
    gset("steerCmd", text("S")),
    if_([(connected_now(), [
        send(text("S")),
        if_([(neq(gget("driveCmd"), text("S")), [send(gget("driveCmd"))])]),
    ])]),
], 240)

proc("StopCar", [], lambda: [
    gset("driveCmd", text("S")),
    gset("steerCmd", text("S")),
    if_([(connected_now(), [send(text("S"))])]),
], 200)

proc("SendMode", [], lambda: [
    if_([(prop_get("swDayNight", "On"), [prop_set("lblMode", "Text", text("Mode: Night"))])],
        else_=[prop_set("lblMode", "Text", text("Mode: Day"))]),
    if_([(connected_now(), [
        if_([(prop_get("swDayNight", "On"), [send(text("N"))])], else_=[send(text("D"))]),
    ])]),
], 320)

proc("ConnectionLost", [], lambda: [
    gset("connected", false()),
    gset("driveCmd", text("S")),
    gset("steerCmd", text("S")),
    call(BT, "Disconnect"),
    proc_call("SetStatus", text("Disconnected"), red()),
    alert(text("Connection to the car was lost")),
], 220)

event("Screen1", "Initialize", [
    proc_call("SetStatus", text("Disconnected"), red()),
    prop_set("lblMode", "Text", text("Mode: Day")),
    call("Screen1", "AskForPermission", text("android.permission.BLUETOOTH_CONNECT")),
], 160)

event("Screen1", "PermissionGranted", [
    if_([(contains(eget("permissionName"), text("BLUETOOTH_CONNECT")), [
        call("Screen1", "AskForPermission", text("android.permission.BLUETOOTH_SCAN")),
    ])]),
], 140)

event("Screen1", "PermissionDenied", [
    alert(text("Bluetooth permission denied. Allow 'Nearby devices' for this app in Android settings.")),
], 100)

event("ConnectToCar", "BeforePicking", [
    if_([
        (not_(prop_get(BT, "Available")), [alert(text("This phone has no Bluetooth"))]),
        (not_(prop_get(BT, "Enabled")), [alert(text("Bluetooth is off - turn it on and try again"))]),
    ], else_=[
        prop_set("ConnectToCar", "Elements", prop_get(BT, "AddressesAndNames")),
        if_([(list_empty(prop_get("ConnectToCar", "Elements")), [
            call("Notifier1", "ShowMessageDialog",
                 text("No paired devices found. Pair the HC-05 in Android Bluetooth settings first "
                      "(PIN 1234 or 0000), then try again."),
                 text("No devices"), text("OK")),
        ])]),
    ]),
], 360)

event("ConnectToCar", "AfterPicking", [
    if_([(not_(is_empty_text(prop_get("ConnectToCar", "Selection"))), [
        prop_set("ConnectToCar", "Enabled", false()),
        if_([(connected_now(), [proc_call("StopCar"), call(BT, "Disconnect")])]),
        if_([(call(BT, "Connect", prop_get("ConnectToCar", "Selection")), [
            gset("connected", true()),
            gset("driveCmd", text("S")),
            gset("steerCmd", text("S")),
            proc_call("SetStatus", text("Connected"), green()),
            send(text("S")),
            proc_call("SendMode"),
        ])], else_=[
            gset("connected", false()),
            proc_call("SetStatus", text("Connection Failed"), red()),
            alert(text("Could not connect. Is the car powered on, and is this the HC-05?")),
        ]),
        prop_set("ConnectToCar", "Enabled", true()),
    ])]),
], 480)

for b, cmd, press, release in (("btnForward", "F", "Drive", "ReleaseDrive"),
                               ("btnBackward", "B", "Drive", "ReleaseDrive"),
                               ("btnLeft", "L", "Steer", "ReleaseSteer"),
                               ("btnRight", "R", "Steer", "ReleaseSteer")):
    event(b, "TouchDown", [proc_call(press, text(cmd))], 80)
    event(b, "TouchUp", [proc_call(release)], 80)

event("btnStop", "Click", [
    proc_call("StopCar"),
    if_([(not_(connected_now()), [alert(text("Not connected"))])]),
], 160)

event("swDayNight", "Changed", [proc_call("SendMode")], 80)

event("btnDisconnect", "Click", [
    proc_call("StopCar"),
    call(BT, "Disconnect"),
    gset("connected", false()),
    proc_call("SetStatus", text("Disconnected"), red()),
], 180)

# If the timer has not run for over a second (app was in the background or the
# screen was blocked), drop any held command so it cannot restart the car.
event("Clock1", "Timer", [
    if_([(num_cmp("GT", minus(call("Clock1", "SystemTime"), gget("lastTick")), num(1000)),
          [proc_call("StopCar")])]),
    gset("lastTick", call("Clock1", "SystemTime")),
    if_([(gget("connected"), [
        if_([(connected_now(), [
            if_([(and_(eq(gget("driveCmd"), text("S")), eq(gget("steerCmd"), text("S"))),
                  [send(text("S"))])],
                else_=[
                    if_([(neq(gget("driveCmd"), text("S")), [send(gget("driveCmd"))])]),
                    if_([(neq(gget("steerCmd"), text("S")), [send(gget("steerCmd"))])]),
                ]),
        ])], else_=[proc_call("ConnectionLost")]),
    ])]),
], 460)

# 515 = not connected, 516 = unable to write, 507 = unable to connect (handled in AfterPicking)
event("Screen1", "ErrorOccurred", [
    if_([
        (or_(num_cmp("EQ", eget("errorNumber"), num(515)), num_cmp("EQ", eget("errorNumber"), num(516))),
         [if_([(gget("connected"), [proc_call("ConnectionLost")])])]),
        (num_cmp("NEQ", eget("errorNumber"), num(507)),
         [alert(join(text("Error "), eget("errorNumber"), text(": "), eget("message")))]),
    ]),
], 260)

bky_text = ('<xml xmlns="https://developers.google.com/blockly/xml">' + "".join(TOP)
            + '<yacodeblocks ya-version="%s" language-version="40"></yacodeblocks></xml>' % form["YaVersion"])

# ---------------------------------------------------------------- project.properties
lines = []
for line in open(os.path.join(SRC, "youngandroidproject", "project.properties"), encoding="utf-8"):
    line = line.rstrip("\r\n")
    if line.startswith("subsetjson="):
        continue
    if line.startswith("main="):
        line = "main=appinventor.%s.%s.Screen1" % (account, NEW_NAME)
    elif line.startswith("name="):
        line = "name=" + NEW_NAME
    elif line.startswith("aname="):
        line = "aname=Arduino RC Car Controller"
    elif line.startswith("color.primary.dark="):
        line = "color.primary.dark=" + NAVY
    elif line.startswith("color.primary="):
        line = "color.primary=" + NAVY
    elif line.startswith("color.accent="):
        line = "color.accent=" + TEAL
    lines.append(line)
props_text = "\n".join(lines) + "\n"

# ---------------------------------------------------------------- package
base = "src/appinventor/%s/%s/" % (account, NEW_NAME)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr(base + "Screen1.bky", bky_text.encode("utf-8"))
    z.writestr(base + "Screen1.scm", scm_text.encode("utf-8"))
    z.writestr("youngandroidproject/project.properties", props_text.encode("utf-8"))
    z.writestr("youngandroidproject/remix_history", b"")
print("wrote", OUT, "| components:", len(TYPES), "| top-level blocks:", len(TOP), "| blocks:", _id[0])
