import io
import json
import os
import unittest
import zipfile
from unittest.mock import patch
import datahub as d

class GlobalTests(unittest.TestCase):
    def cli(self,args,payload=None,raw=None):
        out,err,calls=io.StringIO(),io.StringIO(),[]
        def json_source(u,p=None,**kw):
            calls.append((u,p,kw))
            return payload(len(calls)) if callable(payload) else payload
        def raw_source(u,p=None):
            calls.append((u,p,{}))
            return raw
        code=d.main(args,fetch=json_source,raw=raw_source,out=out,err=err)
        return code,json.loads(out.getvalue()) if out.getvalue() else None,err.getvalue(),calls

    @patch.dict(os.environ,{"FRED_API_KEY":"dummy"})
    def test_fred_preserves_vintage_and_missing(self):
        code,rows,_,calls=self.cli(["fred","FEDFUNDS","2020-01-01","2020-12-31","--vintage","2021-06-02"],
            {"count":1,"observations":[{"date":"2020-01-01","value":"."}]})
        self.assertEqual(code,0)
        self.assertIsNone(rows[0]["value"])
        self.assertEqual(calls[0][1]["realtime_start"],"2021-06-02")

    def test_boj_quarterly_and_null(self):
        args=["boj","CO","TK001","202401","202404"]
        result={"STATUS":200,"NEXTPOSITION":None,"RESULTSET":[
            {"SERIES_CODE":"TK001","FREQUENCY":"QUARTERLY","VALUES":{"SURVEY_DATES":[202401,202402],"VALUES":[2,None]}}]}
        code,rows,_,_=self.cli(args,result)
        self.assertEqual((code,[r["period"] for r in rows]),(0,["2024-Q1","2024-Q2"]))
        result["NEXTPOSITION"]=2
        self.assertEqual(self.cli(args,result)[0],1)
        result["NEXTPOSITION"]=None
        result["RESULTSET"][0]["VALUES"]["VALUES"]=[2]
        self.assertEqual(self.cli(args,result)[0],1)

    def test_bis_bulk_uses_monthly_and_requested_dates(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("WS_CBPOL_csv_col.csv","FREQ,REF_AREA,2023-12,2024-01,2024-01-01,2024-02\nM,KR,3.4,3.5,,\nD,JP,,,0.25,\n")
        code,rows,_,_=self.cli(["bis","ALL","M","2024-01","2024-02"],raw=b.getvalue())
        self.assertEqual(code,0)
        self.assertEqual([(r["series"],r["value"]) for r in rows],[("WS_CBPOL.M.KR","3.5")])

    def test_bis_bad_archive(self):
        self.assertEqual(self.cli(["bis","KR","M","2024-01","2024-02"],raw=b"bad")[0],1)

    def test_ecb_does_not_accept_swapped_pair(self):
        raw=b"TIME_PERIOD,OBS_VALUE,CURRENCY,CURRENCY_DENOM\n2024-01-02,0.9,EUR,USD"
        self.assertEqual(self.cli(["ecb","USD","2024-01-01","2024-01-03"],raw=raw)[0],1)

    def test_norges_100_units(self):
        raw=b"BASE_CUR:Base,QUOTE_CUR:Quote,TIME_PERIOD:Period,OBS_VALUE:Value,UNIT_MULT:Unit\nKRW: Won,NOK: Krone,2024-01-02,0.7841,2: Hundreds"
        code,rows,_,_=self.cli(["norges","KRW","2024-01-01","2024-01-03"],raw=raw)
        self.assertEqual((code,rows[0]["value"],rows[0]["unit"]),(0,"0.007841","NOK/KRW"))

    def test_ukraine_rate_per_unit(self):
        code,rows,_,_=self.cli(["nbu","USD","2024-01-01","2024-01-03"],
              [{"cc":"USD","rate":400,"rate_per_unit":40,"exchangedate":"02.01.2024"}])
        self.assertEqual((code,rows[0]["value"]),(0,"40"))

    def test_rba_column_uses_series_id(self):
        raw=b"title\nSeries ID,ANOTHER,FIRMMCRTD\n02-Jan-2024,3.8,4.35"
        code,rows,_,_=self.cli(["rba","2024-01-01","2024-01-03"],raw=raw)
        self.assertEqual((code,rows[0]["value"]),(0,"4.35"))

    def test_bcb_and_nbps_units(self):
        code,rows,_,_=self.cli(["bcb","432","2024-01-01","2024-01-03"],[{"data":"02/01/2024","valor":"11.75"}])
        self.assertEqual((code,rows[0]["unit"]),(0,"% p.a."))
        code,rows,_,_=self.cli(["nbp","EUR","2024-01-01","2024-01-03"],
                              {"code":"EUR","table":"A","rates":[{"effectiveDate":"2024-01-02","mid":"4.20"}]})
        self.assertEqual((code,rows[0]["unit"]),(0,"PLN/EUR"))

    def test_boc_does_not_fill_missing_quote(self):
        code,rows,_,_=self.cli(["boc","FXUSDCAD","2024-01-01","2024-01-03"],
                              {"seriesDetail":{"FXUSDCAD":{"label":"USD/CAD"}},"observations":[{"d":"2024-01-02"}]})
        self.assertEqual(code,0)
        self.assertIsNone(rows[0]["value"])

    def test_bcra_refuses_partial_rows(self):
        code,_,_,_=self.cli(["bcra","1","2024-01-01","2024-01-03"],
                            {"status":200,"metadata":{"resultset":{"count":1}},"results":[]})
        self.assertEqual(code,1)

    def test_imf_drops_unrequested_years_and_tracks_release(self):
        code,rows,_,calls=self.cli(["imf","NGDP_RPCH","2023","2024"],
            {"values":{"NGDP_RPCH":{"KOR":{"2023":1.5,"2024":2,"2025":4},"JPN":{"2023":1}}},
             "indicators":{"NGDP_RPCH":{"dataset":"WEO","projection-year":2026,"unit":"Annual percent change"}}})
        self.assertEqual(code,0)
        self.assertEqual([r["period"] for r in rows],["2023","2024"])
        self.assertIn("/api/v2/",calls[0][0])
        self.assertEqual(rows[0]["metadata"]["projection_year"],2026)

    @patch.dict(os.environ,{"JQUANTS_API_KEY":"synthetic"})
    def test_jquants_pagination_and_no_key_in_url(self):
        args=["jquants","8697","2024-01-01","2024-01-03"]
        def payload(n):
            return {"data":[{"Date":f"2024-01-0{n}","Code":"86970","C":"123.45","AdjC":"12.3"}],
                    "pagination_key":"cursor" if n==1 else None}
        code,rows,_,calls=self.cli(args,payload)
        self.assertEqual((code,len(rows)),(0,2))
        self.assertEqual(calls[1][1]["pagination_key"],"cursor")
        self.assertEqual(calls[0][2]["headers"]["x-api-key"],"synthetic")
        self.assertNotIn("synthetic",calls[0][0])

    @patch.dict(os.environ,{"DATA_GO_KR_API_KEY":"synthetic"})
    def test_kr_stock_preserves_unadjusted_price_and_codes(self):
        code,rows,_,calls=self.cli(["kr-stocks","005930","2024-01-01","2024-01-03"],
             {"response":{"header":{"resultCode":"00"},"body":{"totalCount":1,"items":{"item":
                  {"srtnCd":"005930","basDt":"20240102","clpr":"80000","isinCd":"KR7005930003"}}}}})
        self.assertEqual((code,rows[0]["series"],rows[0]["value"]),(0,"005930","80000"))
        self.assertEqual(rows[0]["metadata"]["price"],"unadjusted_close")
        self.assertIn("getStockPriceInfo_V3",calls[0][0])

    @patch.dict(os.environ,{"KOSIS_API_KEY":"synthetic"})
    def test_kosis_keeps_category(self):
        code,rows,_,_=self.cli(["kosis","user/101/DT_TEST","M","2"],
                 [{"TBL_ID":"DT_TEST","PRD_DE":"202402","DT":"800","C1":"11","ITM_ID":"A"}])
        self.assertEqual((code,rows[0]["metadata"]["category_codes"][0]),(0,"11"))

    def test_treasury_separates_auction_offer_and_debt_stock(self):
        d={"data":[{"record_date":"2024-01-02","tot_pub_debt_out_amt":"120000000000000.01",
                    "debt_held_public_amt":"90","intragov_hold_amt":"30"}],"meta":{"total-count":1}}
        code,rows,_,_=self.cli(["treasury","debt","2024-01-01","2024-01-03"],d)
        self.assertEqual((code,rows[0]["value"]),(0,"120000000000000.01"))
        a={"data":[{"cusip":"123456789","auction_date":"2024-01-02","offering_amt":"12000",
                     "price_per100":"99.99","security_term":"10-Year"}],"meta":{"total-count":1}}
        code,rows,_,_=self.cli(["treasury","auctions","2024-01-01","2024-01-03"],a)
        self.assertEqual((code,rows[0]["value"],rows[0]["metadata"]["measure"]),(0,"12000","offering_amount"))

    def test_treasury_refuses_partial_page(self):
        self.assertEqual(self.cli(["treasury","auctions","2024-01-01","2024-01-03"],
                             {"data":[],"meta":{"total-count":2}})[0],1)

    def test_us_yield_xml_two_months_and_null(self):
        raw=b'<feed xmlns="urn:atom" xmlns:m="urn:meta" xmlns:d="urn:data"><entry><m:properties><d:NEW_DATE>2024-01-31T00:00:00</d:NEW_DATE><d:BC_10YEAR m:null="true"/></m:properties></entry></feed>'
        def fetch_xml(u,p):
            return raw if p["field_tdr_date_value_month"]=="202401" else raw.replace(b"01-31",b"02-01").replace(b' m:null="true"/>',b'>4.25</d:BC_10YEAR>')
        out=io.StringIO()
        code=d.main(["us-yield","10Y","2024-01-31","2024-02-01"],raw=fetch_xml,out=out)
        self.assertEqual(code,0)
        self.assertEqual([r["value"] for r in json.loads(out.getvalue())],[None,"4.25"])

    def test_jgb_no_historical_quote_is_null(self):
        raw=b"Interest Rate,,\nDate,1Y,10Y\n1974/9/24,1,-\n2024/1/9,1,0.62"
        code,rows,_,_=self.cli(["jgb","10Y","1974-01-01","2024-12-31"],raw=raw)
        self.assertEqual((code,[r["value"] for r in rows]),(0,[None,"0.62"]))

    def test_ecb_yield_requires_requested_curve(self):
        raw=b"KEY,TIME_PERIOD,OBS_VALUE\nYC.B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y,2024-01-02,2.11"
        code,rows,_,_=self.cli(["ecb-yield","10Y","2024-01-01","2024-01-03"],raw=raw)
        self.assertEqual((code,rows[0]["metadata"]["curve"]),(0,"EUR AAA government nominal spot, estimated"))
        self.assertEqual(self.cli(["ecb-yield","1Y","2024-01-01","2024-01-03"],raw=raw)[0],1)

    def test_published_catalog_csv_matches_json_renderer(self):
        from pathlib import Path
        output=io.StringIO()
        self.assertEqual(d.main(["--format","csv","catalog"],out=output),0)
        self.assertEqual(output.getvalue(),Path("sources.csv").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
