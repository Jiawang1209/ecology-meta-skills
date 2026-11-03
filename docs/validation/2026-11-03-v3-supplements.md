# V3.0 附件发现、下载登记与复核包接入验收

日期：2026-11-03（Asia/Shanghai）；基线`f4ea26a`。
本轮跑通现有5篇论文的附件声明/链接发现、公开文件获取登记、论文/研究关联及可移动复核包。
实际保存的是5个Europe PMC补充材料ZIP档案包；各包目录包含一个与先前观察一致的附件名。
没有解压成员、解析统计数据、运行文件或改写任何既有观测。

## 已实现

- supplements.py discover：核对原论文及JATS/HTML/text快照，提取真实href、补充材料声明、入口页和仓库accession。
  HTML相对URL按原页解析；JATS仅有本地文件名时保持未解析，不猜文件下载地址。
- fetch：逐文件公开GET、记录请求/最终URL/状态/时间，检查签名/容器目录/大小，保存SHA-256及失败响应。
  默认45秒/64MiB；指定ID可在新目录限定重试，超时上限120秒；不覆盖历史或无限重试。
- validate：完全离线检查所有assets、来源身份/覆盖、请求与状态、文件签名及档案目录匹配。
  成功必须有真实文件和一致的成功尝试；HTTP200验证码页不会计为文件。
- review_bundle.py add-supplements/build：以原正文SHA-256及显式source_id/study_ids绑定登记表，复制证据/文件到包内，
  首页显示成功、失败、来源访问问题及unparsed状态。原来源/观测、图形估计与引文审计保持原样。

附件登记独立使用supplement_version=1.0；分类保持unclassified，内容保持unparsed。
仓库入口不自动批量下载；只有accession而无原文URL时保留原标识，不制造网址。
同一原论文只选一份登记表版本，paper_id别名不能绕过重复版本检查。

## 主来源与备用路径

独立清点先从5篇的出版方、PMC和Europe PMC原始来源确认五个附件href及四个仓库accession。
当前Frontiers服务端HTML通常只有补充材料锚点/文件名，未提供可直接取得的原附件URL；
MDPI出版方返回403。PMC文章页面可提供实际href，但这些单文件GET均返回HTTP200 HTML验证页。
这些结果均保存，不绕过验证码、登录、访问限制或修改TLS配置。

经[Europe PMC官方开发文档](https://dev.europepmc.org/RestfulWebService)源代码确认，公开服务存在
`/{id}/supplementaryFiles`端点及生产/rest基址。以JATS中核实的PMCID/DOI构造该文档化端点，
作为单独archive记录，未冒充出版方单文件下载地址。
请求保留`includeInlineImage=no`参数，但所取得文档未明确说明该参数；不宣称过滤效果已普遍验证。
仅按实际返回目录登记内容；文档链接的Swagger当时返回404，也保留记录。

独立预清点、API可取性探测和CLI实时试跑各自保留。CLI输入包含已保存的原论文/JATS/文本及本轮PMC HTML快照，
还实际尝试了出版方/PMC网页，不能将缓存来源说成全部由CLI首次在线获得。
这组5篇以PMC/Europe PMC回路验证，不是跨所有出版方的抓取成功率或随机文献基准。

## 五篇结果

下表“附件名”来自主来源声明并与ZIP目录名匹配，**不是已解压原文件的格式/成员SHA验证**。

| 论文 | 附件名（目录） | 直接PMC文件链接 | 实际取得 |
|---|---|---|---|
| [PMC9606763](https://doi.org/10.3389/fmicb.2022.1015588) | Data_Sheet_1.docx | HTTP200 HTML验证页，记failed | 1个有效ZIP档案，目录名匹配 |
| [PMC12196170](https://doi.org/10.3390/microorganisms13061393) | microorganisms-13-01393-s001.zip | 同上 | 1个有效ZIP档案，内部仍为未展开的ZIP文件 |
| [PMC9226683](https://doi.org/10.3389/fmicb.2022.888121) | Table_1.docx | 同上 | 1个有效ZIP档案，目录名匹配 |
| [PMC5770617](https://doi.org/10.3389/fmicb.2017.02382) | Presentation_1.PDF | 同上 | 两次45秒超时后，档案ID单独以120秒上限重试成功 |
| [PMC9944454](https://doi.org/10.3389/fmicb.2023.1120466) | Data_Sheet_1.docx | 同上 | 1个有效ZIP档案，目录名匹配 |

五个去重单文件URL均与独立预清点相符；5份真实档案保存、签名/目录核验及整包SHA登记完成。
各ZIP恰有一个声明文件名；同名Data_Sheet_1.docx跨论文不合并。
档案SHA只证明本地保存字节完整性，服务动态生成的档案不要求与独立探测那次请求的SHA相同。
archive_memberships明确match_basis=filename_only、extracted=false，不能把目录名匹配解释为原文件内容已读取。

另外保留4个外部项目标识：PRJNA863934、PRJNA801901、PRJNA801925、PRJNA911917。
其中两项原文有具体BioProject URL，两项仅有accession且URL保持null；未下载测序项目。
附件仍未确认能否补齐均值、SD/SE、分析n或解释此前箱线图歧义，不能自动解决这些问题。

## 回归与独立审查

新增24项本地HTTP服务器/离线集成测试，无需依赖外部网站。
覆盖URL解析/去重、JATS无基址和app/uri、错误DOI/PMCID、正式服务模板、仓库与accession、
真实PDF/DOCX/ZIP目录、伪HTML/403/大小限制、重定向、篡改来源/覆盖/目录/尝试、同名不同URL、
错论文接入、别名重复、原数据不变、停止服务器后的移动重建及不覆盖历史。

独立审查和父agent检查发现的问题均先以负例复现再修复：

- 已核实的同名JATS提及不能为未核实网页的URL授权；validate与fetch都检查实际URL的身份依据。
- 不能给可读快照添加error标记后抹掉候选；已提供快照不允许被错误标记静默屏蔽。
- 成功状态、文件、请求URL/HTTP状态/媒体类型/时间和最后尝试必须一致；也不能用discovered隐藏成功尝试。
- MDPI真实JATS的app/title/uri及HTML标题上下文补齐，保留/s1入口。
- 以原正文哈希去重，避免paper_id别名重复登记同一版本。
- 排除参考文献，并收窄supplement关键词，避免将营养supplementation研究的引文误作本篇附件入口。

最终完整120项测试通过（原96+新增24）；python3 -S下75项通过、45项图像相关测试跳过。
附件代码使用标准库；原有Pillow/Poppler仍只用于相关图形/PDF能力，未安装新依赖。

## 在线试跑与最终离线复核的区别

实时试跑的原始网页、拒绝页、四篇首次成功及一篇超时/限定重试均保留。
审查修正了来源解析和登记校验后，最终登记表从这些不变的快照、取得的字节及请求历史离线重放生成；
新增/修正候选证据，不重新请求、不修改下载字节。初稿和其实现哈希另存，不能声称所有在线步骤最初就使用最终代码。
benchmarks/replay_supplement_trials.py是本轮开发验证重放工具，不是跳过来源验证的下载器。

最终五包再次核对：19条原观测及study事实、9条图形估计视图、原始引文审计逐项保持不变，
原有10组未决引文/页码事项仍存在。未将附件加入V1的已提取字段或自动提升n/资格/复核状态。
论文/研究关联可标agent source_checked，附件内容仍unparsed/unreviewed，整个包analysis_ready=false。

独立审查离线验证五个最终登记表/所有包内哈希，将五包复制改名、阻断网络后再次构建，
正文事实、图形估计及原审计结果不变；既有不合法登记表探针均被拒绝，当前审查范围无剩余实现阻断问题。
程序仍不能保证全网附件完整性、网页未来可访问性、作者链接绝不出错或科学内容正确。

## 证据与复现

[汇总](v30-20261103/summary.json)、[下载登记CSV](v30-20261103/download-register.csv)、
[仓库入口与未解析标识](v30-20261103/repository-entries.csv)、[来源访问失败](v30-20261103/source-access-failures.csv)、
[论文来源](v30-20261103/article-source-manifest.json)、[检查记录](v30-20261103/verification.json)、
[最终实现哈希](v30-20261103/implementation-hashes.json)。
原始来源、独立预清点/探测、在线初稿、限定重试和最终包均在被Git忽略的`work/v3.0-20261103/`。
最终每篇的登记表和离线重放包位于final-trials/PMCID/{registration,review-package}/，包括网页证据、失败响应和成功档案字节。
release-review-packages/PMCID/另提供可从首页直接点开的档案链接，使用相同登记字节；原始事实和估计再次核对不变。
完整论文/附件/原始网页不进入Git；公开CSV只提供来源、状态、目录及归档哈希，不能代替原资料。

```bash
# 实际资料保留后，离线检查；这一步不访问网站：
python3 skills/ecology-meta-extraction/scripts/supplements.py validate \
  work/v3.0-20261103/final-trials/PMC9944454/registration/supplements.json
python3 skills/ecology-meta-extraction/scripts/review_bundle.py build \
  work/v3.0-20261103/final-trials/PMC9944454/review-package/linkage.json --out work/v3-moved-replay
python3 -m unittest discover -s tests -v
```

下一阶段才是V3.1附件表格/数据读取：先核查文件实际内容、作者列定义与样本层级，再考虑关联到正文或核对图形估计。
