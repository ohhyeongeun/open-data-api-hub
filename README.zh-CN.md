# 开放数据 API 工具箱

[韩语使用指南](README.md) · [English](README.en.md) · [访问与实际查询分类](ACCESS.md) · [数据源目录](sources.json)

使用 Python 3.10+ 查询韩国 ECOS 经济统计、OpenDART 公告、美国劳工统计局数据、纽约联储有效联邦基金利率、世界银行指标和 Binance USDⓈ-M 期货行情。无需额外依赖，可输出 JSON 或 CSV。

```sh
python datahub.py catalog
python datahub.py --format csv worldbank NY.GDP.MKTP.CD 2021 2023 --country KOR
python -m unittest -v
```

ECOS 和 OpenDART 需要在本地环境中设置自己的 `ECOS_API_KEY` 和 `DART_API_KEY`，不要上传密钥。MIT 许可只适用于工具代码，不包括第三方数据。期货行情不等于股票现货行情。本工具不提供交易服务或投资建议。

[金融机构指南](INSTITUTIONS.md) · [152 个订阅源](financial_feeds.opml)

全球数据见 [192 个条目的 CSV 目录](sources.csv) 和[全球数据使用指南](GLOBAL-SOURCES.md)。共有 53 个客户端命令；需要认证的服务仍需配置自己的数据访问权限和密钥。

另行区分访问条件和实际查询结果：23 个金融/宏观经济远程客户端无需个人密钥，11 个需要个人设置；官方发布/日程元数据 1 个、新闻 1 个、计算成本 2 个和本地历史资料 1 个单独分类。[实际查询记录](access_checks.json)只保存检查时间、示例命令、状态、行数和数据期间，不保存返回的市场数据。空响应、查询失败和仅文档参考项均不算验证成功；参考项缺少认证信息也不等于无需密钥。

2026-12-28 15:20 KST 的首次检查中，原有 22 个金融客户端的 23 个示例请求均最终返回有效数值。21 个客户端首次成功，挪威央行在连接失败或超时后进行一次限定复查并成功。首次失败仍保存在报告中，并通过 `availability.prior_failure` 标明。11 个需要个人设置的客户端未进行认证调用。

```sh
python datahub.py catalog --access no-key --scope finance --verified
python datahub.py catalog --access personal-setup
python datahub.py catalog --access reference
python check_access.py
python check_access.py --live --scope finance --output access_checks.local.json
```

目录过滤和未加 `--live` 的检查只读取已保存的结果，不发起网络请求。重新检查仅调用无需个人密钥的远程示例，并从子进程环境中移除已知认证变量。验证仅适用于记录的日期、示例和执行环境，不保证完整覆盖或浏览器跨域访问。所需设置和示例见 [access_profiles.json](access_profiles.json)。

新增 WAISOD/Waiker 客户端：`waisod-security TICKER`、`waisod-prices TICKER`、`waisod-financials TICKER`。使用本地环境变量 `WAISOD_PRODUCT_KEY` 和 `WAISOD_AUTHORIZATION`；后者原样作为 Authorization 请求头，不自动添加 Bearer 前缀。价格仅涵盖提供方返回的时间窗口，不保证完整历史。已按官方 API Viewer 和合成响应实现测试，尚未验证个人密钥的真实调用。参见[配置与数据语义](WAISOD.md)和[143 篇文档目录](WAISOD-CATALOG.md)。股票代码变更历史因未确认实际请求路径，仍为参考项。

## 官方金融 RSS 与 Atom

新增 11 个机构的 21 个公开订阅源，包括 3 个结构化汇率源和 18 个公告、政策、监管、日程及数据注册通知源。实际 CLI 查询返回 49 行汇率数值和 50 行元数据。程序按 XML 结构识别 RSS 1.0/RDF、RSS 2.0 与 Atom 1.0；澳洲央行公告首次因分钟精度时间格式解析失败，修正后复查成功，两次结果均保留在[查询记录](financial_feed_checks.json)中。

```sh
python datahub.py feeds --verified
python datahub.py finance-rss bok-stats --limit 3
python datahub.py finance-rss bls-cpi --limit 3
python datahub.py rss-rates boc-fx
python datahub.py rss-rates rba-fx
python datahub.py rss-rates ecb-fx-usd
```

可将 [financial_feeds.opml](financial_feeds.opml) 导入 RSS 阅读器。公告仅返回标题、链接、日期和分类，不读取正文或推断数值。BIS 包含未来公布日程；IMF SDMX 是注册变更通知。加拿大与澳洲汇率方向分别处理。NYFed POMO 返回 HTTP 503，仅作参考，不加入 OPML。完整说明见 [RSS-FEEDS.md](RSS-FEEDS.md)；`catalog --scope releases` 可单独筛选发布元数据。
