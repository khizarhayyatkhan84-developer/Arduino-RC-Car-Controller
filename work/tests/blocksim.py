"""A small interpreter for the blocks in Screen1.bky, with mock components.

It executes the real block XML from the .aia, so the app logic can be tested
without a phone. It models App Inventor behaviour as understood from its source
code; it is not App Inventor itself.
"""
import zipfile
import xml.etree.ElementTree as ET

NS = "{https://developers.google.com/blockly/xml}"


class App:
    def __init__(self, aia_path):
        z = zipfile.ZipFile(aia_path)
        bky = [n for n in z.namelist() if n.endswith(".bky")][0]
        root = ET.fromstring(z.read(bky).decode("utf-8"))
        self.globals, self.procs, self.events = {}, {}, {}
        # phone / world state
        self.time = 0                 # ms
        self.bt_available = True
        self.bt_enabled = True
        self.paired = ["00:11:22:33:44:55 HC-05"]
        self.connect_result = True
        self.link_up = False          # socket open
        self.link_dead = False        # remote gone: next write fails
        self.sent = []                # (time, text)
        self.alerts, self.dialogs, self.permission_requests = [], [], []
        self.props = {
            ("swDayNight", "On"): False,
            ("ConnectToCar", "Selection"): "",
            ("ConnectToCar", "Enabled"): True,
        }
        for b in root.findall(NS + "block"):
            t = b.get("type")
            if t == "global_declaration":
                self.globals[self._field(b, "NAME")] = self.ev(self._value(b, "VALUE"), {})
            elif t == "procedures_defnoreturn":
                params = [a.get("name") for a in b.find(NS + "mutation").findall(NS + "arg")]
                self.procs[self._field(b, "NAME")] = (params, self._stmt(b, "STACK"))
            elif t == "component_event":
                m = b.find(NS + "mutation")
                self.events[(m.get("instance_name"), m.get("event_name"))] = self._stmt(b, "DO")
            else:
                raise AssertionError("unexpected top-level block " + t)

    # ---- XML helpers
    @staticmethod
    def _field(b, name):
        for f in b.findall(NS + "field"):
            if f.get("name") == name:
                return f.text or ""
        raise KeyError(name)

    @staticmethod
    def _value(b, name):
        for v in b.findall(NS + "value"):
            if v.get("name") == name:
                return v.find(NS + "block")
        raise KeyError(name)

    @staticmethod
    def _stmt(b, name):
        for s in b.findall(NS + "statement"):
            if s.get("name") == name:
                return s.find(NS + "block")
        return None

    # ---- world
    def fire(self, comp, event, **params):
        body = self.events.get((comp, event))
        if body is not None:
            self.run(body, dict(params))
            return True
        return False

    def error(self, number, message):
        handled = self.fire("Screen1", "ErrorOccurred", component="BluetoothClient1",
                            functionName="", errorNumber=number, message=message)
        assert handled, "unhandled runtime error %s" % number

    def tick(self):
        self.fire("Clock1", "Timer")

    def goto(self, t):
        """Jump to time t with the timer having run normally just before it."""
        self.time = t - 1
        self.tick()
        self.time = t

    def sent_text(self, since=0):
        return "".join(t for (when, t) in self.sent if when >= since)

    def method(self, comp, name, args):
        if comp == "BluetoothClient1":
            if name == "Connect":
                assert args[0] in self.paired, "Connect called with %r" % (args[0],)
                if self.connect_result:
                    self.link_up, self.link_dead = True, False
                    return True
                self.error(507, "Unable to connect")
                return False
            if name == "Disconnect":
                self.link_up = False
                return None
            if name == "SendText":
                if not self.link_up:
                    self.error(515, "Not connected")
                elif self.link_dead:
                    self.link_up = False  # DisconnectOnError = True
                    self.error(516, "Broken pipe")
                else:
                    self.sent.append((self.time, args[0]))
                return None
        if comp == "Notifier1" and name == "ShowAlert":
            self.alerts.append(args[0])
            return None
        if comp == "Notifier1" and name == "ShowMessageDialog":
            self.dialogs.append(tuple(args))
            return None
        if comp == "Screen1" and name == "AskForPermission":
            self.permission_requests.append(args[0])
            return None
        if comp == "Clock1" and name == "SystemTime":
            return self.time
        raise AssertionError("unmocked method %s.%s" % (comp, name))

    def get_prop(self, comp, prop):
        if comp == "BluetoothClient1":
            return {"IsConnected": self.link_up, "Available": self.bt_available,
                    "Enabled": self.bt_enabled, "AddressesAndNames": list(self.paired)}[prop]
        return self.props[(comp, prop)]

    # ---- interpreter
    def run(self, block, env):
        while block is not None:
            self.exec(block, env)
            nxt = block.find(NS + "next")
            block = nxt.find(NS + "block") if nxt is not None else None

    def exec(self, b, env):
        t = b.get("type")
        if t == "controls_if":
            i = 0
            while True:
                try:
                    cond = self._value(b, "IF%d" % i)
                except KeyError:
                    break
                if self.ev(cond, env) is True:
                    self.run(self._stmt(b, "DO%d" % i), env)
                    return
                i += 1
            self.run(self._stmt(b, "ELSE"), env)
        elif t == "lexical_variable_set":
            name = self._field(b, "VAR")
            assert name.startswith("global ")
            self.globals[name[7:]] = self.ev(self._value(b, "VALUE"), env)
        elif t == "component_set_get":
            m = b.find(NS + "mutation")
            assert m.get("set_or_get") == "set"
            self.props[(m.get("instance_name"), m.get("property_name"))] = self.ev(self._value(b, "VALUE"), env)
        elif t == "component_method":
            self._call(b, env)
        elif t == "procedures_callnoreturn":
            name = self._field(b, "PROCNAME")
            params, body = self.procs[name]
            self.run(body, {p: self.ev(self._value(b, "ARG%d" % i), env) for i, p in enumerate(params)})
        else:
            raise AssertionError("unknown statement block " + t)

    def _call(self, b, env):
        m = b.find(NS + "mutation")
        args, i = [], 0
        while True:
            try:
                args.append(self.ev(self._value(b, "ARG%d" % i), env))
            except KeyError:
                break
            i += 1
        return self.method(m.get("instance_name"), m.get("method_name"), args)

    def ev(self, b, env):
        t = b.get("type")
        if t == "text":
            return self._field(b, "TEXT")
        if t == "math_number":
            return int(self._field(b, "NUM"))
        if t in ("logic_boolean", "logic_false"):
            return self._field(b, "BOOL") == "TRUE"
        if t == "logic_negate":
            return not self.ev(self._value(b, "BOOL"), env)
        if t in ("logic_operation", "logic_or"):
            a = self.ev(self._value(b, "A"), env)
            if self._field(b, "OP") == "AND":
                return a and self.ev(self._value(b, "B"), env)
            return a or self.ev(self._value(b, "B"), env)
        if t in ("logic_compare", "math_compare"):
            a, c = self.ev(self._value(b, "A"), env), self.ev(self._value(b, "B"), env)
            return {"EQ": a == c, "NEQ": a != c, "GT": a > c if t == "math_compare" else None}[self._field(b, "OP")]
        if t == "math_subtract":
            return self.ev(self._value(b, "A"), env) - self.ev(self._value(b, "B"), env)
        if t == "text_join":
            n = int(b.find(NS + "mutation").get("items"))
            return "".join(str(self.ev(self._value(b, "ADD%d" % i), env)) for i in range(n))
        if t == "text_isEmpty":
            return self.ev(self._value(b, "VALUE"), env) == ""
        if t == "text_contains":
            assert self._field(b, "OP") == "CONTAINS"
            return self.ev(self._value(b, "PIECE"), env) in self.ev(self._value(b, "TEXT"), env)
        if t == "lists_is_empty":
            return len(self.ev(self._value(b, "LIST"), env)) == 0
        if t == "color_red":
            return "red"
        if t == "color_green":
            return "green"
        if t == "lexical_variable_get":
            name = self._field(b, "VAR")
            return self.globals[name[7:]] if name.startswith("global ") else env[name]
        if t == "component_set_get":
            m = b.find(NS + "mutation")
            assert m.get("set_or_get") == "get"
            return self.get_prop(m.get("instance_name"), m.get("property_name"))
        if t == "component_method":
            return self._call(b, env)
        raise AssertionError("unknown value block " + t)
