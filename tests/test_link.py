# SPDX-License-Identifier: GPL-3.0-or-later
"""Run from the repository root with python -m unittest discover -s tests."""
import unittest
from unittest.mock import patch

from freecad.novasolver import nss_link as link


class LinkTests(unittest.TestCase):
    def test_missing_studio(self):
        with patch.object(link, "running_port", return_value=None), patch.object(link, "post_import") as upload:
            with self.assertRaises(link.StudioNotRunning):
                link.send("part.step")
            upload.assert_not_called()

    def test_different_service(self):
        with patch.object(link, "running_port", return_value=9876), patch.object(link, "_json", return_value={}):
            with self.assertRaises(link.StudioNotRunning):
                link.need_port()

    def test_no_filename_only_match(self):
        with patch.object(link, "list_cases", return_value=[dict(case_id="old", source_file="part.step", source_sha256="old")]):
            self.assertEqual(link.find_cases(9876, "new", "part.step"), [])
            self.assertEqual(link.find_cases(9876, "new", "part.step", "old"), [])

    def test_geometry_choice(self):
        case = "c_20260101_100000_abcd"
        stem = "/api/cases/" + case + "/genesis/"
        files = {"step": stem + "part.step", "stl": stem + "part.stl"}
        result = dict(case_id=case, files=files)
        self.assertEqual(link.pick_file(result), ("step", files["step"]))
        del files["step"]
        self.assertEqual(link.pick_file(result), ("stl", files["stl"]))
        for path in ("https://example.invalid" + stem + "part.stl", stem + "other.stl", stem + "part.stl#extra"):
            files["stl"] = path
            with self.assertRaises(ValueError):
                link.pick_file(result)
