import unittest

from provenance_guard.modalities import normalize_submission_body
from provenance_guard.signals.lexical_patterns import run_lexical_pattern_signal
from provenance_guard.signals.stylometry import run_stylometric_signal


class SignalAndModalityTests(unittest.TestCase):
    def test_stylometry_signal_returns_probability_confidence_and_metrics_within_bounds(self):
        text = (
            "The relationship between monetary policy and asset price inflation "
            "has been extensively studied in the literature. Central banks face "
            "a fundamental tension between their mandate for price stability and "
            "the unintended consequences of prolonged low interest rates on "
            "equity and real estate valuations."
        )

        signal = run_stylometric_signal(text)

        self.assertGreaterEqual(signal["ai_probability"], 0)
        self.assertLessEqual(signal["ai_probability"], 1)
        self.assertGreaterEqual(signal["confidence"], 0.5)
        self.assertLessEqual(signal["confidence"], 0.9)
        self.assertEqual(signal["details"]["source"], "stylometric_heuristics")
        self.assertIn("metrics", signal["details"])
        self.assertIn("sentence_uniformity", signal["details"]["metrics"])
        self.assertIn("type_token_ratio", signal["details"]["metrics"])
        self.assertIn("punctuation_variety", signal["details"]["metrics"])

    def test_lexical_pattern_signal_detects_stock_phrases_and_reports_matched_patterns(self):
        text = (
            "It is important to note that artificial intelligence represents a "
            "transformative paradigm shift. Furthermore, stakeholders across "
            "various sectors should consider responsible deployment. Overall, "
            "this serves as a reminder of the ethical implications."
        )

        signal = run_lexical_pattern_signal(text)

        self.assertGreater(signal["ai_probability"], 0.5)
        self.assertGreater(signal["details"]["pattern_count"], 2)
        self.assertEqual(signal["details"]["source"], "lexical_patterns")
        matched = {
            item["pattern"]
            for item in signal["details"]["matched_patterns"]
        }
        self.assertIn("it is important to note", matched)
        self.assertIn("furthermore", matched)

    def test_short_text_signals_return_conservative_uncertain_scores(self):
        text = "A tiny poem repeats."

        stylometry_signal = run_stylometric_signal(text)
        lexical_signal = run_lexical_pattern_signal(text)

        self.assertEqual(stylometry_signal["ai_probability"], 0.5)
        self.assertEqual(stylometry_signal["confidence"], 0.5)
        self.assertEqual(lexical_signal["ai_probability"], 0.5)
        self.assertEqual(lexical_signal["confidence"], 0.5)
        self.assertIn("short", stylometry_signal["details"]["note"].lower())
        self.assertIn("short", lexical_signal["details"]["note"].lower())

    def test_image_metadata_normalizer_combines_caption_and_structured_metadata(self):
        normalized, error = normalize_submission_body(
            {
                "content_type": "image_metadata",
                "content": "A hand-drawn ink illustration of a city street at dusk.",
                "metadata": {
                    "declared_creation_method": "hand drawn, scanned",
                    "alt_text": "Ink drawing of storefronts",
                    "tags": ["ink", "street", "dusk"],
                },
            }
        )

        self.assertIsNone(error)
        self.assertEqual(normalized["content_type"], "image_metadata")
        self.assertEqual(
            normalized["metadata"]["declared_creation_method"],
            "hand drawn, scanned",
        )
        self.assertIn("A hand-drawn ink illustration", normalized["detection_text"])
        self.assertIn(
            "declared_creation_method: hand drawn, scanned",
            normalized["detection_text"],
        )
        self.assertIn("tags: ink, street, dusk", normalized["detection_text"])

    def test_invalid_content_type_and_non_object_metadata_return_validation_errors(self):
        invalid_type, invalid_type_error = normalize_submission_body(
            {
                "content_type": "audio",
                "content": "A short caption.",
            }
        )
        invalid_metadata, invalid_metadata_error = normalize_submission_body(
            {
                "content_type": "image_metadata",
                "content": "A short caption.",
                "metadata": "not-an-object",
            }
        )

        self.assertIsNone(invalid_type)
        self.assertIn("content_type must be one of", invalid_type_error)
        self.assertIsNone(invalid_metadata)
        self.assertEqual(
            invalid_metadata_error,
            "metadata must be a JSON object when provided.",
        )


if __name__ == "__main__":
    unittest.main()
