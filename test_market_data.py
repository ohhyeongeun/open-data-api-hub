import argparse
import os
import unittest
from unittest.mock import patch

from datahub import DataError, azure_gpu, cftc_cot, deribit, eia_oil, hardware_ppi, twelve_equity

A=argparse.Namespace

class MarketTests(unittest.TestCase):
    def test_azure_distinguishes_payg_spot_and_windows(self):
        common={"unitOfMeasure":"1 Hour","armSkuName":"Standard_NC4as_T4_v3","armRegionName":"eastus",
                "currencyCode":"USD","productName":"VM","type":"Consumption","skuName":"T4",
                "effectiveStartDate":"2025-01-01T00:00:00Z","meterId":"m","skuId":"s","retailPrice":"0.5"}
        response={"Items":[common,dict(common,skuName="T4 Spot",skuId="spot"),
                           dict(common,productName="VM Windows",skuId="win"),
                           dict(common,type="Reservation")],"NextPageLink":None}
        result=azure_gpu(A(sku=common["armSkuName"],region="eastus"),lambda *x:response)
        self.assertEqual([r["metadata"]["tier"] for r in result],["pay-as-you-go","spot","pay-as-you-go"])
        self.assertEqual(result[2]["metadata"]["os_variant"],"windows")
        self.assertEqual(result[0]["unit"],"USD/VM-hour")

    def test_azure_rejects_off_origin_pagination(self):
        with self.assertRaisesRegex(DataError,"continuation"):
            azure_gpu(A(sku="Standard_NC4as_T4_v3",region="eastus"),
                      lambda *x:{"Items":[],"NextPageLink":"https://example.com/api/retail/prices"})

    def test_hardware_is_price_index_not_dollars(self):
        def official(url,p):
            self.assertIn("PCU334112334112",url)
            return {"status":"REQUEST_SUCCEEDED","Results":{"series":[{"seriesID":"PCU334112334112","data":[
                 {"year":"2025","period":"M11","value":"65.162"},{"year":"2025","period":"M13","value":"64"}]}]}}
        out=hardware_ppi(A(component="storage",start=2024,end=2025),official)
        self.assertEqual(len(out),1)
        self.assertTrue(out[0]["unit"].startswith("index"))

    def test_deribit_uses_explicit_quote_currency(self):
        r={"instrument_name":"BTC-27DEC26-90000-C","quote_currency":"BTC","creation_timestamp":1798369770645,"mark_price":"0.05"}
        out=deribit(A(currency="BTC",kind="option"),lambda *x:{"result":[r]})
        self.assertEqual(out[0]["unit"],"BTC")
        self.assertEqual(out[0]["metadata"]["scope"],"crypto derivatives")

    def test_cftc_report_does_not_mix_futures_and_combined(self):
        def official(url,p):
            self.assertIn("futonly_or_combined='FutOnly'",p["$where"])
            return [{"cftc_contract_market_code":"067651","futonly_or_combined":"Combined",
                     "report_date_as_yyyy_mm_dd":"2025-12-30T00:00:00","open_interest_all":"12"}]
        with self.assertRaisesRegex(DataError,"different contract or report"):
            cftc_cot(A(start="2025-12-01",end="2025-12-31",code="067651",report="futures"),official)

    @patch.dict(os.environ,{"EIA_API_KEY":"test"})
    def test_oil_enforces_crude_series_and_completeness(self):
        inp=A(start="2025-12-01",end="2025-12-31",series="brent")
        self.assertEqual(eia_oil(inp,lambda *x:{"response":{"total":0,"data":[]}}),[])
        with self.assertRaisesRegex(DataError,"incomplete"):
            eia_oil(inp,lambda *x:{"response":{"total":1,"data":[]}})

    @patch.dict(os.environ,{"TWELVE_DATA_API_KEY":"test"})
    def test_equity_key_in_header_and_quote_currency_preserved(self):
        def response(url,p,headers):
            self.assertNotIn("apikey",p)
            self.assertEqual(headers,{"Authorization":"apikey test"})
            return {"status":"ok","meta":{"symbol":"VOD","exchange":"LSE","mic_code":"XLON","type":"Common Stock","currency":"GBp"},
                    "values":[{"datetime":"2025-12-02","close":"72"}]}
        out=twelve_equity(A(start="2025-12-01",end="2025-12-31",symbol="VOD",exchange="LSE"),response)
        self.assertEqual(out[0]["unit"],"GBp")
