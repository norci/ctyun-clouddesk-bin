#!/usr/bin/env python3
"""Rewrite PKGBUILD + .SRCINFO for a new upstream .deb version.

Preserves everything else, so the diff stays reviewable.
Fields updated (both files): pkgver, pkgrel (reset to 1), the download id in
the first source URL, the first sha256sum, and the version suffix of the
`provides` line when it is a literal version (.SRCINFO).

Exit codes: 0 = changed (or would change with --dry), 3 = nothing to change.
With --dry no files are written; a unified diff goes to stdout.
"""
import argparse
import difflib
import re
import sys
from pathlib import Path

DEB_ID_RE = re.compile(r"(download/)([0-9a-f]{16,})")
HEX64 = r"[0-9a-f]{64}"


def _id_from(url: str) -> str:
    m = DEB_ID_RE.search(url)
    if not m:
        sys.exit(f"url does not look like a ctyun download link: {url}")
    return m.group(2)


def patch(lines, *, version: str, pkgrel: str, url: str, sha: str) -> list[str]:
    out, src_seen, sha_seen = [], False, False
    url_id = _id_from(url)
    for line in lines:
        stripped = line.lstrip()
        stripped_key = re.split(r"[\s(=]", stripped, maxsplit=1)[0] if stripped else ""

        if stripped_key == "pkgver":
            sep = line[: len(line) - len(stripped)] + "pkgver"
            line = re.sub(r"(pkgver[=\s]*).*", r"\g<1>" + version, line.rstrip("\n")) + "\n"
        elif stripped_key == "pkgrel":
            line = re.sub(r"(pkgrel[=\s]*).*", r"\g<1>" + pkgrel, line.rstrip("\n")) + "\n"
        elif stripped_key == "provides":
            line = re.sub(r"(-bin=)\d[\d.]*", r"\g<1>" + version, line)
        elif stripped_key == "source" and not src_seen:
            src_seen = True
            new = DEB_ID_RE.sub(lambda m: m.group(1) + url_id, line)
            new = re.sub(r"ctyun-clouddesk-bin-[0-9][\d.]*\.deb",
                         f"ctyun-clouddesk-bin-{version}.deb", new)
            line = new
        elif stripped_key.startswith("sha256sums") and not sha_seen:
            sha_seen = True
            line = re.sub(HEX64, sha, line, count=1)
        out.append(line)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--pkgrel", default="1")
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    if not re.fullmatch(r"[0-9a-f]{64}", args.sha256):
        sys.exit("--sha256 must be 64 lowercase hex chars")

    root = Path(__file__).resolve().parent.parent
    any_change = False
    for name in ("PKGBUILD", ".SRCINFO"):
        path = root / name
        old_lines = path.read_text().splitlines(keepends=True)
        new_lines = patch(old_lines, version=args.version, pkgrel=args.pkgrel,
                          url=args.url, sha=args.sha256)
        if new_lines == old_lines:
            continue
        any_change = True
        if args.dry:
            sys.stdout.writelines(difflib.unified_diff(
                old_lines, new_lines, fromfile=name, tofile=name))
        else:
            path.write_text("".join(new_lines))
            print(f"updated {name}")
    if not any_change:
        print("already up to date")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
