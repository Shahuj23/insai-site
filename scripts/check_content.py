#!/usr/bin/env python3
"""Check scripts/content/*.json against the content rules in scripts/content/README.md.

  python3 scripts/check_content.py        # exits 1 if anything needs fixing
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_KEYS = {"python", "curl", "webhook", "path", "url"}
BANNED = [r"—", r"–", r"\bseamless(ly)?\b", r"cutting[- ]edge", r"\bunlock", r"\bempower",
          r"\bSOC ?2\b", r"ISO ?27001", r"\b(HIPAA|PHIPA|PIPEDA|GDPR)[- ]compliant", r"\bcertified by\b",
          r"\bDoxim\b", r"\bNew Bern\b", r"\bChubb\b", r"\bNFL\b", r"\bBCBS\b", r"\bNASCO\b"]
NUMBERS = re.compile(r"\d+(\.\d+)?\s?(%|x\b|X\b|percent)|\b\d{2,}\+|\$\s?\d")
ALLOW = {  # original copy that legitimately contains these words
    r"\bseamless(ly)?\b": ["integrate seamlessly with your team"],
}
REQUIRED = ["slug", "title", "meta_description", "tagline", "h1", "lead"]


def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


def main():
    problems = 0
    for f in sorted(glob.glob(os.path.join(HERE, "content", "*.json"))):
        name = os.path.basename(f)
        try:
            data = json.load(open(f, encoding="utf-8"))
        except Exception as e:
            print(f"{name}: invalid JSON: {e}"); problems += 1; continue
        for k in REQUIRED:
            if not data.get(k):
                print(f"{name}: missing {k}"); problems += 1
        md = data.get("meta_description", "")
        if not 110 <= len(md) <= 170:
            print(f"{name}: meta_description is {len(md)} chars (aim for 140 to 160)")
        for path, text in walk(data):
            leaf = re.split(r"[.\[]", path)[-1].rstrip("]")
            for pat in BANNED:
                for m in re.finditer(pat, text, flags=re.I):
                    if pat in (r"—", r"–") or not any(a in text for a in ALLOW.get(pat, [])):
                        print(f"{name}: {path}: banned '{m.group(0)}'"); problems += 1
            if leaf not in CODE_KEYS and NUMBERS.search(text):
                print(f"{name}: {path}: number claim '{NUMBERS.search(text).group(0)}' in: {text[:90]}"); problems += 1
    print("content check:", "OK" if not problems else f"{problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
