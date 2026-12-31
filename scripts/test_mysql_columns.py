"""Regressions for field names used as MySQL column names.

Run: python -X utf8 scripts/test_mysql_columns.py
Uses ExecuteStage/requirements.txt. Only the database connection is replaced,
so this checks the generated SQL and does not require a running MySQL server.
"""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


EXECUTE_STAGE = Path(__file__).resolve().parents[1] / "ExecuteStage"
sys.path.insert(0, str(EXECUTE_STAGE))
import utils


class QuietMySQL(utils.myMySQL):
    def __del__(self):
        pass  # The production destructor prints after stdout capture ends.


class MySQLColumnTests(unittest.TestCase):
    def export(self, *names):
        """Create the table, insert one row, deduplicate; return the SQL sent."""
        fields = [{"name": name, "type": "text", "recordASField": 1} for name in names]
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(utils.sys, "platform", "linux"), \
                patch.object(utils.pymysql, "connect") as connect, \
                contextlib.redirect_stdout(io.StringIO()):
            config = Path(directory) / "mysql_config.json"
            config.write_text(json.dumps({
                "host": "127.0.0.1", "port": 3306, "username": "user",
                "password": "password", "database": "database"}), encoding="utf-8")
            cursor = connect.return_value.cursor.return_value
            cursor.fetchone.return_value = None
            client = QuietMySQL(str(config))
            client.create_table("reports", fields)
            client.write_to_mysql([["v"] * len(names)], [True] * len(names),
                                  ["text"] * len(names))
            client.remove_duplicate_data()
        # PyMySQL applies "%" formatting only when arguments are passed.
        statements = [call.args[0] % tuple(map(repr, call.args[1])) if len(call.args) > 1
                      else call.args[0] for call in cursor.execute.call_args_list]
        return statements[1:4]  # CREATE TABLE, INSERT, CREATE the deduplicated copy

    def assert_columns(self, names, columns):
        create, insert, deduplicate = self.export(*names)
        definitions = ", ".join(column + " TEXT" for column in columns)
        joined = ", ".join(columns)
        self.assertEqual(create, "CREATE TABLE reports (_id INT AUTO_INCREMENT PRIMARY KEY, "
                         + definitions + ")")
        self.assertEqual(insert, f"INSERT IGNORE INTO reports ({joined}) VALUES ("
                         + ", ".join(["'v'"] * len(names)) + ")")
        self.assertEqual(deduplicate, "CREATE TABLE reports_temp AS SELECT MIN(_id) AS _id, "
                         f"{joined} FROM reports GROUP BY {joined};")

    def test_spaces_symbols_and_reserved_words(self):
        self.assert_columns(["标题", "Product Name", "price (USD)", "desc", "a`b"],
                            ["`标题`", "`Product Name`", "`price (USD)`", "`desc`", "`a``b`"])

    def test_percent_sign_survives_parameter_formatting(self):
        self.assert_columns(["Discount %", "a%sb"], ["`Discount %`", "`a%sb`"])

    def test_names_that_already_worked_keep_their_column(self):
        self.assert_columns([" title ", "`rank`"], ["`title`", "`rank`"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
