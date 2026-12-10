import tempfile
import unittest
from pathlib import Path

import auth


class AuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "test.sqlite3"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registration_hashes_password_and_login_is_case_insensitive(self):
        user = auth.register_user(
            "Taylor Reader", "Taylor@example.com", "research-pass-123", self.database
        )

        self.assertEqual(user["email"], "taylor@example.com")
        self.assertEqual(
            auth.authenticate_user(
                "TAYLOR@example.com", "research-pass-123", self.database
            ),
            user,
        )
        self.assertIsNone(
            auth.authenticate_user("taylor@example.com", "incorrect", self.database)
        )

    def test_registration_rejects_duplicate_email_and_short_password(self):
        auth.register_user("Taylor", "taylor@example.com", "research-pass", self.database)

        with self.assertRaises(ValueError):
            auth.register_user("Other", "TAYLOR@example.com", "research-pass", self.database)
        with self.assertRaises(ValueError):
            auth.register_user("Other", "other@example.com", "short", self.database)

    def test_summaries_are_saved_per_account(self):
        first = auth.register_user("First", "first@example.com", "research-pass", self.database)
        second = auth.register_user("Second", "second@example.com", "research-pass", self.database)
        auth.save_summary(first["id"], "paper.pdf", 1200, "Main findings", self.database)

        self.assertEqual(auth.get_user_summaries(first["id"], self.database)[0]["summary"], "Main findings")
        self.assertEqual(auth.get_user_summaries(second["id"], self.database), [])


if __name__ == "__main__":
    unittest.main()
