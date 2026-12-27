import io
import json
import unittest
import datahub as d

def item(title,url,date,category="국내"):
    return (f"<item><title>{title}</title><link>{url}</link>"
            f"<pubDate>{date}</pubDate><category>{category}</category>"
            "<description>not part of the output</description></item>")

def feed(*items):
    return ("<rss version='2.0'><channel>"+"".join(items)+"</channel></rss>").encode()

class WaedgeTests(unittest.TestCase):
    def cli(self,raw,*args):
        out,err=io.StringIO(),io.StringIO()
        calls=[]
        def source(url):
            calls.append(url)
            return raw
        code=d.main(["waedge-news",*args],raw=source,out=out,err=err)
        return code,out.getvalue(),err.getvalue(),calls

    def test_headline_metadata_only_and_utc(self):
        r=self.cli(feed(item("국내 기사","https://news.waedge.ai/a/a.html","Sun, 27 Dec 2026 18:20:22 +0900")))
        self.assertEqual((r[0],r[3]),(0,["https://news.waedge.ai/rss.xml"]))
        e=json.loads(r[1])[0]
        self.assertEqual(e["period"],"2026-12-27T09:20:22+00:00")
        self.assertIsNone(e["value"])
        self.assertEqual(e["metadata"]["title"],"국내 기사")
        self.assertNotIn("not part of the output",r[1])

    def test_dedup_latest_and_limit(self):
        url="https://news.waedge.ai/brief/kr.html"
        r=self.cli(feed(item("older",url,"Sat, 26 Dec 2026 18:20:22 +0900"),
                        item("newer",url,"Sun, 27 Dec 2026 18:20:22 +0900"),
                        item("third","https://news.waedge.ai/a/a.html","Sat, 26 Dec 2026 20:20:22 +0900")),"--limit","1")
        self.assertEqual([x["metadata"]["title"] for x in json.loads(r[1])],["newer"])

    def test_reject_external_urls_and_filter_category(self):
        day="Sun, 27 Dec 2026 18:20:22 +0900"
        r=self.cli(feed(item("foreign host","https://news.waedge.ai.bad.example/a.html",day),
                        item("off category","https://news.waedge.ai/a/other.html",day,"시장"),
                        item("domestic","https://news.waedge.ai/a/domestic.html",day,"마감 · 국내")),
                   "--category","국내")
        self.assertEqual([x["metadata"]["title"] for x in json.loads(r[1])],["domestic"])

    def test_unsafe_xml_is_rejected(self):
        r=self.cli(b'<!DOCTYPE rss [<!ENTITY invalid "inapplicable">]><rss><channel/></rss>')
        self.assertEqual(r[0],1)
        self.assertEqual(r[1],"")

    def test_limit_error_does_not_fetch(self):
        r=self.cli(b"","--limit","51")
        self.assertEqual((r[0],r[3]),(1,[]))

if __name__=="__main__":
    unittest.main()
