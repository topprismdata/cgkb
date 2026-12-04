# JD-KB 京东专利+论文本地知识库

建成时间: 2026-11-27。来源: 仅公开渠道(Google Patents / 期刊官网 / 作者主页公开 PDF / OpenAlex 元数据)。未绕过任何付费墙。

## 专利 (8/8, PDF+全文txt+元数据json)

| 专利号 | 标题 | PDF | 文本 |
|---|---|---|---|
| CN119202115A | 用于地址区划补全的方法、装置、设备和可读介质 | ✅ 0.9MB | ✅ desc 15.8k ch |
| CN114880412B | 地址库构建方法和装置 | ✅ 1.1MB | ✅ desc 15.5k ch |
| CN105631521A | 绘制网点服务范围的方法和装置 | ✅ 0.6MB | ✅ desc 5.7k ch |
| CN119003675A | 一种区域边界生成方法、装置、存储介质、电子设备及程序产品 | ✅ 0.7MB | ✅ desc 15.7k ch |
| CN116347346B | 一种围栏绘制方法和装置 | ✅ 0.8MB | ✅ desc 14.7k ch |
| CN110895651B | 地址标准化处理方法、装置、设备及计算机可读存储介质 | ✅ 1.0MB | ✅ desc 21.1k ch |
| CN110110950B | 生成配送路区的方法、装置及计算机可读存储介质 | ✅ 0.7MB | ✅ desc 8.0k ch |
| CN114443920B | 地址信息解析方法、装置、电子设备和计算机可读介质 | ⚠️ Google Patents 无 B 授权 PDF;已下载同族 **A 公开** PDF (`CN114443920B_granted_via_A-publication.pdf`) | ✅ desc 17.5k ch |

原始 Google Patents 页面快照在 `meta/*.html`(140-500KB 真实渲染快照,与 patents/*.txt 一致,供溯源)。

## 论文 (3 全文 + 1 BLOCKED)

| 论文 | 来源 | 状态 |
|---|---|---|
| CB-GCN《众源地理数据驱动的社区管辖范围生成》地球信息科学学报 2024-10, DOI 10.12082/dqxxkx.2024.240302 | 期刊官网直下 22.1MB | ✅ 全文 |
| Discovering Actual Delivery Locations from Mis-Annotated Couriers' Trajectories, ICDE 2022, DOI 10.1109/icde53745.2022.00307 | 作者主页 sjruan.me 公开 PDF 8.5MB | ✅ 全文 |
| POI Alias Discovery in Delivery Addresses using User Locations, SIGSPATIAL 2021 | 作者主页公开 PDF 3.9MB | ✅ 全文（标题已按原文修订——原条目与原文不一致，见 READING-NOTES.md） |
| Towards Equitable Assignment: Data-Driven Delivery Zone Partition at Last-mile Logistics, KDD 2023, DOI 10.1145/3580305.3599915 | 封闭获取(OpenAlex/S2 无 OA;ACM DL 付费墙) | ⛔ BLOCKED_FULLTEXT,官方摘要 1918ch + 元数据在 `papers/KDD2023_Towards-Equitable-Assignment/BLOCKED-metadata.json`。作者含京东在职(Tian He 等) |

## 总量

约 42MB,12 项(8 专利 + 4 论文),11 项全文可检索。

## 引用规范

- 对标引用一律给 DOI/专利号 + 本库路径;KDD 2023 只可引用其摘要级主张,标注 BLOCKED_FULLTEXT 不得转述未核实的正文细节。
- 本库为研究参考资料,专利权利归属京东等原权利人;仅用于 GoI 范围内的对标分析。
