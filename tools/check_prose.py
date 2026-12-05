#!/usr/bin/env python3
"""Check project text for British spellings and filler phrases.

    python3 tools/check_prose.py            # check the whole repository
    python3 tools/check_prose.py FILE ...   # check only these files

The project writes in US English, in plain words (see CONTRIBUTING.md,
"Writing style"). This catches the common slips; it can't judge tone, so
reviewers still read for that. URLs are ignored. To keep a line on purpose,
for example a product name or a quote, add the marker "prose-ok" to it.
Exits 1 if anything is found.
"""

import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUFFIXES = {".md", ".yaml", ".yml", ".py", ".xacro", ".msg", ".html", ".txt", ".cs", ".c", ".cpp", ".h"}
SKIP_DIRS = {".git", "build", "install", "log", "Library", "Temp", "node_modules"}
SKIP_FILES = {"tools/check_prose.py"}   # holds the word lists below

# British spelling -> US spelling. Patterns match whole words, any case.
SPELLING = {
    r"colour(s|ed|ing)?": "color",
    r"favour(s|ed|ing|ite|able)?": "favor",
    r"behaviour(s|al)?": "behavior",
    r"honour(s|ed)?": "honor",
    r"armour(ed)?": "armor",
    r"centre(s|d)?": "center",
    r"metres?": "meter",
    r"millimetres?": "millimeter",
    r"centimetres?": "centimeter",
    r"kilometres?": "kilometer",
    r"litres?": "liter",
    r"fibres?": "fiber",
    r"calibre": "caliber",
    r"grey(s|ed)?": "gray",
    r"tyres?": "tire",
    r"aluminium": "aluminum",
    r"licence(s)?": "license",
    r"defence": "defense",
    r"catalogue(s|d)?": "catalog",
    r"analogue": "analog",
    r"dialogue(s)?": "dialog (UI) or dialogue (speech)",
    r"programme(s)?": "program",
    r"artefacts?": "artifact",
    r"judgement": "judgment",
    r"whilst": "while",
    r"amongst": "among",
    r"(model|label|travel|cancel|signal|level|fuel|channel|tunnel)l(ed|ing|er|ers)": "single l (modeled, labeling...)",
    r"analys(e|ed|es|ing)": "analyze",
    r"paralys(e|ed|es|ing)": "paralyze",
}
# Stems whose -ise form is British; everything else (raise, noise, precise...) is left alone.
ISE_STEMS = (
    "organ", "random", "quant", "optim", "minim", "maxim", "recogn", "normal", "serial", "visual",
    "real", "util", "initial", "custom", "priorit", "summar", "standard", "author", "character",
    "parameter", "categor", "special", "stabil", "synchron", "harmon", "capital", "emphas",
    "token", "sanit", "general", "central", "local", "linear", "discret", "vector", "memor",
    "apolog", "final", "modular", "digit", "virtual", "material", "industrial", "commercial",
)

# Filler and hype that make text read as machine-written. Use the plain word instead.
PHRASES = {
    r"utili[sz](e|es|ed|ing|ation)": "use",
    r"leverag(e|es|ed|ing)": "use",
    r"seamless(ly)?": "say what actually happens",
    r"delv(e|es|ing)": "look at, cover",
    r"cutting[- ]edge": "new, or name it",
    r"state[- ]of[- ]the[- ]art": "name what it is",
    r"game[- ]chang(er|ing)": "say what changes",
    r"in order to": "to",
    r"it'?s worth noting( that)?": "drop it",
    r"it is worth noting( that)?": "drop it",
    r"needless to say": "drop it",
    r"plays? a (crucial|key|vital|pivotal) role": "say what it does",
    r"a testament to": "shows",
    r"(unlock|unleash|harness)(es|ed|ing)? the (full )?(power|potential)": "say what it enables",
    r"robust and scalable": "say how",
    r"in today'?s (fast[- ]paced )?world": "drop it",
}

URL = re.compile(r"https?://\S+|\]\([^)]*\)")


def compile_rules():
    rules = []
    for pattern, fix in SPELLING.items():
        rules.append((re.compile(rf"\b{pattern}\b", re.IGNORECASE), f"US spelling: {fix}", None))
    ise = re.compile(r"\b(\w+?)is(e|ed|es|ing|ation|ations|er|ers)\b", re.IGNORECASE)
    rules.append((ise, "US spelling: -ize", ISE_STEMS))
    for pattern, fix in PHRASES.items():
        rules.append((re.compile(rf"\b{pattern}\b", re.IGNORECASE), f"plain words: {fix}", None))
    return rules


def candidates():
    """Every file in the repository, or under ROOT if git can't list them.

    git leaves out what .gitignore lists, such as the ROS-TCP-Endpoint clone
    that the owner runbook puts in ros2_ws/src. That isn't our text to check.
    """
    try:
        listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                cwd=ROOT, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return ROOT.rglob("*")
    return (ROOT / name for name in listed.decode("utf-8").split("\0") if name)


def files(args):
    if args:
        return [pathlib.Path(a).resolve() for a in args]
    found = []
    for path in candidates():
        rel = path.relative_to(ROOT)
        if path.is_file() and path.suffix in SUFFIXES and not (set(rel.parts) & SKIP_DIRS) \
                and rel.as_posix() not in SKIP_FILES:
            found.append(path)
    return sorted(found)


def check(path, rules):
    problems = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (UnicodeDecodeError, OSError):
        return problems
    for number, line in enumerate(lines, 1):
        if "prose-ok" in line:
            continue
        text = URL.sub(" ", line)
        for regex, message, stems in rules:
            for match in regex.finditer(text):
                if stems is not None and match.group(1).lower() not in stems:
                    continue
                problems.append((number, match.group(0), message))
    return problems


def main(argv):
    rules = compile_rules()
    total = 0
    for path in files(argv):
        rel = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        if rel.as_posix() in SKIP_FILES:
            continue
        for number, word, message in check(path, rules):
            print(f"{rel}:{number}: '{word}' -> {message}")
            total += 1
    if total:
        print(f"\n{total} issue(s). See CONTRIBUTING.md, \"Writing style\".")
        return 1
    print("prose check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
