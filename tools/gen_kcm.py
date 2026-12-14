#!/usr/bin/env python3
"""Generate the Android key character map (KCM) overlay for Neo 2.

The single source of truth for the characters is the Neo 2 definition shipped
with xkeyboard-config (symbols/de, section "neo_base").  This script reads it
and writes the KCM overlay app/src/main/res/raw/keyboard_layout_neo2.kcm.

Usage:
    tools/gen_kcm.py [path/to/xkb/symbols/de]
    tools/gen_kcm.py --table [path]     # print the six layers for review

Modifier mapping (physical key -> Android modifier):
    Shift                 -> Shift                      (layer 2)
    Caps Lock, #          -> FUNCTION (meta "fn")       Mod3, layer 3
    <, AltGr              -> ALT_RIGHT (meta "ralt")    Mod4, layer 4
    Shift + Mod3          -> layer 5
    Mod3 + Mod4           -> layer 6
    Shift + Shift         -> Caps Lock on/off
    Mod4 + Mod4,
    Shift + Mod3 + Tab    -> Mod4 lock on/off (implemented as Scroll Lock;
                             Num Lock would also switch a numeric keypad).
                             The Honor MagicPad 4 (MagicOS 10 and 11) never
                             sets a replaced Scroll Lock, only Caps Lock, so
                             there the lock does nothing; on MagicOS 10 a
                             replaced Num Lock failed the same way.

FUNCTION and ALT_RIGHT are momentary modifiers in Android's input reader, so
Mod3 and Mod4 work without an input method of their own.  Navigation keys on
layer 4 and both locks use the KCM "replace" behaviour, which substitutes the
key code inside the input reader, before any input method sees the event.

Mod4 is Alt right rather than SYM: on Android 16 and 17 (MagicOS 10 and 11)
every SYM key press opens the input method picker, in every app tried.  Keys
substituted by "replace" lose the Alt meta state, so the navigation keys of
layer 4 never trigger an Alt shortcut; the characters of layers 4 and 6 keep
it, and an input method or app with Alt shortcuts of its own may claim them.
"""

import re
import subprocess
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "app" / "src" / "main" / "res" / "raw"
DEFAULT_XKB = Path("/usr/share/X11/xkb/symbols/de")

# xkb key name -> (Linux scan code, Android key code assigned to the key).
# Letter keys get the key code of their Neo letter so that Ctrl shortcuts
# follow the Neo layout; the other assignments are the ones of the original
# app and only need to be distinct.
KEYS = {
    "TLDE": (41, "PLUS"),
    "AE01": (2, "1"), "AE02": (3, "2"), "AE03": (4, "3"), "AE04": (5, "4"),
    "AE05": (6, "5"), "AE06": (7, "6"), "AE07": (8, "7"), "AE08": (9, "8"),
    "AE09": (10, "9"), "AE10": (11, "0"), "AE11": (12, "MINUS"),
    "AE12": (13, "GRAVE"),
    "AD01": (16, None), "AD02": (17, None), "AD03": (18, None),
    "AD04": (19, None), "AD05": (20, None), "AD06": (21, None),
    "AD07": (22, None), "AD08": (23, None), "AD09": (24, None),
    "AD10": (25, None), "AD11": (26, "LEFT_BRACKET"),
    "AD12": (27, "RIGHT_BRACKET"),
    "AC01": (30, None), "AC02": (31, None), "AC03": (32, None),
    "AC04": (33, None), "AC05": (34, None), "AC06": (35, None),
    "AC07": (36, None), "AC08": (37, None), "AC09": (38, None),
    "AC10": (39, None), "AC11": (40, None),
    "AB01": (44, "EQUALS"), "AB02": (45, "SEMICOLON"),
    "AB03": (46, "APOSTROPHE"), "AB04": (47, None), "AB05": (48, None),
    "AB06": (49, None), "AB07": (50, None), "AB08": (51, "COMMA"),
    "AB09": (52, "PERIOD"), "AB10": (53, None),
}

SCAN_CAPS, SCAN_BKSL, SCAN_LSGT, SCAN_RALT = 58, 43, 86, 100

# xkb level index (0-based) for Neo layers 1..6.  xkb orders them
# 1, 2, 3, 5, 4, pseudo, 6, unused.
LAYER_TO_LEVEL = {1: 0, 2: 1, 3: 2, 4: 4, 5: 3, 6: 6}

NAMED = {
    "space": " ", "ampersand": "&", "apostrophe": "'", "asciicircum": "^",
    "asciitilde": "~", "asterisk": "*", "at": "@", "backslash": "\\",
    "bar": "|", "braceleft": "{", "braceright": "}", "bracketleft": "[",
    "bracketright": "]", "colon": ":", "comma": ",", "equal": "=",
    "exclam": "!", "grave": "`", "greater": ">", "less": "<", "minus": "-",
    "numbersign": "#", "parenleft": "(", "parenright": ")", "percent": "%",
    "period": ".", "plus": "+", "question": "?", "quotedbl": '"',
    "semicolon": ";", "slash": "/", "underscore": "_", "dollar": "$",
    "cent": "\u00a2", "currency": "\u00a4", "degree": "\u00b0",
    "doublelowquotemark": "\u201e", "elementof": "\u2208",
    "ellipsis": "\u2026", "emdash": "\u2014", "emptyset": "\u2205",
    "endash": "\u2013", "enfilledcircbullet": "\u2022",
    "EuroSign": "\u20ac", "exclamdown": "\u00a1", "femalesymbol": "\u2640",
    "guillemotleft": "\u00ab", "guillemotright": "\u00bb",
    "hyphen": "\u00ad", "ifonlyif": "\u21d4", "includedin": "\u2282",
    "integral": "\u222b", "intersection": "\u2229", "jot": "\u2218",
    "leftdoublequotemark": "\u201c", "leftsinglequotemark": "\u2018",
    "logicaland": "\u2227", "logicalor": "\u2228", "malesymbol": "\u2642",
    "masculine": "\u00ba", "multiply": "\u00d7", "nabla": "\u2207",
    "nobreakspace": "\u00a0", "notsign": "\u00ac", "numerosign": "\u2116",
    "onesubscript": "\u2081", "onesuperior": "\u00b9",
    "ordfeminine": "\u00aa", "partialderivative": "\u2202",
    "periodcentered": "\u00b7", "questiondown": "\u00bf",
    "radical": "\u221a", "rightarrow": "\u2192",
    "rightdoublequotemark": "\u201d", "rightsinglequotemark": "\u2019",
    "section": "\u00a7", "singlelowquotemark": "\u201a",
    "ssharp": "\u00df", "sterling": "\u00a3", "threesubscript": "\u2083",
    "threesuperior": "\u00b3", "twosubscript": "\u2082",
    "twosuperior": "\u00b2", "union": "\u222a", "variation": "\u221d",
    "yen": "\u00a5", "zerosubscript": "\u2080",
    "adiaeresis": "\u00e4", "Adiaeresis": "\u00c4",
    "odiaeresis": "\u00f6", "Odiaeresis": "\u00d6",
    "udiaeresis": "\u00fc", "Udiaeresis": "\u00dc",
    "KP_0": "0", "KP_1": "1", "KP_2": "2", "KP_3": "3", "KP_4": "4",
    "KP_5": "5", "KP_6": "6", "KP_7": "7", "KP_8": "8", "KP_9": "9",
    "KP_Add": "+", "KP_Subtract": "-", "KP_Multiply": "*",
    "KP_Divide": "/", "KP_Separator": ",", "KP_Decimal": ".",
}

# Dead keys become combining characters; Android's KeyCharacterMap turns the
# combining characters it knows into dead keys (KeyCharacterMap.addCombining).
DEAD = {
    "dead_grave": "\u0300", "dead_acute": "\u0301",
    "dead_circumflex": "\u0302", "dead_tilde": "\u0303",
    "dead_macron": "\u0304", "dead_breve": "\u0306",
    "dead_abovedot": "\u0307", "dead_diaeresis": "\u0308",
    "dead_abovering": "\u030a", "dead_doubleacute": "\u030b",
    "dead_caron": "\u030c", "dead_psili": "\u0313", "dead_dasia": "\u0314",
    "dead_belowdot": "\u0323", "dead_cedilla": "\u0327",
    "dead_stroke": "\u0335",
}

# Spacing forms of the dead keys, used for the key label only.
DEAD_LABEL = {
    "\u0300": "`", "\u0301": "\u00b4", "\u0302": "^",
}

# Keysyms that are actions, not characters: Android key code for "replace".
ACTIONS = {
    "Prior": "PAGE_UP", "Next": "PAGE_DOWN", "BackSpace": "DEL",
    "Delete": "FORWARD_DEL", "Up": "DPAD_UP", "Down": "DPAD_DOWN",
    "Left": "DPAD_LEFT", "Right": "DPAD_RIGHT", "Home": "MOVE_HOME",
    "End": "MOVE_END", "Escape": "ESCAPE", "Tab": "TAB", "Insert": "INSERT",
    "Return": "ENTER",
}

# Keysyms without an Android counterpart.
UNSUPPORTED = {"NoSymbol", "Undo", "Redo", "Pointer_EnableKeys",
               "ISO_Left_Tab", "Multi_key", "ISO_Level5_Lock"}

GREEK_FIX = {"LAMBDA": "LAMDA"}  # Unicode spells it LAMDA


def keysym_to_char(sym):
    """Return the character for a keysym, or None if it is not a character."""
    if len(sym) == 1:
        return sym
    if re.fullmatch(r"U[0-9A-Fa-f]{4,5}", sym):
        return chr(int(sym[1:], 16))
    if sym in NAMED:
        return NAMED[sym]
    if sym in DEAD:
        return DEAD[sym]
    if sym.startswith("Greek_"):
        name = sym[len("Greek_"):]
        if name == "finalsmallsigma":
            return unicodedata.lookup("GREEK SMALL LETTER FINAL SIGMA")
        case = "CAPITAL" if name.isupper() else "SMALL"
        letter = GREEK_FIX.get(name.upper(), name.upper())
        return unicodedata.lookup(f"GREEK {case} LETTER {letter}")
    return None


def parse_xkb(path):
    """Return {key name: (levels, alphabetic)} for section neo_base."""
    text = Path(path).read_text(encoding="utf-8")
    start = text.index('xkb_symbols "neo_base"')
    end = text.index("// Keypad-keys", start)
    keys = {}
    alphabetic = False
    for line in text[start:end].splitlines():
        line = line.split("//")[0]
        m = re.search(r'key\.type\[Group1\]\s*=\s*"([^"]+)"', line)
        if m:
            alphabetic = "ALPHABETIC" in m.group(1)
            continue
        m = re.search(r"key\s*<(\w+)>\s*\{\s*\[([^\]]*)\]", line)
        if m:
            levels = [s.strip() for s in m.group(2).split(",")]
            keys[m.group(1)] = (levels, alphabetic)
    return keys


def resolve(sym):
    """Classify a keysym as ('char', c), ('replace', keycode) or ('none',)."""
    if sym in UNSUPPORTED:
        return ("none",)
    if sym in ACTIONS:
        return ("replace", ACTIONS[sym])
    ch = keysym_to_char(sym)
    if ch is None:
        sys.exit(f"unknown keysym {sym!r}")
    return ("char", ch)


def literal(entry):
    kind = entry[0]
    if kind == "none":
        return "none"
    if kind == "replace":
        return f"replace {entry[1]}"
    ch = entry[1]
    if ch.isascii() and ch.isalnum():
        return f"'{ch}'"
    return f"'\\u{ord(ch):04X}'"


def comment(entry):
    if entry[0] != "char":
        return ""
    ch = entry[1]
    if unicodedata.combining(ch):
        return f"  # dead {unicodedata.name(ch).lower().replace('combining ', '')}"
    if ch.isascii() and ch.isalnum():
        return ""
    if unicodedata.category(ch) in ("Zs", "Cf"):
        return f"  # {unicodedata.name(ch).lower()}"
    return f"  # {ch}"


def android_keycode(name, levels):
    scan, code = KEYS[name]
    if code is None:
        first = levels[0]
        if not (len(first) == 1 and first.isalpha()):
            sys.exit(f"{name}: no key code and no letter on layer 1")
        code = first.upper()
    return scan, code


def layers_of(levels):
    return {n: resolve(levels[i]) if i < len(levels) else ("none",)
            for n, i in LAYER_TO_LEVEL.items()}


COLUMN = 32


def block(code, rows):
    body = "\n".join(f"    {(p + ':').ljust(COLUMN)}{v}{c}" for p, v, c in rows)
    return f"key {code} {{\n{body}\n}}\n"


def key_block(code, layers, alphabetic, m4, label, extra=()):
    """Behaviours in increasing precedence; the last applicable one wins."""
    rows = [("label", literal(("char", label)), "")]
    rows += list(extra)
    def add(props, entry):
        rows.append((props, literal(entry), comment(entry)))
    add("base", layers[1])
    add("shift", layers[2])
    if alphabetic:
        add("capslock", layers[2])
        add("shift+capslock", layers[1])
    add("fn", layers[3])
    add(f"{m4}, scrolllock", layers[4])
    add("shift+fn", layers[5])
    add(f"fn+{m4}, fn+scrolllock", layers[6])
    # Mod4 lock active: Mod4 returns to layers 1/2, Mod3 gives layer 3.
    add(f"scrolllock+{m4}", layers[1])
    add(f"shift+scrolllock+{m4}", layers[2])
    add(f"fn+scrolllock+{m4}", layers[3])
    return block(code, rows)


def label_for(layers):
    entry = layers[2] if layers[1][0] == "char" and layers[1][1].isalpha() else layers[1]
    if entry[0] != "char":
        return " "
    ch = entry[1]
    return DEAD_LABEL.get(ch, ch) if unicodedata.combining(ch) else ch


def xkb_version():
    try:
        return subprocess.run(["dpkg-query", "-W", "-f=${Version}", "xkb-data"],
                              capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def generate(keys):
    m4 = "ralt"
    out = [
        "type OVERLAY",
        "",
        "# Neo 2 for physical keyboards with German (ISO) key arrangement.",
        "#",
        "# GENERATED by tools/gen_kcm.py from xkeyboard-config symbols/de,",
        f"# section neo_base (xkb-data {xkb_version()}). Do not edit by hand.",
        "",
        "### Scan code -> key code",
        "",
    ]
    blocks = []
    seen_codes = {}
    for name, (scan, _) in KEYS.items():
        levels, alphabetic = keys[name]
        scan, code = android_keycode(name, levels)
        if code in seen_codes:
            sys.exit(f"key code {code} used by {seen_codes[code]} and {name}")
        seen_codes[code] = name
        out.append(f"map key {scan:<4}{code:<14}# {name}")
        layers = layers_of(levels)
        blocks.append(key_block(code, layers, alphabetic, m4, label_for(layers)))
    out += [
        "",
        "# Mod3: Caps Lock and # (momentary FUNCTION modifier)",
        f"map key {SCAN_CAPS:<4}FUNCTION",
        f"map key {SCAN_BKSL:<4}FUNCTION",
        "",
        "# Mod4: < and AltGr (momentary Alt right modifier)",
        f"map key {SCAN_LSGT:<4}ALT_RIGHT",
        f"map key {SCAN_RALT:<4}ALT_RIGHT",
        "",
        "### Locks",
        "",
        "# Shift + Shift toggles Caps Lock (affects letters only).",
        block("SHIFT_LEFT", [("rshift", "replace CAPS_LOCK", "")]),
        block("SHIFT_RIGHT", [("lshift", "replace CAPS_LOCK", "")]),
        "# Mod4 + Mod4 toggles the Mod4 lock (Scroll Lock).",
        block("ALT_RIGHT", [(m4, "replace SCROLL_LOCK", "")]),
        "# Tab: Shift + Mod3 + Tab toggles the Mod4 lock; Mod3 + Tab would be",
        "# Compose, which Android does not have.",
        block("TAB", [("label", "'\\t'", ""), ("base", "'\\t'", ""),
                      ("fn", "none", ""),
                      ("shift+fn", "replace SCROLL_LOCK", "")]),
        "### Keys",
        "",
    ]
    out += blocks
    space = {1: ("char", " "), 2: ("char", " "), 3: ("char", " "),
             4: ("char", "0"), 5: ("char", " "), 6: ("char", " ")}
    # Keep the Search and language-switch fallbacks of Generic.kcm.
    generic = [("alt, meta", "fallback SEARCH", ""),
               ("ctrl", "fallback LANGUAGE_SWITCH", "")]
    out.append(key_block("SPACE", space, False, m4, " ", extra=generic))
    return "\n".join(out)


def print_table(keys):
    for name in KEYS:
        levels, alphabetic = keys[name]
        layers = layers_of(levels)
        cells = []
        for n in range(1, 7):
            e = layers[n]
            cells.append(e[1] if e[0] == "char" else ("·" if e[0] == "none" else e[1]))
        print(f"{name}  " + "  ".join(f"{c:>10}" for c in cells))


def main(argv):
    table = "--table" in argv
    args = [a for a in argv if a != "--table"]
    path = Path(args[0]) if args else DEFAULT_XKB
    keys = parse_xkb(path)
    missing = [k for k in KEYS if k not in keys]
    if missing:
        sys.exit(f"keys missing in {path}: {missing}")
    if table:
        print_table(keys)
        return
    target = RAW / "keyboard_layout_neo2.kcm"
    target.write_text(generate(keys) + "\n", encoding="utf-8")
    print(f"wrote {target}")


if __name__ == "__main__":
    main(sys.argv[1:])
