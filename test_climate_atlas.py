import unittest
import pandas as pd
from climate_atlas import matched_years, build, render

class AtlasTests(unittest.TestCase):
    def test_common_years(self):
        a=pd.DataFrame({"year":range(1980,2000),"anomaly":range(20)})
        b=pd.DataFrame({"year":range(1990,2010),"anomaly":range(20)})
        r=matched_years("A",a,b)
        self.assertEqual(r["years"],list(range(1990,2000)))
        self.assertEqual(r["n"],10)
        self.assertAlmostEqual(r["slope80"],10)
        self.assertAlmostEqual(r["slope95"],10)
        self.assertIsNone(matched_years("A",a,b.iloc[:3])["slope80"])
    def test_original_atlas(self):
        p=build()
        self.assertEqual(len(p["countries"]),5)
        self.assertEqual(p["audit"]["rows"],464815)
        for c in p["countries"]:
            self.assertEqual(len(p["coverage"][c]),len(p["years"]))
            self.assertTrue(all(len(r)==12 for r in p["coverage"][c]))
            self.assertIsNone(p["thresholds"]["80"][c]["annual"][-1])
            r=next(r for r in p["matched"] if r["country"]==c)
            eligible=[y for i,y in enumerate(p["years"]) if all(p["thresholds"][k][c]["annual"][i] is not None for k in ("80","95"))]
            self.assertEqual(r["years"],eligible)
            if r["slope80"] is not None:self.assertAlmostEqual(r["slope80"],r["slope95"],places=10)
        self.assertNotIn("__DATA__",render(p))
if __name__=="__main__":unittest.main()
