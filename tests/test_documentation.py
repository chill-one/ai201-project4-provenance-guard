from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DocumentationRubricTests(unittest.TestCase):
    def setUp(self):
        self.readme = (ROOT / "README.md").read_text()
        self.planning = (ROOT / "planning.md").read_text()

    def test_readme_contains_detection_signal_explanations_blind_spots_and_weights(self):
        self.assertIn("## Detection Signals", self.readme)
        self.assertIn("Groq LLM classifier", self.readme)
        self.assertIn("holistic semantic and stylistic cues", self.readme)
        self.assertIn("Stylometric heuristics", self.readme)
        self.assertIn("sentence length", self.readme)
        self.assertIn("Lexical pattern detector", self.readme)
        self.assertIn("stock transitions", self.readme)
        self.assertIn("Signal blind spots", self.readme)
        self.assertIn("50% Groq + 30% stylometry + 20% lexical patterns", self.readme)

    def test_readme_contains_exact_transparency_label_variants(self):
        self.assertIn("## Transparency Labels", self.readme)
        self.assertIn(
            '"Provenance Guard: This work is likely AI-generated. '
            "The detection score is {confidence_percent}% confidence. "
            'The creator may appeal this label."',
            self.readme,
        )
        self.assertIn(
            '"Provenance Guard: This work is likely human-created. '
            'The detection score is {confidence_percent}% confidence."',
            self.readme,
        )
        self.assertIn(
            '"Provenance Guard: Authorship is uncertain. The detection signals '
            "were mixed or not strong enough, with {confidence_percent}% "
            "confidence. This should not be treated as an AI-generated label.\"",
            self.readme,
        )

    def test_readme_documents_rate_limits_known_limitations_spec_reflection_and_ai_usage(self):
        self.assertIn("## Rate Limiting", self.readme)
        self.assertIn("10 per minute", self.readme)
        self.assertIn("100 per day", self.readme)
        self.assertIn("HTTP `429`", self.readme)
        self.assertIn("## Known Limitations", self.readme)
        self.assertIn("Short poems, haiku", self.readme)
        self.assertIn("Polished academic, grant-style", self.readme)
        self.assertIn("## Spec Reflection", self.readme)
        self.assertIn("three-signal", self.readme)
        self.assertIn("ensemble", self.readme)
        self.assertIn("## AI Usage", self.readme)
        self.assertIn("Refactor planning", self.readme)
        self.assertIn("Detection and scoring implementation", self.readme)

    def test_planning_contains_architecture_uncertainty_appeals_edge_cases_and_ai_tool_plan(self):
        self.assertIn("## Architecture", self.planning)
        self.assertIn("SUBMISSION FLOW", self.planning)
        self.assertIn("APPEAL FLOW", self.planning)
        self.assertIn("## Uncertainty Representation", self.planning)
        self.assertIn(">= 0.85", self.planning)
        self.assertIn("<= 0.25", self.planning)
        self.assertIn("## Appeals Workflow", self.planning)
        self.assertIn("## Anticipated Edge Cases", self.planning)
        self.assertIn("A poem with heavy repetition", self.planning)
        self.assertIn("polished academic", self.planning.lower())
        self.assertIn("## AI Tool Plan", self.planning)
        self.assertIn("### M3", self.planning)
        self.assertIn("### M4", self.planning)
        self.assertIn("### M5", self.planning)


if __name__ == "__main__":
    unittest.main()
