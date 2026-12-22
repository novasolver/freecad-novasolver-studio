# SPDX-License-Identifier: GPL-3.0-or-later
import io
import ipaddress
import tempfile
import unittest
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from freecad.novasolver import nss_link as link


class ReviewTests(unittest.TestCase):
    def test_manifest(self):
        root = Path(__file__).resolve().parents[1]
        doc = ET.parse(root / "package.xml")
        self.assertTrue((root / doc.findtext("{*}icon")).is_file())
        wb = doc.find("{*}content/{*}workbench")
        self.assertIsNone(wb.find("{*}icon"))
        self.assertEqual(wb.findtext("{*}freecadmin"), "26.3.0")
        self.assertTrue((root / wb.findtext("{*}subdirectory") / "init_gui.py").is_file())

    def test_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "output.step"
            with patch.object(link, "_request", return_value=io.BytesIO(b"ISO-10303-21;")):
                link.download(9800, "/api/file", path)
            with patch.object(link, "_request", return_value=io.BytesIO(b"<html>")):
                with self.assertRaises(RuntimeError):
                    link.download(9800, "/api/file", path)
            self.assertEqual(path.read_bytes(), b"ISO-10303-21;")

    def test_redirect_refused(self):
        request = urllib.request.Request("http://localhost:9800/api/env")
        with self.assertRaises(urllib.error.HTTPError):
            link._NoRedirects().redirect_request(request, None, 302, "", {}, "https://example.invalid")

    def test_port(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(link, "data_dir", return_value=Path(tmp)):
            path = Path(tmp) / "running.json"
            with patch.object(link.socket, "create_connection") as connect:
                path.write_text('{"port":80}')
                self.assertIsNone(link.running_port())
                connect.assert_not_called()
                path.write_text('{"port":9800}')
                self.assertEqual(link.running_port(), 9800)
                connect.assert_called_once()
                host, port = connect.call_args.args[0]
                self.assertTrue(ipaddress.ip_address(host).is_loopback)
                self.assertEqual(port, 9800)

    def test_result(self):
        case = "c_20261222_000000_ab12"
        with patch.object(link, "_json", return_value={"case_id": case}) as read:
            self.assertEqual(link.genesis(9800, case)["case_id"], case)
            read.assert_called_once_with(9800, f"/api/cases/{case}/genesis?lang=en")
            with self.assertRaises(ValueError):
                link.genesis(9800, "missing")
        with patch.object(link, "_json", side_effect=urllib.error.HTTPError("", 404, "", {}, None)):
            self.assertIsNone(link.genesis(9800, case))
