# 开放数据 API 工具箱

[韩语使用指南](README.md) · [English](README.en.md) · [数据源目录](sources.json)

使用 Python 3.10+ 查询韩国 ECOS 经济统计、OpenDART 公告、美国劳工统计局数据、纽约联储有效联邦基金利率、世界银行指标和 Binance USDⓈ-M 期货行情。无需额外依赖，可输出 JSON 或 CSV。

```sh
python datahub.py catalog
python datahub.py --format csv worldbank NY.GDP.MKTP.CD 2021 2023 --country KOR
python -m unittest -v
```

ECOS 和 OpenDART 需要在本地环境中设置自己的 `ECOS_API_KEY` 和 `DART_API_KEY`，不要上传密钥。MIT 许可只适用于工具代码，不包括第三方数据。期货行情不等于股票现货行情。本工具不提供交易服务或投资建议。

全球数据见 [119 个来源的 CSV 目录](sources.csv) 和[全球数据使用指南](GLOBAL-SOURCES.md)。共有 37 个来源客户端；需要认证的服务仍需配置自己的数据访问权限和密钥。

新增 WAISOD/Waiker 客户端：`waisod-security TICKER`、`waisod-prices TICKER`、`waisod-financials TICKER`。使用本地环境变量 `WAISOD_PRODUCT_KEY` 和 `WAISOD_AUTHORIZATION`；后者原样作为 Authorization 请求头，不自动添加 Bearer 前缀。价格仅涵盖提供方返回的时间窗口，不保证完整历史。已按官方 API Viewer 和合成响应实现测试，尚未验证个人密钥的真实调用。参见[配置与数据语义](WAISOD.md)和[143 篇文档目录](WAISOD-CATALOG.md)。股票代码变更历史因未确认实际请求路径，仍为参考项。
