import re, sys
raw = open(sys.argv[1], "rb").read().decode("latin-1")
out, i, n, stack, skip, uc = [], 0, len(raw), [], 0, 1
pending = bytearray()
def flush():
    global pending
    if pending:
        try: out.append(pending.decode("cp932"))
        except Exception: out.append(pending.decode("latin-1"))
        pending = bytearray()
SKIP = {"fonttbl","colortbl","stylesheet","info","expandedcolortable","listtable","listoverridetable","pict"}
while i < n:
    c = raw[i]
    if c == "{":
        stack.append(skip); i += 1
        if raw[i:i+2] == "\\*": skip = max(skip, 1)
        continue
    if c == "}":
        flush(); skip = stack.pop() if stack else 0; i += 1; continue
    if c == "\\":
        m = re.match(r"\\([a-zA-Z]+)(-?\d+)? ?", raw[i:])
        if m:
            w, arg = m.group(1), m.group(2); i += m.end()
            if w in SKIP: skip = 1
            elif w == "u" and not skip:
                flush(); v = int(arg); v = v + 65536 if v < 0 else v; out.append(chr(v))
                if raw[i:i+1] == "?": i += uc
            elif w == "uc": uc = int(arg)
            elif w in ("par","line") and not skip: flush(); out.append("\n")
            elif w == "tab" and not skip: flush(); out.append("\t")
            continue
        m = re.match(r"\\'([0-9a-fA-F]{2})", raw[i:])
        if m:
            if not skip: pending.append(int(m.group(1), 16))
            i += 4; continue
        flush()
        if i + 1 < n and raw[i+1] in "\\{}" and not skip: out.append(raw[i+1])
        i += 2; continue
    if not skip and c not in "\r\n": flush(); out.append(c)
    i += 1
flush()
text = "".join(out)
text = text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")   # join surrogate pairs (emoji etc.)
text = re.sub(r"\n{3,}", "\n\n", text).strip()
open(sys.argv[2], "w", encoding="utf-8").write(text)
print(len(text), "characters,", text.count("\n") + 1, "lines")
