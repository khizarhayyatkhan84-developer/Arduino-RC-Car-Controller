"""Static validation of the built .aia. Usage: python -I validate_aia.py <aia>"""
import json, sys, zipfile
import xml.etree.ElementTree as ET
z = zipfile.ZipFile(sys.argv[1])
assert z.testzip() is None
names = z.namelist()
print("entries:", names)
scm = [n for n in names if n.endswith(".scm")][0]
bky = [n for n in names if n.endswith(".bky")][0]
props = z.read("youngandroidproject/project.properties").decode("utf-8")
print(props)
proj = [l for l in props.splitlines() if l.startswith("name=")][0][5:]
main = [l for l in props.splitlines() if l.startswith("main=")][0][5:]
assert scm == "src/" + main.replace(".", "/") + ".scm", (scm, main)
assert main.split(".")[-2] == proj
s = z.read(scm).decode("utf-8")
assert s.startswith("#|\n$JSON\n") and s.endswith("\n|#")
form = json.loads(s[9:-3])
comps, uuids = {}, []
def walk(c, depth=0, parent=None):
    name = c["$Name"]
    assert name not in comps, "duplicate " + name
    comps[name] = c["$Type"]; uuids.append(c["Uuid"])
    extra = {k: v for k, v in c.items() if not k.startswith("$") and k != "Uuid"}
    print("  " * depth + "%s (%s v%s) %s" % (name, c["$Type"], c["$Version"], extra))
    for ch in c.get("$Components", []):
        walk(ch, depth + 1, name)
walk(form["Properties"])
assert len(set(uuids)) == len(uuids), "duplicate Uuid"
comps["Screen1"] = "Form"
root = ET.fromstring(z.read(bky).decode("utf-8"))
ns = "{https://developers.google.com/blockly/xml}"
blocks = list(root.iter(ns + "block"))
ids = [b.get("id") for b in blocks]
assert len(ids) == len(set(ids)), "duplicate block id"
procs, calls, globs, used_globs, events, sent = {}, [], set(), set(), [], []
def fld(b, n):
    for f in b.findall(ns + "field"):
        if f.get("name") == n: return f.text
for b in blocks:
    t = b.get("type"); m = b.find(ns + "mutation")
    if t.startswith("component_"):
        inst = m.get("instance_name")
        assert inst in comps, "unknown component " + str(inst)
        assert comps[inst] == m.get("component_type"), (inst, m.get("component_type"))
        assert fld(b, "COMPONENT_SELECTOR") == inst
        if t == "component_event": events.append(inst + "." + m.get("event_name"))
        if t == "component_set_get": assert fld(b, "PROP") == m.get("property_name")
    elif t == "procedures_defnoreturn":
        procs[fld(b, "NAME")] = [a.get("name") for a in m.findall(ns + "arg")]
    elif t == "procedures_callnoreturn":
        calls.append((m.get("name"), [a.get("name") for a in m.findall(ns + "arg")],
                      len([v for v in b.findall(ns + "value")])))
    elif t == "global_declaration":
        globs.add(fld(b, "NAME"))
    elif t in ("lexical_variable_get", "lexical_variable_set"):
        v = fld(b, "VAR")
        if v.startswith("global "): used_globs.add(v[7:])
    elif t == "controls_if":
        n_if = len([v for v in b.findall(ns + "value")])
        want = 1 + int(m.get("elseif", 0)) if m is not None else 1
        assert n_if == want, "if arity"
    elif t == "text":
        if fld(b, "TEXT") in list("FBLRSND"): sent.append(fld(b, "TEXT"))
for name, args, nvals in calls:
    assert name in procs and procs[name] == args and nvals == len(args), name
assert used_globs <= globs, used_globs - globs
assert len(events) == len(set(events)), "duplicate event handler"
tops = [b for b in root if b.tag == ns + "block"]
assert all(b.get("x") and b.get("y") for b in tops)
yc = root.find(ns + "yacodeblocks")
print("blocks:", len(blocks), "top-level:", len(tops), "ya-version", yc.get("ya-version"), "language-version", yc.get("language-version"))
print("procedures:", procs)
print("globals:", sorted(globs))
print("events:", sorted(events))
print("command letters in blocks:", sorted(set(sent)))
print("block types:", sorted({b.get("type") for b in blocks}))
print("ALL STATIC CHECKS PASSED")
