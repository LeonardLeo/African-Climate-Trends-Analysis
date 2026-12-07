import unittest
import pandas as pd
import numpy as np
from climate_trends import load,daily,monthly,anomalies,annual
class Tests(unittest.TestCase):
    def test_original_source(self):
        f,q=load();self.assertGreater(q["rows"],100000);self.assertGreaterEqual(len(q["countries"]),5);self.assertFalse(daily(f).duplicated(["COUNTRY","DATE"]).any())
    def test_day_weighting(self):
        f=pd.DataFrame({"COUNTRY":["A"]*3,"DATE":pd.to_datetime(["2000-01-01","2000-01-01","2000-01-02"]),"TAVG":[10,20,30]})
        d=daily(f);self.assertEqual(d.avg.tolist(),[15,30]);self.assertEqual(d.valid_readings.tolist(),[2,1]);self.assertAlmostEqual(monthly(d,.05)["mean"].iloc[0],22.5)
        self.assertTrue(pd.isna(monthly(d)["mean"].iloc[0]))
    def test_reference_and_annual_coverage(self):
        f=pd.DataFrame({"COUNTRY":["A"]*3,"year":[1981,1982,2020],"month":[1]*3,"mean":[10,12,15],"readings":[30]*3})
        a=anomalies(f,min_baseline_years=2);self.assertEqual(a.anomaly.tolist(),[-1,1,4]);self.assertTrue(annual(a).anomaly.isna().all())
        self.assertTrue(anomalies(f,min_baseline_years=3).anomaly.isna().all())
if __name__=="__main__":unittest.main()
