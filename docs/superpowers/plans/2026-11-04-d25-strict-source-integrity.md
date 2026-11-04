# D2.5：父归档的显式完整流校验

D2质量审查实证：ZipExtFile按申报file_size截断，能让实际2152B成员伪报152B/前缀CRC并绕过1000B上限。同一旧helper还用于B1普通归档。D2新XLSX backend已用bounded_zip修复；本批让上游来源树也获得严格校验，避免只校验叶文档。

本项是连续goal内必要修复，不扩大统计功能。复用D2经过独立复验的StrictZipReader；不复制旧数据、重写pins或默许错误。备选只修叶文档无法覆盖父归档；直接替换旧helper会改变历史重放。本批推荐显式content_version1.1。

## 契约

- API inventory(..., content_version='1.0')、CLI默认保持1.0；新--content-version1.1固定integrity backend/version。旧1.0默认输出/完整limits/成员helper规则不改，不能把旧声明称为strict1.1。
- 1.1从原登记字节重建，所有普通ZIP及Office内部成员均按实际stream EOF、CRC、实际size、本地/中央结构及累计预算校验；含未解析/不展开的二进制/自定义XML部分。
- 复用受限STORED/DEFLATED验证器；ZIP64、加密和其他方法明确不支持。不执行文件/公式/宏或联网。目录/路径/树深度/源SHA等旧防线保留。
- _tree可接受由version固定选择的成员reader；外层/内层、同归档多成员、多个根的总预算必须统一，不能每个zip重置总量。每次解压都按剩余全局预算限制，禁止先解完再发现超限。
- 新manifest1.1 validate按其固定backend重放；未知version/backend/降级字段与源篡改拒绝。旧1.0保持独立重放，文件不迁移。实际合法成员对象/节点/名字/哈希应与旧输出一致。
- reading1.1可显式读取新content1.1。D3/D4及新batch推荐新的严格父链，旧发布包继续历史版本。科学状态始终未审。

## 实施门槛

- [x] 独占worktree/owner；metadata伪报prefix/CRC/size、stored/deflated、nested/Office hidden、多个根/嵌套累计预算、截断/extra stream/local不一致、version/backend/source篡改先RED。
- [x] 实现显式版本/CLI/重放分发；严格失败不发布半成品，新out不可覆盖；valid descriptor正例通过。
- [x] 实际git archive旧1.0默认输出/历史artifact重放一致；新1.1 source tree可移根离线重建。
- [x] 原五篇V3.1真实登记及新PLOS登记，各用原limits建立新content1.1，核nodes/objects/usage及source原SHA；失败明确记录不改旧snapshot。新B2读取和迁移也验。
- [x] focused/根全量、规格→质量独立审查、开发日志及本地commit，然后回D3、D4及B，不关闭整个goal。

完整故障/修复证据保留work/v3-finish-20261104/d2-quality-*、d2-strict-*；旧漏洞版报告明确superseded，不能混用其288项通过作为最终296项严格版证据。
