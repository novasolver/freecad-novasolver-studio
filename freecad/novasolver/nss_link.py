# SPDX-License-Identifier: GPL-3.0-or-later
"""Connect to an already running local Studio instance only on user request."""
import hashlib
import json
import os
import re
import shutil
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CASE_ID = re.compile(r"c_\d{8}_\d{6}_[0-9a-f]{4}")



class StudioNotRunning(RuntimeError):
    pass


def data_dir():
    """Where Studio writes running.json while it runs (same rule as Studio's osdirs.py)."""
    if os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "NovaSolverStudio"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "NovaSolverStudio"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "NovaSolverStudio"


def running_port():
    try:
        port = int(json.loads((data_dir() / "running.json").read_text(encoding="utf-8"))["port"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not 1024 <= port <= 65535:
        return None
    try:                                    # a Studio that crashed leaves running.json behind: is anyone there?
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
    except OSError:
        return None
    return port


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Studio API routes do not require redirects. Never follow one with a CAD upload or download.
        raise urllib.error.HTTPError(req.full_url, code, "Studio redirects are disabled", headers, fp)


def _request(port, path, data=None, method="GET", timeout=60):
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("unexpected Studio port")
    if (not isinstance(path, str) or not path.startswith("/") or path.startswith("//")
            or any(ord(c) < 32 or ord(c) == 127 for c in path)):
        raise ValueError("expected a local Studio API path")
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method,
                                 headers={"Content-Type": "application/octet-stream"} if data is not None else {})
    # Ignore system/environment proxies as well as any process-global urllib opener supplied by the CAD host.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirects())
    return opener.open(req, timeout=timeout)


def _json(port, path, **kw):
    with _request(port, path, **kw) as r:
        return json.loads(r.read().decode("utf-8"))


def post_import(port, path, physics, lang):
    q = urllib.parse.urlencode({"physics": physics, "filename": Path(path).name, "units": "mm", "lang": lang})
    cid = _json(port, f"/api/import?{q}", data=Path(path).read_bytes(), method="POST", timeout=600)["case"]["case_id"]
    if not CASE_ID.fullmatch(cid):
        raise ValueError("unexpected case id")
    return cid


def send(path, physics="structural", lang="en"):
    return post_import(need_port(), path, physics, lang)


def need_port():
    port = running_port()
    if port is None:
        raise StudioNotRunning("Start NovaSolver Studio first.")
    env = _json(port, "/api/env", timeout=10)
    if not isinstance(env.get("engines"), list) or not env.get("studio_version"):
        raise StudioNotRunning("Unexpected response from the local Studio service.")
    return port


def list_cases(port):
    return _json(port, "/api/cases")["cases"]


def find_cases(port, digest=None, filename=None, case_id=None):
    """Never select a different model just because the filenames match."""
    cases = list_cases(port)
    if case_id:
        return [c for c in cases if c["case_id"] == case_id and
                (not digest or digest == c.get("source_sha256"))]
    if digest:
        return [c for c in cases if digest == c.get("source_sha256")]
    return []


def genesis(port, case_id, lang="en"):
    """The latest Genesis result of a case, or None when it has none."""
    if not CASE_ID.fullmatch(case_id):
        raise ValueError("unexpected case id")
    try:
        return _json(port, f"/api/cases/{case_id}/genesis?lang={lang}")
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):
            return None
        raise


def pick_file(result):
    """(kind, url): the STEP of an extruded part (flat faces, millimetres), else the smoothed STL (metres)."""
    from urllib.parse import urlsplit
    case_id = result.get("case_id", "")
    if not isinstance(case_id, str) or not CASE_ID.fullmatch(case_id):
        raise ValueError("unexpected case id")
    files = result.get("files") or {}
    for kind in ("step", "stl_smooth", "stl"):
        url = files.get(kind)
        if url:
            if not isinstance(url, str):
                raise ValueError("unexpected file link")
            parsed = urlsplit(url)
            filename = "part.step" if kind == "step" else "part.stl"
            if not url.startswith("/api/") or parsed.scheme or parsed.netloc or parsed.fragment or parsed.path != f"/api/cases/{case_id}/genesis/{filename}":
                raise ValueError("unexpected file link")
            return kind, url
    raise ValueError("the result has no file")


def download(port, url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with _request(port, url, timeout=300) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f)
    with tmp.open("rb") as stream:
        head = stream.read(16)
    if head.lstrip().startswith(b"<"):       # an older Studio without this route answers with its app page
        tmp.unlink()
        raise RuntimeError("Studio did not send the file; update NovaSolver Studio")
    os.replace(tmp, dest)
    return dest
