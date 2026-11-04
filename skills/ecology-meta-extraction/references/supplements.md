# V3.0：附件发现、下载登记与复核包

本版只取得并登记公开补充材料，不提取统计数据、不执行文件、不展开嵌套压缩包。
下载成功不代表内容已解析、分类正确或研究者已复核，附件不会自动写入V1作者报告值。
这是V3.0登记模式的边界；实际读取另走[V3.1内容与候选](supplement-contents.md)，保留原登记快照不改写。

## 1. 准备论文与来源

paper.json包含paper_id、doi、article_url、原正文article文件及其SHA-256，以及已取得的sources列表：

```json
{
  "paper_id": "实际PMCID或本地论文ID",
  "doi": "实际经核实的DOI",
  "article_url": "实际出版方文章URL",
  "article": {"path": "article.pdf", "sha256": "原文件SHA-256"},
  "sources": [
    {"kind": "jats", "path": "article.xml", "sha256": "XML的SHA-256", "url": "实际XML来源URL"},
    {"kind": "html", "path": "article.html", "sha256": "网页快照SHA-256", "url": "实际网页URL"}
  ],
  "additional_pages": ["其他已确认的公开文章镜像URL"]
}
```

sources支持jats/html/text；文本应说明是从哪个PDF及以何种方式获得，可填notes。
相对路径以paper.json位置为准。正文必须与将来绑定的V1来源文件相同；登记表会保存原文件哈希。
原始资料建议保存到work/，不要随代码自动发布。

```bash
python3 <skill-dir>/scripts/supplements.py discover work/paper.json --out work/supplement-discovery
```

默认尝试出版方及additional_pages，同时读取所提供的来源快照；--offline只使用已有快照。
程序检查来源DOI，服务档案包还需JATS中的PMCID一致。访问失败、HTTP403或验证码页保持记录，
不能绕过访问控制，也不能将未取得的网页标为已读。未能搜索到附件不证明论文没有附件。

只保留实际出现的链接：HTML相对href按原页面解析；JATS只有本地文件名且没有下载基址时保持unresolved，
不能猜Frontiers CDN或PMC文件路径。确切重复URL合并证据；同文件名的不同URL不直接合并。
BioProject等仓库入口与附件分开；仅有accession时保留标识和原文，URL保持未知，不猜仓库地址或下载整个测序项目。

### 显式选择来源兼容版本1.1

默认登记仍为`supplement_version: "1.0"`，旧解析、身份规则和离线重放不变。
如遇主文含独立审稿sub-article DOI或下述已观察的PLOS下载端点，另建新登记目录：

```bash
python3 <skill-dir>/scripts/supplements.py discover work/paper.json --offline \
  --supplement-version 1.1 --out work/supplement-discovery-v11
```

1.1的JATS主文身份只来自`/article/front/article-meta/article-id`中的DOI/PMCID，
不借sub-article、response等嵌套内容的ID验证主文。原链接提取逻辑继续使用，保留来源与href证据。
依据[NLM article-meta](https://jats.nlm.nih.gov/archiving/tag-library/1.3/element/article-meta.html)
及[sub-article](https://jats.nlm.nih.gov/publishing/tag-library/1.4/element/sub-article.html)的独立元数据边界，
这不是完整JATS语义解析器。

只新增识别实际观察的HTTPS主机`journals.plos.org`与`/plosone/article/file`路径，
查询参数必须恰为单个`type=supplementary`及单个`id=<已核主DOI>.sNNN`，主DOI为PLOS ONE的
`10.1371/journal.pone.<数字>`。其他路径、主机、额外/重复参数、片段或不匹配身份不据此升级为附件。
真实URL不含文件名后缀，`filename`保持null；不能据`.s001`猜XLSX或真实文件名。
文件格式仍由实际HTTP响应和字节签名核验，发现成功不代表下载成功。

manifest版本控制validate/fetch重放；fetch保留输入版本，不自动升级1.0或接受版本切换参数。
未知版本拒绝。新来源登记可由content_version1.0清单按原字节pin并离线重放，
不改旧inventory、reading或candidate数据，也不要求为旧清单补字段。

### 经核实的Europe PMC备用档案包

若原链接不可取，可在paper.json显式提供archive_service：url及documentation（path/sha256/url）。
只支持官方公开的`/europepmc/webservices/rest/{PMCID}/supplementaryFiles`路径；
documentation必须是保存的Europe PMC/EMBL-EBI主来源文档，包含该端点模板；JATS中DOI和PMCID必须一致。
服务URL由已核实的ID代入文档模板，记录为documented_service，不能冒充从出版方观察到的单文件URL。
查询参数原样登记，不保证未明确文档化的过滤效果，按实际ZIP目录判断取得了什么。

## 2. 下载到新登记表

```bash
python3 <skill-dir>/scripts/supplements.py fetch work/supplement-discovery/supplements.json \
  --out work/supplement-retrieval
python3 <skill-dir>/scripts/supplements.py validate work/supplement-retrieval/supplements.json
```

每个候选默认一次公开GET，单文件上限64MiB、超时45秒；可用--max-bytes调整大小，--timeout设1–120秒。
只重试指定记录时，用新输出目录和--id R编号，保留原失败与尝试记录；不要无限重试或覆盖旧稿。
已经成功的文件会保留，不再次请求；仓库入口/未解析文件名不自动请求。

HTTP200不等于下载成功。程序检查PDF/Office/ZIP/UTF-8文本签名及容器目录，HTML验证页、空响应、
超限、格式不符和HTTP失败不会计成成功文件。ZIP/Office只读目录元数据，不解压成员或读取其中的统计内容。
archive_memberships只表示声明文件名与目录名匹配，不证明成员字节或科学内容相同，不提供成员SHA-256。

命令退出0表示登记表已生成/验证，不表示全部候选获取成功。逐项看downloaded/failed/unresolved/not_downloaded。
assets保存路径/字节数/SHA-256；origins保存来源/访问情况；records保存原链接证据、每次请求及真实文件类型。
身份依据必须支持实际下载URL；不能用已核实的同名提及为一个未核实网页的下载地址背书。
validate离线核对文件、来源、覆盖、请求状态和目录匹配，不进行网络调用。

## 3. 绑定论文与研究并生成复核包

```bash
python3 <skill-dir>/scripts/review_bundle.py add-supplements work/linkage.json \
  work/supplement-retrieval/supplements.json --source-id PDF --study-id 实际study_id \
  --reason '经原文核对为同一论文；正文文件哈希一致；附件未解析' \
  --reviewer '实际agent或研究者' --source-checked --out work/linkage-v3.json
python3 <skill-dir>/scripts/review_bundle.py build work/linkage-v3.json --out work/review-package-v3
```

只有确实核对关联时才填--source-checked；默认unreviewed。该状态只说明论文/研究关联，
不能提升附件内容复核状态或声称human_reviewed。多个研究可重复--study-id，但都必须引用同一正文来源。
正文source_id必须与附件表的原论文文件SHA-256一致；一篇正文只选择一份登记表版本，旧版本作为历史保留。

新清单保留原图形关联并重定位路径，不改旧清单。复核包复制附件登记、来源快照、成功文件、失败响应与目录信息，
全部使用包内相对路径；首页显示成功/失败、未解析状态和登记表入口。原始观测、图形估计、样本量和引文审计不被改写。
实际读取和候选可走V3.1独立sidecar；正式研究数据仍需字段证据和研究者的科学核对，不自动填回旧观测。
