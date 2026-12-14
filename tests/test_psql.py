"""psql client syntax must survive the SQL and staged-hook pipelines."""

import unittest

from mir.engine.config import Config
from mir.engine.runner import process_document
from mir.engine.selection import expand_selection
from mir.rules.sql.sql_utils import protected_sql_signature, tokenize_sql


class TestPsqlCompatibility(unittest.TestCase):
    def config(self, *, fix=True, profile="commit"):
        config = Config()
        config.fix = fix
        config.profile = profile
        return config

    def assert_stable(self, source, expected, **options):
        config = self.config(**options)
        first = process_document(config, source, "sample.sql", "sql")
        second = process_document(config, first.content, "sample.sql", "sql")
        self.assertEqual(first.content, expected)
        self.assertEqual(second.content, expected)
        self.assertEqual(first.diagnostics, [])
        self.assertEqual(second.diagnostics, [])
        self.assertEqual(first.errors, 0)
        self.assertEqual(second.errors, 0)

    def test_commands_and_pending_query_are_opaque(self):
        prefix = (
            "\\set ON_ERROR_STOP on\n"
            "\\echo don't change SELECT or 'unfinished command text\n"
            "select format('GRANT USAGE ON SCHEMA %I TO reader', name)\n"
            "from sample_schema \\gexec\n"
        )
        for profile in (None, "commit"):
            with self.subTest(profile=profile):
                self.assert_stable(
                    prefix + "select item_id from sample_item;\n",
                    prefix + "SELECT item_id FROM sample_item;\n",
                    profile=profile,
                )

    def test_consecutive_gexec_queries_do_not_enter_a_formatting_cycle(self):
        source = (
            "SELECT format('GRANT CONNECT ON DATABASE %I TO migration_worker, "
            "application_worker, report_worker, geometry_worker, cache_worker, "
            "ingestion_worker', current_database()) \\gexec\n"
            "SELECT format('GRANT CONNECT ON DATABASE %I TO refresh_worker', "
            "current_database()) \\gexec\n"
        )
        self.assert_stable(source, source)

    def test_command_only_and_missing_final_newline(self):
        for source in ("\\set ON_ERROR_STOP on", "\\echo don't change\r\n"):
            with self.subTest(source=source):
                self.assert_stable(source, source)

    def test_backslashes_inside_sql_are_not_client_commands(self):
        source = (
            "-- keep \\set and \\gexec here\nselect '\\set', $$\\gexec$$, \"\\echo\";\n"
        )
        self.assertFalse(any(t["type"] == "PSQL" for t in tokenize_sql(source)))
        self.assert_stable(source, source.replace("select ", "SELECT "))

    def test_inline_copy_payload_is_opaque(self):
        payload = "\\copy sample_item from stdin\nselect\tfrom\t'not SQL\n\\.\n"
        self.assert_stable(
            payload + "select item_id from sample_item;\n",
            payload + "SELECT item_id FROM sample_item;\n",
        )

    def test_unterminated_inline_copy_is_preserved(self):
        source = "\\copy sample_item from stdin\nselect\tfrom\n"
        self.assert_stable(source, source)

    def test_copy_input_with_quoted_table_and_column_list(self):
        payload = (
            '\\copy sample_schema."from stdin" (item_id) FROM STDIN WITH (FORMAT csv)\n'
            "select item_id from sample_item;\n"
            "\\.\n"
        )
        self.assert_stable(payload + "select 2;\n", payload + "SELECT 2;\n")

    def test_copy_terminator_must_occupy_the_whole_line(self):
        for newline in ("\n", "\r\n"):
            for suffix in (" ", "\t"):
                with self.subTest(newline=newline, suffix=suffix):
                    payload = newline.join(
                        (
                            "\\copy sample_item from stdin with (format csv)",
                            "first row",
                            "\\." + suffix,
                            "select item_id from sample_item;",
                            "\\.",
                            "",
                        )
                    )
                    self.assert_stable(
                        payload + "select 2;\n",
                        payload + "SELECT 2;\n",
                    )

    def test_copy_exports_and_files_do_not_consume_following_sql(self):
        for command in (
            "\\copy (select 'from stdin') to '/tmp/export.csv'",
            "\\copy (select item_id from stdin) to stdout",
            "\\copy sample_item from 'stdin'",
            "\\copy sample_item from stdin.csv",
            "\\copy sample_item from '/tmp/from stdin.csv'",
            '\\copy "from stdin" to stdout',
        ):
            with self.subTest(command=command):
                self.assert_stable(
                    command + "\nselect 2;\n",
                    command + "\nSELECT 2;\n",
                )

    def test_pending_query_continuation_stays_opaque(self):
        for ending in (";", " \\g", " \\gexec", "\n\\r"):
            for profile in (None, "commit"):
                with self.subTest(ending=ending, profile=profile):
                    pending = (
                        "select 1\n\\echo checkpoint\n\\set foo bar\n+ 2"
                        + ending
                        + "\n"
                    )
                    self.assert_stable(
                        pending + "select 3;\n",
                        pending + "SELECT 3;\n",
                        profile=profile,
                    )

    def test_changed_copy_data_does_not_authorize_following_sql(self):
        source = (
            "\\copy sample_item from stdin with (format csv)\n"
            "\\. \n"
            "select item_id from sample_item;\n"
            "\\.\n"
            "select 2;\n"
        )
        selection = expand_selection(source, "sql", {3})
        result = process_document(self.config(), source, "sample.sql", "sql", selection)
        self.assertEqual(result.content, source)
        self.assertEqual(result.diagnostics, [])
        self.assertEqual(result.errors, 0)

    def test_eof_rule_only_checks_the_document_end(self):
        config = self.config(profile=None)
        config.rule_configs = {"IR-eof-newline": {"enabled": True}}
        for source, expected in (
            ("SELECT 1;\n\\echo done\n", "SELECT 1;\n\\echo done\n"),
            ("SELECT 1; \\echo done\n", "SELECT 1; \\echo done\n"),
            (
                "SELECT 1;\n\\echo done\nSELECT 2;",
                "SELECT 1;\n\\echo done\nSELECT 2;\n",
            ),
        ):
            with self.subTest(source=source):
                first = process_document(config, source, "sample.sql", "sql")
                second = process_document(config, first.content, "sample.sql", "sql")
                self.assertEqual(first.content, expected)
                self.assertEqual(second.content, expected)
                self.assertEqual(first.diagnostics + second.diagnostics, [])
                self.assertEqual(first.errors + second.errors, 0)

    def test_protected_signature_preserves_command_case_and_arguments(self):
        source = "\\set ON_ERROR_STOP on\n"
        self.assertNotEqual(
            protected_sql_signature(source),
            protected_sql_signature(source.replace("\\set", "\\SET")),
        )
        self.assertNotEqual(
            protected_sql_signature(source),
            protected_sql_signature(source.replace("on", "off")),
        )

    def test_diagnostic_lines_remain_document_relative(self):
        source = "\\set ON_ERROR_STOP on\n\nselect item_id from sample_item;\n"
        config = self.config(fix=False)
        config.disable_all = True
        config.rules_to_enable = ["IR-keyword-case"]
        result = process_document(config, source, "sample.sql", "sql")
        self.assertEqual([v.line_number for v, _, _ in result.violations], [3])

    def test_changed_command_does_not_expand_into_following_sql(self):
        source = "\\set ON_ERROR_STOP on\nselect item_id from sample_item;\n"
        selection = expand_selection(source, "sql", {1})
        self.assertEqual(selection.allowed, frozenset({1}))
        config = self.config()
        result = process_document(config, source, "sample.sql", "sql", selection)
        self.assertEqual(result.content, source)
        self.assertEqual(result.errors, 0)

    def test_selection_after_command_does_not_format_unstaged_statement(self):
        prefix = "\\set ON_ERROR_STOP on\nselect unselected from sample_item;\n"
        selected = "select item_id from sample_item;\n"
        suffix = "select also_unselected from sample_item;\n"
        source = prefix + selected + suffix
        selection = expand_selection(source, "sql", {3})
        result = process_document(self.config(), source, "sample.sql", "sql", selection)
        self.assertEqual(
            result.content,
            prefix
            + selected.replace("select item_id from", "SELECT item_id FROM")
            + suffix,
        )
        self.assertEqual(result.diagnostics, [])


if __name__ == "__main__":
    unittest.main()
