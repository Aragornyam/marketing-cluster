import unittest

import pandas as pd

from etl import build_campaign_datamart


class CampaignDatamartTests(unittest.TestCase):
    def test_roas_and_cpa_are_calculated_from_campaign_totals(self):
        raw = pd.DataFrame(
            [
                {
                    "campaign_name": "Campaign A", "spend": 100, "revenue": 200,
                    "conversions": 10, "clicks": 100, "impressions": 1_000,
                },
                {
                    "campaign_name": "Campaign A", "spend": 900, "revenue": 900,
                    "conversions": 30, "clicks": 900, "impressions": 9_000,
                },
            ]
        )

        result = build_campaign_datamart(raw).iloc[0]

        self.assertAlmostEqual(result["roas"], 1.10)
        self.assertAlmostEqual(result["cpa"], 25.00)
        self.assertAlmostEqual(result["ad_contribution"], 100.00)
        self.assertEqual(result["clicks"], 1_000)
        self.assertEqual(result["impressions"], 10_000)

    def test_zero_spend_and_zero_conversions_produce_zero_ratios(self):
        raw = pd.DataFrame(
            [
                {
                    "campaign_name": "Zero Campaign", "spend": 0, "revenue": 20,
                    "conversions": 0, "clicks": 0, "impressions": 0,
                }
            ]
        )

        result = build_campaign_datamart(raw).iloc[0]

        self.assertEqual(result["roas"], 0)
        self.assertEqual(result["cpa"], 0)
        self.assertEqual(result["ad_contribution"], 20)

    def test_empty_input_returns_expected_columns(self):
        raw = pd.DataFrame(
            columns=[
                "campaign_name", "spend", "revenue", "conversions", "clicks", "impressions"
            ]
        )
        result = build_campaign_datamart(raw)
        self.assertIn("ad_contribution", result.columns)
        self.assertTrue(result.empty)


if __name__ == "__main__":
    unittest.main()
