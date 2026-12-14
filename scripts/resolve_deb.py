#!/usr/bin/env python3
"""Resolve the newest x86_64 Linux client .deb URL from the ctyun desktop portal.

The download page (https://desk.ctyun.cn/html/download/index.html) is a Vue SPA;
the actual list endpoint it calls is
    POST https://desk.ctyun.cn/desktop/software/clientsoftware/getDownloadList
    {"code": ["<code>", ...]}
Entries carry `downloadVersionId`, `name`, `versionCode`, `publishDate`, ...
and the download URL is `/desktop/software/clientsoftware/download/<id>`.

Usage: resolve_deb.py [CODE ...]   (default: linux_x86_tob_client_ark)
Prints the download URL on stdout; metadata goes to stderr.
"""
import json
import sys
import urllib.request

API = "https://desk.ctyun.cn/desktop/software/clientsoftware/getDownloadList"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def main() -> int:
    codes = sys.argv[1:] or ["linux_x86_tob_client_ark"]
    body = json.dumps({"code": codes}).encode()
    req = urllib.request.Request(
        API,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    if data.get("code") != 0:
        sys.exit(f"getDownloadList failed: {data}")
    rows = [d for d in data.get("data", []) if d.get("downloadVersionId")]
    if not rows:
        sys.exit("getDownloadList returned no downloadable entries")
    rows.sort(key=lambda d: (str(d.get("publishDate") or ""), int(d.get("versionCode") or 0)), reverse=True)
    row = rows[0]
    vid = row["downloadVersionId"]
    print(f"https://desk.ctyun.cn/desktop/software/clientsoftware/download/{vid}")
    print(
        f"name={row.get('name')} versionCode={row.get('versionCode')} "
        f"publishDate={row.get('publishDate')} size={row.get('size')}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
