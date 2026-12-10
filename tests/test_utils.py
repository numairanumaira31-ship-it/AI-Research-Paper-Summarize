import unittest

from utils import split_text_into_chunks, summarize_document


class CharacterTokenizer:
    def encode(self, text, add_special_tokens=False):
        return [ord(character) for character in text]

    def decode(self, token_ids, skip_special_tokens=True):
        return "".join(chr(token_id) for token_id in token_ids)


class RecordingSummarizer:
    def __init__(self):
        self.tokenizer = CharacterTokenizer()
        self.inputs = []
        self.options = []

    def __call__(self, text, **kwargs):
        self.inputs.append(text)
        self.options.append(kwargs)
        return [{"summary_text": "A concise summary."}]


class SplitTextIntoChunksTests(unittest.TestCase):
    def setUp(self):
        self.tokenizer = CharacterTokenizer()

    def test_splits_text_at_the_token_limit_without_losing_content(self):
        chunks = split_text_into_chunks("abcdefgh", self.tokenizer, max_tokens=3)

        self.assertEqual(chunks, ["abc", "def", "gh"])
        self.assertEqual("".join(chunks), "abcdefgh")

    def test_empty_text_returns_no_chunks(self):
        self.assertEqual(split_text_into_chunks("", self.tokenizer), [])

    def test_rejects_non_positive_token_limit(self):
        with self.assertRaises(ValueError):
            split_text_into_chunks("text", self.tokenizer, max_tokens=0)

    def test_summary_adds_t5_task_prefix(self):
        summarizer = RecordingSummarizer()

        result = summarize_document("A short research paper.", summarizer)

        self.assertEqual(result, "A concise summary.")
        self.assertEqual(summarizer.inputs, ["summarize: A short research paper."])
        self.assertIn("max_new_tokens", summarizer.options[0])
        self.assertNotIn("max_length", summarizer.options[0])


if __name__ == "__main__":
    unittest.main()
