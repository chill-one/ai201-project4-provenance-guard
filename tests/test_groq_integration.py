import os
import unittest

from dotenv import load_dotenv

from provenance_guard.signals.groq_signal import run_groq_signal


class GroqIntegrationTests(unittest.TestCase):
    @unittest.skipUnless(
        os.getenv("RUN_GROQ_INTEGRATION_TESTS") == "1",
        "Set RUN_GROQ_INTEGRATION_TESTS=1 to call the live Groq API.",
    )
    def test_live_groq_api_returns_structured_signal_when_enabled(self):
        load_dotenv()
        groq_api_key = os.getenv("GROQ_API_KEY", "")
        self.assertTrue(groq_api_key, "GROQ_API_KEY must be set in .env or environment.")

        signal = run_groq_signal(
            (
                "Artificial intelligence represents a transformative shift in "
                "how teams create, review, and publish digital work."
            ),
            groq_api_key,
        )

        self.assertEqual(signal["details"]["source"], "groq")
        self.assertIn("llm_score", signal)
        self.assertGreaterEqual(signal["ai_probability"], 0)
        self.assertLessEqual(signal["ai_probability"], 1)
        self.assertGreaterEqual(signal["confidence"], 0)
        self.assertLessEqual(signal["confidence"], 1)
        self.assertIn("rationale", signal["details"])
        self.assertIn("evidence", signal["details"])


if __name__ == "__main__":
    unittest.main()
