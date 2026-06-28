import unittest

from tests.helpers import submit_text, test_client


class RouteBehaviorTests(unittest.TestCase):
    def test_submit_text_returns_structured_json_with_result_confidence_label_and_three_signals(self):
        with test_client() as client:
            response = submit_text(client)

        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertIn("content_id", data)
        self.assertIn(data["result"], {"likely_ai", "likely_human", "uncertain"})
        self.assertIsInstance(data["confidence_score"], float)
        self.assertIsInstance(data["ai_probability"], float)
        self.assertIn("Provenance Guard:", data["transparency_label"])
        self.assertEqual(data["content_type"], "text")
        self.assertIn("signal_1", data)
        self.assertIn("signal_2", data)
        self.assertIn("signal_3", data)
        self.assertIn("groq_llm", data["signals"])
        self.assertIn("stylometry", data["signals"])
        self.assertIn("lexical_patterns", data["signals"])
        self.assertEqual(
            set(data["ensemble"]["weights"]),
            {"groq_llm", "stylometry", "lexical_patterns"},
        )

    def test_submit_image_metadata_preserves_content_type_metadata_and_returns_scores(self):
        with test_client() as client:
            response = client.post(
                "/submit",
                json={
                    "creator_id": "artist-88",
                    "title": "Gallery Upload Caption",
                    "content_type": "image_metadata",
                    "content": "A hand-drawn ink illustration of a city street at dusk.",
                    "metadata": {
                        "declared_creation_method": "hand drawn, scanned, color corrected",
                        "alt_text": "Ink drawing of storefronts under evening light",
                    },
                },
            )

        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data["content_type"], "image_metadata")
        self.assertEqual(
            data["metadata"]["declared_creation_method"],
            "hand drawn, scanned, color corrected",
        )
        self.assertIn("confidence_score", data)
        self.assertIn("transparency_label", data)
        self.assertIn("lexical_patterns", data["signals"])

    def test_appeal_updates_submission_to_under_review_and_adds_audit_log_entry(self):
        with test_client() as client:
            submit_response = submit_text(client)
            content_id = submit_response.get_json()["content_id"]
            appeal_response = client.post(
                "/appeal",
                json={
                    "content_id": content_id,
                    "creator_reasoning": "I wrote this myself and can provide drafts.",
                },
            )
            log_response = client.get("/log")

        self.assertEqual(appeal_response.status_code, 201)
        appeal_data = appeal_response.get_json()
        self.assertEqual(appeal_data["status"], "under_review")
        self.assertEqual(appeal_data["content_id"], content_id)
        entries = log_response.get_json()["entries"]
        self.assertEqual(entries[0]["event_type"], "appeal_submitted")
        self.assertEqual(entries[0]["status"], "under_review")
        self.assertEqual(entries[0]["content_id"], content_id)
        self.assertIn("appeal_reasoning", entries[0])
        self.assertEqual(entries[1]["event_type"], "submission_classified")

    def test_log_returns_structured_entries_with_timestamp_result_confidence_and_appeal(self):
        with test_client() as client:
            first_response = submit_text(client, creator_id="creator-log-1")
            second_response = submit_text(client, creator_id="creator-log-2")
            client.post(
                "/appeal",
                json={
                    "content_id": second_response.get_json()["content_id"],
                    "creator_reasoning": "Please review this classification.",
                },
            )
            log_response = client.get("/log")

        self.assertEqual(log_response.status_code, 200)
        entries = log_response.get_json()["entries"]
        self.assertGreaterEqual(len(entries), 3)
        for entry in entries[:3]:
            self.assertIn("timestamp", entry)
            self.assertIn("attribution", entry)
            self.assertIn("confidence", entry)
            self.assertIsInstance(entry, dict)
        self.assertTrue(
            any(entry["event_type"] == "appeal_submitted" for entry in entries)
        )
        self.assertTrue(
            any(
                entry["content_id"] == first_response.get_json()["content_id"]
                for entry in entries
            )
        )

    def test_submit_rate_limit_returns_429_after_ten_requests_from_same_ip(self):
        with test_client(rate_limits_enabled=True) as client:
            statuses = []
            for _ in range(11):
                response = client.post(
                    "/submit",
                    json={
                        "creator_id": "ratelimit-test",
                        "content": "This is a test submission for rate limiting.",
                    },
                    environ_base={"REMOTE_ADDR": "198.51.100.44"},
                )
                statuses.append(response.status_code)

        self.assertEqual(statuses[:10], [201] * 10)
        self.assertEqual(statuses[10], 429)

    def test_certificate_request_approval_lookup_and_verified_badge_on_submission(self):
        with test_client() as client:
            request_response = client.post(
                "/certificates/request",
                json={
                    "creator_id": "creator-verified",
                    "verification_method": "portfolio_review",
                    "evidence": {"portfolio_url": "https://example.com/creator"},
                },
            )
            request_id = request_response.get_json()["request_id"]
            approve_response = client.post(
                f"/certificates/{request_id}/approve",
                json={"reviewer_notes": "Draft history reviewed."},
            )
            lookup_response = client.get("/certificates/creator-verified")
            submit_response = submit_text(client, creator_id="creator-verified")

        self.assertEqual(request_response.status_code, 201)
        self.assertEqual(approve_response.status_code, 201)
        self.assertEqual(lookup_response.status_code, 200)
        self.assertEqual(lookup_response.get_json()["status"], "active")
        self.assertIn("Verified Human:", approve_response.get_json()["verified_human_badge"])
        submit_data = submit_response.get_json()
        self.assertIsNotNone(submit_data["creator_certificate"])
        self.assertIn("Verified Human:", submit_data["verified_human_badge"])

    def test_dashboard_returns_detection_pattern_appeal_rate_average_confidence_and_recent_rows(self):
        with test_client() as client:
            submit_response = submit_text(client)
            client.post(
                "/appeal",
                json={
                    "content_id": submit_response.get_json()["content_id"],
                    "creator_reasoning": "Dashboard test appeal.",
                },
            )
            response = client.get("/dashboard")

        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Detection Pattern", html)
        self.assertIn("Appeal rate", html)
        self.assertIn("Average confidence", html)
        self.assertIn("Recent Submissions", html)
        self.assertIn("Recent Appeals", html)

    def test_ui_page_contains_dashboard_link_file_inputs_image_metadata_mode_scores_and_appeal_controls(self):
        with test_client() as client:
            response = client.get("/ui")

        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('href="/dashboard"', html)
        self.assertIn("Load text file", html)
        self.assertIn('accept=".txt,.md,text/*"', html)
        self.assertIn("Image Metadata", html)
        self.assertIn("Score Submission", html)
        self.assertIn("Appeal This Result", html)
        self.assertIn('fetch("/submit"', html)
        self.assertIn('fetch("/appeal"', html)


if __name__ == "__main__":
    unittest.main()
