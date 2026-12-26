import unittest
import pandas as pd
from analytics import clean_orders, kpis, aggregate, monthly, segments, forecast
from generate_data import generate

class AnalyticsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.dropped = clean_orders(generate())
    def test_validation(self):
        self.assertEqual(self.dropped, 0)
        invalid = generate().head(2)
        invalid.loc[0,"quantity"]=-1
        df,dropped=clean_orders(invalid)
        self.assertEqual(dropped,1)
        self.assertEqual(len(df),1)
    def test_kpis(self):
        metrics=kpis(self.df)
        self.assertAlmostEqual(metrics["revenue"],sum(self.df.quantity*self.df.unit_price))
        self.assertEqual(metrics["orders"],self.df.order_id.nunique())
    def test_sql(self):
        self.assertAlmostEqual(aggregate(self.df,"category").revenue.sum(),kpis(self.df)["revenue"])
        with self.assertRaises(ValueError):
            aggregate(self.df,"invalid")
    def test_monthly(self):
        self.assertEqual(len(monthly(self.df)),24)
        self.assertAlmostEqual(monthly(self.df).revenue.sum(),kpis(self.df)["revenue"])
    def test_segments(self):
        self.assertEqual(len(segments(self.df)),self.df.customer_id.nunique())
    def test_forecast(self):
        result,mae=forecast(self.df,3)
        self.assertEqual(len(result),3)
        self.assertGreater(result.month.min(),self.df.date.max())
        self.assertGreaterEqual(mae,0)
        self.assertTrue((result.revenue>=0).all())
        self.assertEqual(forecast(self.df.head(20)),(None,None))

if __name__ == "__main__":
    unittest.main()
