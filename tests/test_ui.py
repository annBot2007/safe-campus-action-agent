"""Streamlit AppTest smoke checks against an isolated SQLite database."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class StreamlitUITests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "ui-test.db"
        self.environment = patch.dict(os.environ, {"SAFE_AGENT_DB_PATH": str(self.db_path)})
        self.environment.start()
        self.app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=15).run()

    def tearDown(self) -> None:
        self.environment.stop()
        self.temp_dir.cleanup()

    def assert_no_app_errors(self) -> None:
        self.assertFalse(self.app.exception, [error.message for error in self.app.exception])

    def test_mock_email_draft_is_labeled_and_not_sent(self) -> None:
        self.assert_no_app_errors()
        self.app.radio[0].set_value("Submit Action Request").run()
        self.app.text_input[0].set_value("Sample Student")
        self.app.text_input[1].set_value("Library hours")
        self.app.text_area[0].set_value("Ask the campus office to confirm library hours.")
        self.app.button[0].click().run()
        self.assert_no_app_errors()
        self.assertTrue(any("MOCK DRAFT MODE" in element.value for element in self.app.info))
        self.assertTrue(any("has not been sent" in element.value for element in self.app.info))

    def test_out_of_scope_input_is_blocked_by_existing_request_service(self) -> None:
        self.app.radio[0].set_value("Submit Action Request").run()
        self.app.text_input[0].set_value("Sample Student")
        self.app.text_input[1].set_value("A joke")
        self.app.text_area[0].set_value("Tell me a joke about pizza.")
        self.app.button[0].click().run()
        self.assert_no_app_errors()
        self.assertTrue(any("do not match" in element.value for element in self.app.error))

    def test_ticket_approval_and_explicit_execution(self) -> None:
        self.app.radio[0].set_value("Submit Action Request").run()
        self.app.selectbox[0].set_value("IT support ticket").run()
        self.app.text_input[0].set_value("Sample Student")
        self.app.text_area[0].set_value("Campus Wi-Fi network issue in the library")
        self.app.text_input[1].set_value("Library")
        self.app.button[0].click().run()
        self.assert_no_app_errors()
        self.assertTrue(any("Awaiting approval" in element.value for element in self.app.markdown))

        self.app.radio[0].set_value("Human Approval Queue").run()
        self.assertTrue(any("Request #1" in element.value for element in self.app.subheader))
        self.app.text_input[0].set_value("Demo Reviewer")
        self.app.button[0].click().run()
        self.assert_no_app_errors()
        self.assertTrue(any("Approval recorded" in element.value for element in self.app.success))

        self.app.radio[0].set_value("Records & Audit").run()
        self.app.selectbox[0].set_value(1).run()
        execute_button = next(button for button in self.app.button if button.label == "Execute approved action #1")
        execute_button.click().run()
        self.assert_no_app_errors()
        self.assertTrue(any("simulated local IT ticket" in element.value for element in self.app.success))

    def test_demo_failure_is_explicit_and_audited(self) -> None:
        self.app.radio[0].set_value("Submit Action Request").run()
        self.app.selectbox[0].set_value("IT support ticket").run()
        self.app.text_input[0].set_value("Sample Student")
        self.app.text_area[0].set_value("Campus Wi-Fi network issue in the library")
        self.app.button[0].click().run()

        self.app.radio[0].set_value("Human Approval Queue").run()
        self.app.text_input[0].set_value("Demo Reviewer")
        self.app.button[0].click().run()

        self.app.radio[0].set_value("Records & Audit").run()
        self.app.selectbox[0].set_value(1).run()
        self.app.checkbox[0].check().run()
        execute_button = next(button for button in self.app.button if button.label == "Execute approved action #1")
        execute_button.click().run()
        self.assert_no_app_errors()
        self.assertTrue(any("attempt was recorded" in element.value for element in self.app.error))
        self.assertFalse(any("simulated local IT ticket" in element.value for element in self.app.success))


if __name__ == "__main__":
    unittest.main()
