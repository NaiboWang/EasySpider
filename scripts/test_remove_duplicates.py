"""Regressions for "Remove duplicates after execution" on file outputs.

Run: python -X utf8 scripts/test_remove_duplicates.py
Uses pandas and openpyxl from ExecuteStage/requirements.txt. The files are
written by the real exporters and deduplicated by the real BrowserThread method.
"""

import ast
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

from openpyxl import load_workbook
import pandas as pd

EXECUTE_STAGE = Path(__file__).resolve().parents[1] / "ExecuteStage"
sys.path.insert(0, str(EXECUTE_STAGE))
import utils

SOURCE = EXECUTE_STAGE / "easyspider_executestage.py"
tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
browser = next(node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == "BrowserThread")
method = next(node for node in browser.body
              if isinstance(node, ast.FunctionDef) and node.name == "removeDuplicateData")
namespace = dict(pd=pd)
exec(compile(ast.Module(body=[method], type_ignores=[]), str(SOURCE), "exec"), namespace)
remove_duplicate_data = namespace["removeDuplicateData"]

KEYS = ["标题", "code", "date", "note", "count"]
TYPES = ["text", "text", "text", "text", "int"]
RECORD = [True] * len(KEYS)
ROW = ["中文", "007", "2024-05-01", "NA", "5"]
OTHER = ["第二", "12345678901234567890", "2024-05-02", "", "6"]


class RemoveDuplicatesTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        cwd = os.getcwd()
        os.chdir(directory.name)
        self.addCleanup(os.chdir, cwd)
        os.makedirs("Data/Task_1")

    def deduplicate(self, output_format):
        task = SimpleNamespace(service={"removeDuplicate": 1}, outputFormat=output_format,
                               id=1, saveName="out", print_and_log=lambda *args: None)
        remove_duplicate_data(task)
        return Path("Data/Task_1/out." + output_format)

    def rows(self):
        return [list(ROW), list(ROW), list(OTHER)]

    def test_csv_and_txt_keep_values_and_bom(self):
        for output_format in ["csv", "txt"]:
            with self.subTest(output_format=output_format):
                utils.write_to_csv("Data/Task_1/out." + output_format, [KEYS] + self.rows(), RECORD)
                path = self.deduplicate(output_format)
                self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
                lines = path.read_text(encoding="utf-8-sig").splitlines()
                self.assertEqual(lines, [",".join(KEYS), ",".join(ROW), ",".join(OTHER)])

    def test_xlsx_keeps_text_and_numbers(self):
        utils.write_to_excel("Data/Task_1/out.xlsx", [KEYS] + self.rows(), TYPES, RECORD)
        path = self.deduplicate("xlsx")
        values = [[cell.value for cell in row] for row in load_workbook(path).active.iter_rows()]
        self.assertEqual(values, [KEYS, ["中文", "007", "2024-05-01", "NA", 5],
                                  ["第二", "12345678901234567890", "2024-05-02", None, 6]])

    def test_json_keeps_strings_and_dates(self):
        utils.write_to_json("Data/Task_1/out.json", self.rows(), TYPES, RECORD, KEYS)
        path = self.deduplicate("json")
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), [
            dict(zip(KEYS, ["中文", "007", "2024-05-01", "NA", 5])),
            dict(zip(KEYS, ["第二", "12345678901234567890", "2024-05-02", "", 6]))])


if __name__ == "__main__":
    unittest.main()
