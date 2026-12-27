import csv
import io
import json
import os
import unittest
from unittest.mock import patch
import datahub

class Tests(unittest.TestCase):
    def cli(self, args, payload):
        out, err, calls = io.StringIO(), io.StringIO(), []
        def fetch(url, params=None):
            calls.append((url,params))
            return payload(len(calls)) if callable(payload) else payload
        result = datahub.main(args,fetch=fetch,out=out,err=err)
        return result,out.getvalue(),err.getvalue(),calls

    def test_worldbank_null_and_integer(self):
        code,out,err,_ = self.cli(["worldbank","NY.GDP.MKTP.CD","2020","2021"],
            [{"pages":1},[{"date":"2021","value":None},{"date":"2020","value":123456789123456789} ]])
        self.assertEqual((code,err),(0,""))
        self.assertEqual([r["value"] for r in json.loads(out)],["123456789123456789",None])

    def test_worldbank_rejects_multi_page(self):
        self.assertEqual(self.cli(["worldbank","SP.POP.TOTL","2021","2021"], [{"pages":2},[]])[0],1)

    def test_bls_months_not_annual_average(self):
        code,out,_,calls = self.cli(["bls","CES0000000001","2020","2021"],
          {"status":"REQUEST_SUCCEEDED","Results":{"series":[{"seriesID":"CES0000000001","data":[
            {"year":"2021","period":"M13","value":"12"},
            {"year":"2020","period":"M01","value":"11.2"}]}]}})
        self.assertEqual(code,0)
        self.assertEqual(calls[0][1],{"startyear":2020,"endyear":2021})
        self.assertEqual([r["period"] for r in json.loads(out)],["2020-01"])

    def test_nyfed_csv(self):
        code,out,_,_ = self.cli(["--format","csv","nyfed","2024-01-01","2024-01-10"],
                              {"refRates":[{"effectiveDate":"2024-01-02","percentRate":5.33}]})
        self.assertEqual(code,0)
        self.assertEqual(next(csv.DictReader(io.StringIO(out)))["value"],"5.33")

    def test_dates_invalid_before_fetch(self):
        code,_,_,calls=self.cli(["nyfed","2024-02-30","2024-03-01"],{})
        self.assertEqual((code,calls),(1,[]))

    def test_binance_perpetual_label(self):
        code,out,_,_=self.cli(["binance","btcusdt"],
                    {"symbol":"BTCUSDT","lastPrice":"123.45","closeTime":1700000000000})
        self.assertEqual(code,0)
        r=json.loads(out)[0]
        self.assertEqual((r["unit"],r["metadata"]["instrument"]),("USDT","USD-M futures"))

    @patch.dict(os.environ,{"ECOS_API_KEY":"test_secret"})
    def test_ecos_redacts_provider_error(self):
        code,results,err,calls=self.cli(["ecos","721Y001","M","5020000","202401","202412"],
            {"RESULT":{"MESSAGE":"test_secret"}})
        self.assertEqual((code,results),(1,""))
        self.assertIn("/test_secret/json/kr/1/1000/",calls[0][0])
        self.assertNotIn("test_secret",err)

    @patch.dict(os.environ,{"ECOS_API_KEY":"synthetic"})
    def test_ecos_refuses_truncation(self):
        self.assertEqual(self.cli(["ecos","721Y001","M","5020000","202401","202412"],
                {"StatisticSearch":{"row":[],"list_total_count":1001}})[0],1)

    @patch.dict(os.environ,{"ECOS_API_KEY":""})
    def test_ecos_missing_key_no_request(self):
        code,_,err,calls=self.cli(["ecos","721Y001","M","5020000","202401","202412"],{})
        self.assertEqual((code,calls),(1,[]))
        self.assertIn("ECOS_API_KEY",err)

    @patch.dict(os.environ,{"DART_API_KEY":"synthetic"})
    def test_dart_pagination_and_empty(self):
        args=["dart","00126380","2024-01-01","2024-02-01"]
        code,out,_,calls=self.cli(args,lambda page: {"status":"000","total_page":2,"list":[
            {"rcept_no":f"2024010100000{page}","rcept_dt":"20240101","report_nm":"테스트"}]})
        self.assertEqual((code,len(json.loads(out))),(0,2))
        self.assertEqual(calls[-1][1]["page_no"],2)
        self.assertEqual(self.cli(args,{"status":"013"})[:2],(0,"[]\n"))

    @patch.dict(os.environ,{"DART_API_KEY":"synthetic"})
    def test_dart_rejects_partial_result(self):
        args=["dart","00126380","2024-01-01","2024-02-01"]
        code,out,_,_=self.cli(args,lambda page: {"status":"000","total_page":11,"list":[]} if page==1 else {})
        self.assertEqual((code,out),(1,""))

    def test_catalog_matches_clients(self):
        code,out,_,calls=self.cli(["catalog"],{})
        self.assertEqual((code,calls),(0,[]))
        items=json.loads(out)["sources"]
        self.assertEqual(len({s["id"] for s in items}),len(items))
        self.assertEqual({s["id"] for s in items if s["mode"]=="client"},set(datahub.HANDLERS))

if __name__ == "__main__":
    unittest.main()
