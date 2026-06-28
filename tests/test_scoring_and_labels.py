import unittest

from provenance_guard.labels import build_transparency_label
from provenance_guard.scoring import (
    ENSEMBLE_SIGNAL_WEIGHTS,
    combine_signals,
    result_from_probability,
)


class ScoringAndLabelTests(unittest.TestCase):
    def test_ensemble_weights_sum_to_one_and_include_groq_stylometry_and_lexical_patterns(self):
        self.assertEqual(
            set(ENSEMBLE_SIGNAL_WEIGHTS),
            {"groq_llm", "stylometry", "lexical_patterns"},
        )
        self.assertAlmostEqual(sum(ENSEMBLE_SIGNAL_WEIGHTS.values()), 1.0)
        self.assertEqual(ENSEMBLE_SIGNAL_WEIGHTS["groq_llm"], 0.50)
        self.assertEqual(ENSEMBLE_SIGNAL_WEIGHTS["stylometry"], 0.30)
        self.assertEqual(ENSEMBLE_SIGNAL_WEIGHTS["lexical_patterns"], 0.20)

    def test_scoring_thresholds_map_to_likely_ai_likely_human_and_uncertain(self):
        self.assertEqual(result_from_probability(0.85), "likely_ai")
        self.assertEqual(result_from_probability(0.99), "likely_ai")
        self.assertEqual(result_from_probability(0.25), "likely_human")
        self.assertEqual(result_from_probability(0.01), "likely_human")
        self.assertEqual(result_from_probability(0.5), "uncertain")
        self.assertEqual(result_from_probability(0.7), "uncertain")

    def test_transparency_labels_match_required_plain_language_variants(self):
        likely_ai_label = build_transparency_label("likely_ai", 0.9)
        likely_human_label = build_transparency_label("likely_human", 0.93)
        uncertain_label = build_transparency_label("uncertain", 0.61)

        self.assertEqual(
            likely_ai_label,
            "Provenance Guard: This work is likely AI-generated. "
            "The detection score is 90% confidence. "
            "The creator may appeal this label.",
        )
        self.assertEqual(
            likely_human_label,
            "Provenance Guard: This work is likely human-created. "
            "The detection score is 93% confidence.",
        )
        self.assertEqual(
            uncertain_label,
            "Provenance Guard: Authorship is uncertain. The detection signals "
            "were mixed or not strong enough, with 61% confidence. This should "
            "not be treated as an AI-generated label.",
        )
        self.assertNotEqual(likely_ai_label, uncertain_label)

    def test_combined_confidence_score_reflects_distance_from_uncertainty(self):
        classification = combine_signals(
            {"ai_probability": 0.9},
            {"ai_probability": 0.8},
            {"ai_probability": 1.0},
        )
        self.assertEqual(classification["result"], "likely_ai")
        self.assertEqual(classification["ai_probability"], 0.89)
        self.assertEqual(classification["confidence_score"], 0.89)

        human_classification = combine_signals(
            {"ai_probability": 0.1},
            {"ai_probability": 0.2},
            {"ai_probability": 0.0},
        )
        self.assertEqual(human_classification["result"], "likely_human")
        self.assertEqual(human_classification["ai_probability"], 0.11)
        self.assertEqual(human_classification["confidence_score"], 0.89)

        uncertain_classification = combine_signals(
            {"ai_probability": 0.5},
            {"ai_probability": 0.6},
            {"ai_probability": 0.4},
        )
        self.assertEqual(uncertain_classification["result"], "uncertain")
        self.assertEqual(uncertain_classification["confidence_score"], 0.51)


if __name__ == "__main__":
    unittest.main()
