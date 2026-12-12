"""Synthetic recipient-header regression tests; contains no personal data."""

from email import policy
from email.parser import BytesParser
from types import SimpleNamespace
import unittest

from mailflag.core.recipient import (
    UNAVAILABLE, format_message_recipient, format_recipients,
)


def message_from_headers(headers):
    raw = (headers + "\r\n\r\nSynthetic body.").encode("utf-8")
    obj = BytesParser(policy=policy.default).parsebytes(raw)
    return SimpleNamespace(obj=obj)


class RecipientDisplayTests(unittest.TestCase):
    def test_alias_comes_from_to_header(self):
        message = message_from_headers(
            "From: sender@example.test\r\n"
            "To: orders-alias@example.test\r\n"
            "Subject: Alias delivery"
        )
        self.assertEqual(
            format_message_recipient(message), "orders-alias@example.test"
        )

    def test_multiple_recipients_names_and_mime_encoding(self):
        message = message_from_headers(
            "To: =?UTF-8?B?0J/RgNC40LXQvNC90LjQug==?= "
            "<first@example.test>, \"Orders, Team\" <second@example.test>"
        )
        result = format_message_recipient(message)
        self.assertEqual(
            result,
            "Приемник <first@example.test>, "
            "Orders, Team <second@example.test>",
        )

    def test_undisclosed_recipients_uses_delivered_to(self):
        message = message_from_headers(
            "To: undisclosed-recipients:;\r\n"
            "Delivered-To: private-alias@example.test"
        )
        self.assertEqual(
            format_message_recipient(message), "private-alias@example.test"
        )

    def test_missing_to_uses_x_original_to(self):
        message = message_from_headers(
            "X-Original-To: forwarded-alias@example.test"
        )
        self.assertEqual(
            format_message_recipient(message), "forwarded-alias@example.test"
        )

    def test_delivered_to_has_priority_over_x_original_to(self):
        message = message_from_headers(
            "Delivered-To: delivered@example.test\r\n"
            "X-Original-To: original@example.test"
        )
        self.assertEqual(
            format_message_recipient(message), "delivered@example.test"
        )

    def test_missing_recipient_is_explicitly_unavailable(self):
        self.assertEqual(
            format_message_recipient(message_from_headers("Subject: Notice")),
            UNAVAILABLE,
        )

    def test_long_name_is_bounded_but_address_remains_visible(self):
        address = "long-alias@example.test"
        result = format_recipients(
            [f"{'Recipient ' * 80} <{address}>"], max_name_chars=40
        )
        self.assertTrue(result.endswith(f"<{address}>"))
        self.assertIn("…", result)


if __name__ == "__main__":
    unittest.main()
