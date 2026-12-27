# 开放数据 API 工具箱

[韩语使用指南](README.md) · [English](README.en.md) · [数据源目录](sources.json)

使用 Python 3.10+ 查询韩国 ECOS 经济统计、OpenDART 公告、美国劳工统计局数据、纽约联储有效联邦基金利率、世界银行指标和 Binance USDⓈ-M 期货行情。无需额外依赖，可输出 JSON 或 CSV。

```sh
python datahub.py catalog
python datahub.py --format csv worldbank NY.GDP.MKTP.CD 2021 2023 --country KOR
python -m unittest -v
```

ECOS 和 OpenDART 需要在本地环境中设置自己的 `ECOS_API_KEY` 和 `DART_API_KEY`，不要上传密钥。MIT 许可只适用于工具代码，不包括第三方数据。期货行情不等于股票现货行情。本工具不提供交易服务或投资建议。

全球数据见 [114 个来源的 CSV 目录](sources.csv) 和[全球数据使用指南](GLOBAL-SOURCES.md)。支持 BIS 政策利率、IMF 指标、多国央行统计、美国国债发行与债务存量、美欧日收益率，以及需要本人密钥的韩国和日本股票日线。
