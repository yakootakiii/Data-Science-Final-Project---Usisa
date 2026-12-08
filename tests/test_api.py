import unittest

from fastapi.testclient import TestClient

from api import app


class InsightsApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_summary_reports_project_counts(self):
        response = self.client.get("/api/v1/summary")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["records"], 8806)
        self.assertEqual(response.json()["spam_records"], 830)
        self.assertEqual(response.json()["text_eligible_records"], 1982)

    def test_aggregates_filter_by_year_and_category(self):
        response = self.client.get(
            "/api/v1/aggregates",
            params={"year": 2024, "category": "spam"},
        )

        self.assertEqual(response.status_code, 200)
        items = response.json()["items"]
        self.assertEqual(len(items), 12)
        self.assertTrue(all(item["month"].startswith("2024-") for item in items))
        self.assertTrue(all(item["cat"] == "spam" for item in items))

    def test_invalid_category_is_rejected(self):
        response = self.client.get("/api/v1/aggregates", params={"category": "unknown"})

        self.assertEqual(response.status_code, 422)

    def test_public_analytics_endpoints_return_aggregates_only(self):
        categories = self.client.get("/api/v1/categories").json()["categories"]
        trends = self.client.get("/api/v1/trends", params={"year": 2024}).json()["months"]
        indicators = self.client.get(
            "/api/v1/indicators",
            params={"year": 2024, "category": "spam"},
        ).json()["categories"][0]
        metadata = self.client.get("/api/v1/metadata").json()
        item = self.client.get("/api/v1/aggregates").json()["items"][0]

        self.assertEqual(next(row["records"] for row in categories if row["category"] == "spam"), 830)
        self.assertEqual(sum(row["spam"] for row in trends), 449)
        self.assertEqual(indicators["indicators"][0]["count"], 232)
        self.assertEqual(metadata["record_count"], 8806)
        self.assertEqual(set(item), {"month", "cat", "n", "eligible", "hits"})

    def test_indicator_rates_are_unavailable_without_eligible_text(self):
        response = self.client.get(
            "/api/v1/indicators",
            params={"year": 2024, "category": "otp"},
        )

        self.assertEqual(response.status_code, 200)
        category = response.json()["categories"][0]
        self.assertEqual(category["eligible"], 0)
        self.assertTrue(all(item["rate"] is None for item in category["indicators"]))

    def test_report_is_served_by_the_api(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("SMS Intelligence Research", response.text)


if __name__ == "__main__":
    unittest.main()
