import io
import json
from pathlib import Path
import unittest

import datahub as d

class SovereignTests(unittest.TestCase):
    geo=[{"total":1},[{"id":"GHA","region":{"id":"SSF"}}]]

    def cli(self,args,fetch=None):
        out,err=io.StringIO(),io.StringIO()
        calls=[]
        def traced(u,p=None):
            calls.append((u,p))
            if fetch is None: raise AssertionError("No networking expected")
            return fetch(u,p)
        r=d.main(args,fetch=traced,out=out,err=err)
        return r,out.getvalue(),err.getvalue(),calls

    def test_fiscal_and_reserves_preserve_source_and_missing(self):
        def fetch(url,params):
            if url.endswith("/country/GHA"):return self.geo
            if "datamapper" in url:return {"values":{"GGXWDG_NGDP":{"GHA":{"2021":"79.2"}}},
                        "indicators":{"GGXWDG_NGDP":{"source":"WEO test release","projection-year":2026}}}
            return [{"pages":1},[{"date":"2020","value":0},{"date":"2021","value":None}]]
        code,out,_,_=self.cli(["sovereign","GHA","2020","2021",
             "--metric","gross_debt_gdp","--metric","official_reserves"],fetch)
        self.assertEqual(code,0)
        z={(r["source"],r["period"]):r for r in json.loads(out)}
        self.assertEqual(len(z),4)
        self.assertIsNone(z["imf","2020"]["value"])
        self.assertEqual(z["imf","2021"]["metadata"]["release"],"WEO test release")
        self.assertEqual(z["worldbank","2020"]["value"],"0")
        self.assertEqual(z["worldbank","2021"]["metadata"]["coverage"],"not_reported")

    def test_failed_provider_does_not_export_partial_dataset(self):
        def fetch(url,params):
            if url.endswith("/country/GHA"):return self.geo
            raise d.DataError("unavailable")
        code,out,err,_=self.cli(["sovereign","GHA","2021","2022"],fetch)
        self.assertEqual((code,out),(1,""))
        self.assertIn("no partial data exported",err)

    def test_reversed_or_invalid_filter_never_queries(self):
        for args in (["sovereign","GHA","2022","2021"],
                     ["sovereign","GHA","2020","2021","--metric","no_such"]):
            code,_,_,calls=self.cli(args)
            self.assertEqual((code,calls),(1,[]))

    def test_regional_aggregate_is_not_a_sovereign(self):
        code,out,_,calls=self.cli(["sovereign","WLD","2020","2021"],
                               lambda u,p: [{"total":1},[{"id":"WLD","region":{"id":"NA"}}]])
        self.assertEqual((code,out,len(calls)),(1,"",1))

    def test_empty_worldbank_coverage_is_explicit_not_reported(self):
        def fetch(url,params):
            if url.endswith("/country/GHA"):return self.geo
            return [{"total":0,"pages":0},None]
        code,out,_,_=self.cli(["sovereign","GHA","2020","2021","--metric","imf_credit_stock"],fetch)
        self.assertEqual(code,0)
        self.assertEqual([r["value"] for r in json.loads(out)],[None,None])

    def test_events_separate_arrangement_from_available_draw(self):
        code,out,_,calls=self.cli(["sovereign-events","GHA","--start","2023-01-01"])
        self.assertEqual((code,calls),(0,[]))
        z={r["metadata"]["event_type"]:r for r in json.loads(out)}
        self.assertEqual(z["program_approved"]["value"],"2242")
        self.assertEqual(z["disbursement_available"]["value"],"451.4")
        self.assertNotIn("disbursement_recorded",z)

    def test_event_feed_includes_evidence_and_no_phantom_countries(self):
        code,out,_,_=self.cli(["sovereign-events","ALL"])
        self.assertEqual(code,0)
        rows=json.loads(out)
        self.assertEqual(len(rows),len({r["series"] for r in rows}))
        self.assertTrue(all(r["metadata"]["source_url"].startswith("https://") for r in rows))
        self.assertTrue(all(r["metadata"]["coverage"]=="selected historical example" for r in rows))
        self.assertEqual(self.cli(["sovereign-events","KOR"])[1],"[]\n")

    def test_events_csv_is_reproducible(self):
        out=self.cli(["--format","csv","sovereign-events","ALL"])[1]
        self.assertEqual(out,Path("sovereign-events.csv").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
