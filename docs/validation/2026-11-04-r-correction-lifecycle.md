# R更正闭环：显式新候选、重新接受和新版本导出

日期：2026-11-04。本批工程验收通过，完整V3连续goal仍active。此批仅使用明确synthetic工程资料，不声称真实论文存在错误，也没有实际人审或科学准确率。

原review1.0的proposal只验证延期及不覆盖，不能证明完整更正。新显式review1.1入口创建一个字段的更正ledger，绑定不可变predecessor完整闭包、新候选及old-current-accepted决定。默认review1.0的严格字段、head和输出字节保留；新版本按已保存版本重放，未知版本拒绝。

更正字段初始未审；proposal明确引用旧决定和新候选，保持deferred。新field accept必须同时指定本地supersedes和完整跨版本旧决定引用，再由独立fresh mapping accept满足现有双接受门槛。旧批准、actor及确认不继承；1.1人工receipt必须绑定新input fingerprint，即使candidate ID相同也不能复用旧确认。

同一更正字段只作用于指定mapping。另一个mapping即使fresh accept也不能借此改写另一观测或携带该old-ref。逻辑对象验证核paper/article/DOI、field和study/observation/group/time/comparison/context/strata；仅ID或reviewer说明改名不算数据更正，比较实际source SHA、物理证据位置、token/text/span和数值。当前范围为同article SHA、一个字段，最多16级前版本；不做自动身份迁移。

保留的合成流程包含七个可独立重放产品：old10、proposal零应用、field-only零应用、new12、JSON导出、CSV导出、human空视图。每一版经实际source→reading→candidate及review/materialize/export API生成，旧原件/候选/版本不覆盖。R2 fields/lineage带新accept、旧引用和新candidate pin，并由validator重新派生；B1需要显式old+new consumed source pins，B3只索引当前candidate及既有base/provisional视图，不因前版本增加科学观测。

新增22项测试覆盖全数值流程、缺/错引用与绕过、独立有效跨对象反例、多mapping范围、精确旧receipt复用拒绝、metadata-only no-op、过期/还原/篡改、真move闭包、基于Git967101f独立实现的默认1.0字节对照及B1/B3整合。主流程已用集成代码重放上述七产品；原923历史、33冻结、145准备/来源及六项十篇准备文件无差异，计数交叠不合计。

最终owner正常全量435项通过（192.340秒），root集成全量435项通过（192.870秒）、无可选依赖新增22项通过（30.477秒，无跳过）。独立规格与质量增量复审均PASS，所审八文件在验证期间哈希/字节一致；skill结构检查通过。

原首轮433项绿色结果和质量CHANGES_REQUIRED保留。质量审查独立发现两项定位问题：ref无关额外标签会被误当物理变化，真实第二quote occurrence却被忽略。最小修复只规范化resolver消费的定位键，并使用实际重放的quote offsets/physical text；缺省与显式相同位置仍判no-op。原缺陷脚本、独立反例和新增测试复跑通过，再次完整回归后才接受。Python离线/原路径guard为可信代码instrumentation，依赖兼容运行时，不宣称OS沙箱。

机器摘要见[summary.json](r-correction-20261104/summary.json)。默认1.0路径及B1/B3生产未改；新增helper单独负责更正关系。

完整RED、初轮失败/已取代测试、freeze、合成阶段产物、输入哈希和审查保留在私有`work/v3-finish-20261104/`及其隔离owner tree，公开仓库只保存代码、去内容记录及范围说明。之后直接继续十篇实际jobs、B4评价/人工材料包、B5/F；实际H与独立数值参考仍pending。
