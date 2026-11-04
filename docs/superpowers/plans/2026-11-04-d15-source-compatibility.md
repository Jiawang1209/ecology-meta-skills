# D1.5：真实来源兼容修复（连续V3的必要补充批次）

起点a04ab1c。真实DEV PLOS来源审计发现两个可复现缺口：JATS混收主文和sub-article DOI；实际已观察的无扩展名补充下载路由仅被识别为landing，fetch未执行。原失败及HTTP200独立原字节保留在work/v3-finish-20261104/d4-publisher-source。

采用systematic-debugging：已核真实源/错误/调用边界，先失败测试，再最小版本化修复。不是手改登记或来源凑验收。现有连续goal已授权必要修复、版本兼容与逐批测试/提交；本项属于真实XLSX链的前置，不扩大统计范围。

备选：只用独立格式读取可证明XLSX格式但不能验完整附件链；直接改旧parser会改变已保存1.0记录；推荐显式新supplement_version1.1，保留1.0原分发/默认行为。

## 契约

- discover默认1.0不变；新参数/CLI显式选择1.1，版本进入manifest并控制离线验证、fetch授权和PMCID核验。未知版本拒绝，fetch不自动升级。
- 1.1 JATS仅主article/front/article-meta/article-id证明主DOI/PMCID；sub-article/response有自己的身份，不借其ID批准主文。附件link来源仍可回查，嵌套内容不能替主文授权。
- 1.1仅对真实已观察的journals.plos.org、严格已知/plosone/article/file路由、type=supplementary及与已核主DOI匹配的supplement ID标为可fetch附件。不猜文件名/后缀，不把一般landing/repository自动下载，不绕过实际响应/字节验签。
- 保留origin/HREF/文章身份与真实HTTP下载记录；1.0旧landing和失败登记在1.0规则下继续可重放。inventory/readings/候选旧版本字节不改。

参考：[NLM主文article-meta](https://jats.nlm.nih.gov/archiving/tag-library/1.3/element/article-meta.html)、[独立sub-article元数据](https://jats.nlm.nih.gov/publishing/tag-library/1.4/element/sub-article.html)；本轮已web查证，仅据此界定身份范围，不声称完整JATS解析。PLOS路由规则来自实际publisher HTML与成功原请求，不泛化到其他出版社。

## 实施与门槛

- [x] 独占worktree/owner；旧1.0兼容、nested DOI/PMCID、wrong owner DOI/route/query、CLI未知version先RED；加入manifest1.1严格分发而非覆写旧函数。
- [x] 原真实来源1.1 discover成功；新fetch一次公开已观察URL得到真实资产，失败如实保留，不把历史独立GET伪装新下载。
- [x] focused/旧回归/主流程全量，spec→quality独立审查、原source SHA、旧1.0 registry重放、日志和单独commit。
- [x] 回到D2 XLSX；D3/D4仍需数据读取/候选及格式验收，不用本批登记成功替代。

执行范围：本批端点适配仅PLOS ONE；其他journal/API仍保持原处理，不声称通用PLOS API支持。真实新来源已形成1个unread XLSX节点；其他12 records仍未下载/跳过。
