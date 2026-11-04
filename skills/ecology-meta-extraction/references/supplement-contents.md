# V3.1：附件内容、候选与核对

用于已经取得并通过V3.0校验的附件。输出独立的内容清单、读取快照及候选ledger，逐层保存来源和哈希。
本批支持普通/嵌套ZIP、DOCX直接body文字/物理表格和PDF布局文字。图片、OCR、任意Office格式及自动科学语义分类不在此模式。

## 1. 离线内容清单

```bash
python3 <skill-dir>/scripts/supplement_contents.py inventory work/retrieval/supplements.json --out work/contents
python3 <skill-dir>/scripts/supplement_contents.py validate work/contents/contents.json
```

登记资产必须为登记目录内的相对路径；输入使用原retrieval登记，不直接使用旧review包中跨目录的asset引用。
清单复制原登记/资产字节，物化归档节点为哈希文件名；node_id、parent_id、原成员名、record/asset、depth、SHA与bytes可追溯。
Office是文档叶子，不把其XML成员当成论文附件表。未下载记录显式skipped，未支持格式保持unsupported。

默认32MiB/member、128MiB内容检查总量、200项（含目录/Office内部项）、深度3、压缩比200；CLI显式调整但仍有硬上限。
这不是整个进程或V3来源快照的内存/大小上限。拒绝路径穿越、重复、链接、加密、CRC错误和超限；整次失败不发布半成品。
原子防覆盖发布支持macOS/Linux。所有输出目录必须全新；保留失败日志和旧输出，不覆盖后重跑。
validate从原登记字节重放整棵树，不只相信用户可编辑的node哈希；它不是防止所有来源和pin同时被替换的真实性签名。

### 内容清单版本与父归档完整流（V3.3 D2.5）

默认API `inventory(..., content_version='1.0')`及CLI继续旧1.0重放规则、limits和字节输出，不自动升级旧包。
新链推荐显式选择content1.1，再显式选择reading1.1：

```bash
python3 <skill-dir>/scripts/supplement_contents.py inventory work/retrieval/supplements.json --content-version 1.1 --out work/contents-11
python3 <skill-dir>/scripts/supplement_contents.py read work/contents-11/contents.json --reading-version 1.1 --out work/readings-11
```

新清单固定`integrity_backend=zip-stream@1.0`。所有普通/嵌套ZIP及Office内部成员（包括不解析的二进制和customXml）复用bounded_zip完整流校验：实际EOF/CRC/大小、本地与中央结构、descriptor及跨度；只支持STORED/raw-DEFLATE，ZIP64、加密及其他方法明确拒绝。
全局预算计根容器、目录、嵌套成员及Office内部项；每次解压前把全局剩余预算传入reader，多个根/同归档兄弟/嵌套归档均不重置总量。Office仍为叶节点；合法输入的nodes/objects/usage和旧1.0一致，只有版本/完整性元信息不同。
validate按保存的版本及固定backend离线重放；未知版本/backend、缺失backend、带新backend的1.0声明和源篡改拒绝。1.0历史清单不因此获得1.1严格完整流保证；如需升级，从原登记字节新建目录，保留旧快照。

## 2. 带物理定位读取

```bash
python3 <skill-dir>/scripts/supplement_contents.py read work/contents/contents.json --out work/readings
python3 <skill-dir>/scripts/supplement_contents.py validate-readings work/readings/readings.json
```

readings内复制完整contents快照，引用为内部相对路径。读取记录固定node_id/source SHA/reading_id，review初始unreviewed。
DOCX保留直接body段落、物理table/row/cell、gridSpan/vMerge/gridBefore等。索引均从1开始，不能用计算grid列替换物理cell，不能填充合并/空格；DOCX没有渲染页码。
绘图、嵌套表、修订、其他story等给partial范围；不声称读到了其中数字。XML仅支持UTF-8及既定Word命名空间，损坏/超限有明确read_error。
PDF依赖已装pdfinfo/pdftotext（Poppler）；封面算物理p1，每页保存layout_text和1-based行，保留空白/行界。不是自动PDF表格，不做OCR/图数字化。

验证要看validated和逐节点replay_verified。缺工具、读取错误或后端版本变化不能标成validated=true；DOCX独立工作。
同版本重放核对原文/结构；不同版本的布局差异需要保留旧快照另建新版本，不能改quote只为通过匹配。

### 读取版本与显式选项（V3.3 D0/D1/D2）

不指定版本的API/CLI保持reading_version=1.0，继续冻结DOCX/PDF及CSV/TSV/XLSX的unsupported记录，旧limits和后端不变。
新1.1必须显式选择，输出固定每格式format_readers标识及完整reader_options，验证时按记录的reader版本重放；旧unsupported后端不会因后续增加格式读取而改变。

```bash
python3 <skill-dir>/scripts/supplement_contents.py read work/contents/contents.json --reading-version 1.1 --out work/readings-11
python3 <skill-dir>/scripts/supplement_contents.py read work/contents/contents.json --reading-version 1.1 --reader-options '{"csv":{"delimiter":";"}}' --out work/readings-11-semicolon
```

新建的1.1快照对CSV/TSV选择独立的delimited@1.0、XLSX选择xlsx@1.0。D0已存快照的unimplemented@1.0继续精确重放旧unsupported结果，不能把unsupported验证成功当作已读到单元格。
选项对象只接受csv/tsv/xlsx，CSV默认逗号、TSV默认TAB，UTF-8及可选BOM固定为encoding=utf-8-sig，XLSX固定encoding=utf-8、formulas=preserve_only、external_relationships=record_only；旧unimplemented@1.0快照仍保留空选项对象。
其他单字符分隔符必须显式指定并保存；不自动猜测，拒绝换行、NUL、双引号、未知编码/版本/选项。非UTF8、XLS/XLSM和加密格式不升级旧inventory识别，也不执行宏或公式。
原文件、读者选项和后端共同构成读取条件；不同选项应创建新目录。重放不接受不完整配置或未知reader/backend。
candidate1.0仍仅消费reading1.0；D3新增显式candidate1.1 adapter，不能直接将1.1送入旧候选流程。

### CSV/TSV原文字节定位（V3.3 D1）

仅严格UTF-8及文件起始可选BOM；CSV默认逗号，TSV默认TAB，其他单字符分隔符必须显式传入。接受CRLF、LF和CR记录结束符。整字段引号内可含分隔符和换行，双引号以两个双引号转义；非引号字段夹引号、闭合引号后有空格或其他杂字符、未闭合引号严格报read_error。这是项目受限方言，不声称完整支持所有CSV方言或RFC4180。

每份document保存records、record_count、cell_count、complete和actual limits。record从1开始，cells中的physical_cell从1开始，locator为`{kind:"delimited_cell",record:2,physical_cell:3}`。每个record和cell保留0-based/end-exclusive的raw_span、原文text/raw_text及1-based物理起止行；record另存terminator及其span。span相对于原文件字节，初始BOM另存bom_bytes，不包含在第一个record中。原始字节仍在contents快照；record原文加terminator和初始BOM可完整重建。quoted newline属于同一record，不自动成为样本。

字段解码只去外层引号并把两个双引号还原为一个；空串、空白、NA、NaN、0、001和公式样字符串保持原样，不作数值/日期/缺失值转换，不执行公式。空物理行保存为零cells，与`""`的单个空字段不同；不删除空行，不补齐不等宽记录。blank_record、record_width_mismatch及duplicate_first_record_text只给定位警告，complete=true仍表示原文已全部读取；第一行没有自动判作科学表头，header_interpretation=not_performed。

后端预算独立固定在`reader_limits["delimited@1.0"]`以及document.limits；旧顶层limits与旧backend键不扩展。默认max_bytes=32MiB、max_records=100000、max_cells=250000、max_field_bytes=1MiB；硬上限分别为128MiB、1000000、1000000、16MiB。单字段字节含外层及转义引号。读取文件前检查大小，解析时在添加记录/字段前检查数量，在处理字段时检查长度；越限整份read_error、complete=false、records清空，不发布貌似完整的截断结果。不修改csv.field_size_limit进程全局设置。inventory预算仍独立适用；多个文件使用相同配置，每文件分别计数。

```bash
python3 <skill-dir>/scripts/supplement_contents.py read work/contents/contents.json --reading-version 1.1 --delimited-limits '{"max_cells":200000,"max_field_bytes":2097152}' --out work/readings-11-bounded
```

D1只发布JSON读取快照，没有CSV/TSV文本导出，不改写公式样原文本；未来若增加表格导出须独立做公式注入防护。原文件、options、reader_limits、raw_span/text或backend变更均不能沿用旧重放结论。候选与科学语义adapter属于后续D3。


### XLSX实际格读取（V3.3 D2）

`xlsx@1.0`只读普通Transitional XLSX的必要UTF-8 XML：包content types/关系、workbook、实际worksheet、sharedStrings及styles。不是完整OOXML或Excel显示引擎，不支持Strict命名空间、XLS、宏工作簿、加密或公式计算。所有ZIP成员均先检查路径/重复/链接/加密/声明大小/压缩比，通过独立bounded_zip reader核本地header与central的name/flags/method/size/CRC一致、header/data/descriptor跨度无重叠；仅支持STORED及raw-DEFLATE，ZIP64/其他压缩或flags明确拒绝。STORED要求压缩/解压大小相等；DEFLATE须实际到stream EOF且没有unused/unconsumed尾部、额外压缩流或声明压缩范围内未读字节。数据descriptor支持有/无签名形式并核size/CRC。本地及实际解压大小/CRC均核验，不依赖ZipExtFile对声明uncompressed size裁切后的前缀。每次输出上限取member/total/ratio/声明size剩余预算的最小值加1以检测越限，实际bytes逐块累计，不先完整解压再判总量。不解包到磁盘、不打开外链。其他部分只检查原字节完整性，以`unread_parts`/`unread_scope`保留；例如UTF-16 customXml不作为格内容解析。核心必要XML仍严格拒绝非UTF8、DTD/entity/NUL、坏引用、未知类型、重复sheet/row/cell/关系身份和越限。一个源文件失败时status=read_error、complete=false、sheets/scope清空，不能把截断结果称完整。

worksheet通过原sheetId、关系ID及实际target part绑定，sheetId不等于列表序号或sheetN文件后缀。`sheets[].sheet_id/name/part/relationship_id/state`保留实际身份；rows只含实际row，cells只含实际A1地址。不存在格不创建；实际`<c/>`与`<v/>`的raw_value分别为null与空串。合并仅保存`{range,anchor}`，不把anchor数字复制到其他格。隐藏/veryHidden sheet、隐藏行及列范围保留，不删除或展开列网格。

每个cell保存`storage_type`（n/s/str/inlineStr/b/e/d）、`raw_value`（v原文）、`raw_numeric`（仅n的完整存储lexeme）、解析`text`、shared_string_index、formula（原文本/属性）、cached_value（原v/类型/解析text）、style和numeric_eligible。shared/inline字符串只串接直接t及r/t，保留空白，不混入rPh注音；s的索引不是数字测量，即使解析text为"12"仍不具数值资格。公式不重算，formula与cache分开保存且numeric_eligible=false；bool/error/date/blank也为false。locator为`{kind:"xlsx_cell",sheet_id:"42",cell:"C5",value_source:"stored_numeric"}`；value_source区分stored_numeric/resolved_text/formula，cache另保留供后续显式cached_value定位，不等于已验证作者值。

workbook.date1904与cell style index/numFmtId/原custom formatCode/xf属性分别保存；不把日期序列转日期，不作百分数、单位、缩放、显示舍入或区域设置推断。已知内建日期格式不具数值资格；所有custom/未知格式保守needs_review=true且numeric_eligible=false。若cell没有显式s但存在适用row s或column style，保留style.context且保守需复核；xfId引用基格式与本地格式不同也不猜继承。重叠列定义属于受限reader不支持范围并拒绝。conditional formatting等非格功能列警告/未读scope，不能从成功物理读取推导显示值或科学单位。数字资格仅为物理存储边界，仍不证明mean、n、独立实验、单位或作者统计身份；不自动汇总原始样本。

后端独立完整预算固定在`reader_limits["xlsx@1.0"]`及document.limits。默认/硬上限为：max_bytes 32/128MiB、max_member_bytes 32/128MiB、max_total_bytes 128/512MiB、max_files 200/10000、max_ratio 200/10000、max_xml_bytes 32/128MiB、max_xml_nodes 1000000/2000000、max_xml_depth 128/512、max_sheets 100/1000、max_rows 100000/1000000、max_cells 250000/1000000、max_strings 250000/1000000、max_string_bytes 1/16MiB、max_total_string_bytes 32/128MiB。XML bytes/nodes计所有必要解析parts累计，depth计每part；rows/cells计所有sheets累计；字符串数/字节计源shared条目、每次shared解析展开、inline/直接字符串、公式文本，防止小shared表经大量引用膨胀。它不是序列化JSON的精确字节上限，固定重复元数据仍受格/XML/包预算约束。预算配置本身须完整可重放、正整数且不得超过硬上限；旧1.0顶层limits、旧1.1 backend limits/空XLSX options不扩展。

```bash
python3 <skill-dir>/scripts/supplement_contents.py read work/contents/contents.json --reading-version 1.1 --xlsx-limits '{"max_cells":200000,"max_strings":250000}' --out work/readings-11-xlsx
```

格式依据于2026-11-04核验的主来源页面：[ECMA-376版本与分Part](https://ecma-international.org/publications-and-standards/standards/ecma-376/)、[Workbook/worksheet关系结构](https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/structure-of-a-spreadsheetml-document)、[实际格查询与类型](https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/how-to-retrieve-the-values-of-cells-in-a-spreadsheet)、[CellValues类型](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.cellvalues?view=openxml-3.0.1)、[shared/rich字符串](https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/working-with-the-shared-string-table)、[公式与缓存](https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/working-with-formulas)、[合并range](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.mergecell?view=openxml-3.0.1)、[date1904](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.workbookproperties.date1904?view=openxml-3.0.1)、[number format](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.numberingformat?view=openxml-3.0.1)、[隐藏sheet](https://learn.microsoft.com/en-us/office/open-xml/spreadsheet/how-to-retrieve-a-list-of-the-hidden-worksheets-in-a-spreadsheet)、[Row属性](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.row)、[Column属性](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.column?view=openxml-3.0.1)、[Cell属性](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.spreadsheet.cell)。ZIP依据另核[PKWARE APPNOTE 6.3.10](https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT)的4.3.7/4.3.9本地header/descriptor，以及[Python zlib](https://docs.python.org/3/library/zlib.html)的eof/unused_data/unconsumed_tail/max_length，核验日期同为2026-11-04；仅实现上述受限压缩范围。ECMA页面仅核版本入口，未声称通读完整标准；SDK元素页面不是实现全部标准的证明。拒绝歧义/越限、保守格式资格及不联网是项目规则。合成fixtures按这些受限规则构造，不能冒充真实附件验收。


## 3. 原文约束候选

```bash
python3 <skill-dir>/scripts/supplement_candidates.py init work/readings/readings.json --out work/candidates
```

init只生成带完整readings快照的空草稿。由读者阅读后填写candidates.json的coverage、candidates和mappings；不自动识别统计量。
首次填写可参照[完整模拟候选/映射JSON](candidate-example.md)，仅借用结构，不能照抄其数值、ID、出处或复核状态。
每个B2节点恰有coverage，状态为pending/no_target_summary/wrong_statistic_for_target/candidates_recorded/needs_visual_review，写reason和review。
“文字/数值表无目标摘要，但图未数字化”与“文件未读”要分开，不能由没有匹配关键词断言论文没有数据。

候选结构的关键字段：

| 字段 | 填写约束 |
|---|---|
| candidate_id、node_id、document_sha256、reading_id | 由固定B2读取定位，不可用另一附件同名文件替代 |
| role | group_summary/central_unknown/raw_observation/correlation/model_statistic/loading/sequence/other；相关r、PCA载荷、df、序列不是组均值 |
| summary_kind、dispersion_kind | mean/median/unknown；SD/SE/CI/unknown/none。typed mean/SD/SE限直接local角色证据，不能从跨对象图注自动提升 |
| raw_text、evidence | 保存原转录及精确原文；语义解释仍需review。evidence_id、source身份、scope(local/cross_object)、ref和quote均必需 |
| fields | 全部context和numeric字段都要有value/status/reason/evidence，缺值null；status为reported/not_reported/unclear |
| review | unreviewed/source_checked/human_reviewed；已检查者必须真实署名，不能把AI改成人工复核 |

context字段：outcome、group、timepoint、unit、soil_layer、sampling_depth、temperature、incubation_temperature。
numeric字段：central、plus_minus、mean、sd、se、n、design_n、sampled_n、analysed_n。
不明±只填plus_minus，不明中心身份只填central；mean/sd/se继续null。相应中心/mean和±/typed误差同时填写时数值必须一致。
n只复制analysed_n；已报计数另有count_unit/scope，不能把design_n或混样芯数当analysis n。
若仅见n=3但层级/单位/范围不明，将原计数保留在raw_text、原文证据与null字段reason中，不强行归入某一层级。

证据ref可为`{kind:"docx_cell",table:1,row:2,physical_cell:3}`、`{kind:"docx_block",body_child_index:4}`或`{kind:"pdf",page:5,line_start:11,line_end:11}`。
PDF行号是页内行，不是全文行；远处caption/header/值分别引用短quote。跨对象解释单列cross_object，不作为local数值/角色证据。
reported numeric还需token：text、fragments（evidence_id/start/end，字符切片从0开始，end不包含）及join_reason。
token必须覆盖原物理来源里的完整数字（支持ASCII十进制/e计数及字母后缀），不可裁掉位数、符号或指数；重复quote需quote_start明确出现位置（ref定位文字中的0-based字符偏移）。
复杂数字格式不猜测换算。跨行拼接用精确片段，并写join_reason与visual_review(status/reviewer/reason)；保留原行，不能通用删除数字内空白。
typed mean/sd/se另需role_evidence指向local的明确mean/SE/SD文字；这些词的匹配不是统计语义证明。

```bash
python3 <skill-dir>/scripts/supplement_candidates.py validate work/candidates/candidates.json
python3 <skill-dir>/scripts/supplement_candidates.py compare work/candidates/candidates.json --linkage work/linkage.json --out work/crosscheck
```

linked mapping需显式observation/source/group、study/comparison/timepoint、outcome/unit及正文已报分层、reason/evidence/review。
target_content_sha256由模块同名函数计算，仅去除extraction.sources[].path，保留数据/问题/复核状态。移动路径不会失效，改科学内容会失效。
已知组/时点/单位/土层不符拒绝；一方已知另一方未知不可比。outcome别名需解释和证据，不证明TC=SOC或DNA=MBC。
不确定候选用unresolved/excluded及null observation_id；未填mapping也会派生未处理记录，不自动连接。
图形对照必须指定现有已绑定同一观测的figure_id/group，图值保持estimated，误差逐侧比较；未知单位/误差角色不当作SD/SE。
crosscheck为派生equal/different/missing/incomparable，保留双方值及理由，不覆盖/平均/转换。equal只是精确数值相等，不是科学一致或独立性证明。

### Candidate 1.1：表格locator与显式来源

默认 `init_candidates(readings, out)` / CLI 继续candidate1.0；历史artifact、hash、DOCX/PDF位置及token规则不变。使用表格必须显式选择新版本：

```bash
python3 <skill-dir>/scripts/supplement_candidates.py init work/readings-11/readings.json --candidate-version 1.1 --out work/candidates-11
python3 <skill-dir>/scripts/supplement_candidates.py validate work/candidates-11/candidates.json
```

candidate1.1只接受reading1.1且父content必须为1.1、`integrity_backend=zip-stream@1.0`。旧reading1.1/content1.0不能获得严格父归档保证；从原登记另建content/reading/candidate目录，保留历史，不自动repin。`validate_candidate_version(version)`检查显式1.0/1.1 dispatch，`validate_candidates(path)`按artifact声明分发并完整重放来源。

`candidate_locations.resolve_location(reading_version, document, ref)`在已重放document上返回exact `text`、`physical_context`、`numeric_eligible`、`source_kind`。它本身不读源文件，调用者不能用可编辑document替代来源重放。新ref为：

- CSV/TSV：`{"kind":"delimited_cell","record":2,"physical_cell":3}`，两个坐标必须是1-based整数，实际物理record/cell，不填缺格或把quoted newline作新record。context保留完整cell、原record文本及原字节span。
- XLSX：`{"kind":"xlsx_cell","sheet_id":"42","cell":"C5","value_source":"stored_numeric"}`。sheet_id是实际字符串身份，不能用序号或sheet名替代；实际A1格必须存在。source必须匹配实际格；shared string索引不作为测量数。`resolved_text`可引用标签，`formula`引用公式原文本，`cached_value`仅显式引用存在的缓存；三者都不可作为reported numeric。context保留实际sheet名/part、完整cell和merge范围。

CSV/TSV仅完整ASCII标量数字lexeme具有数值资格；NA/NaN/空/标签/公式样字符串不自动推断成值。XLSX只有无公式、无日期/未知style警告的n型实际存储数值可用；bool/error/date/blank、字符串即使text是数字、formula/cache及merge覆盖非anchor的已存储格均不可作为数值。不存在格和merge扩展格拒绝。百分数/单位/区域显示不转换，数值资格不证明科学含义。

reported numeric的token必须保留实际物理格的完整lexeme；不能裁10为1、丢符号/指数/Unicode负号，也不能把不同格/不同数值lexeme串成新数。新表格scalar还必须与一个完整格的原numeric文本完全相同，重复同一slice也不能生成新值；visual join声明不能越过此边界。同一组mean与SD在不同列时各字段独立引用其完整格。旧DOCX/PDF的人工跨行join规则按1.0保留。

local证据必须来自同一document，XLSX还须来自同一worksheet；其他sheet的说明可标为cross_object保留，不能充当local numeric或typed角色证据。mean/SD/SE继续要求group_summary及local明确role words；1.1的analysed_n/n也要求group_summary和独立local计数角色证据，不能把raw/model行数作为组摘要分析n。header、unit与值分别引用实际格，不从列顺序猜测单位；未知单位/含义保留null及reason。role是读者声明，字符串匹配不证明统计身份或独立性。

每个reported numeric必须在candidate或该field显式声明canonical `value_origin`：`author_direct`、`digitized_estimate`、`researcher_interpretation`。两层同时声明须一致；不接受旧alias作新版本缺省，不触发R2的legacy author_direct兜底。后两种origin仍留sidecar，不进入V1 reported。numeric、role、worksheet及physical内部flags均由resolver覆盖，不信任可编辑evidence的`_internal`键。

validate输出reading_scope、warnings、candidate_roles及待审说明；包首页显示版本、scope、角色与未审状态。R1/init/record/reduce及R2/materialize/export复用新候选的实际source链；V1 evidence保留JSON locator，CSV/XLSX不伪造PDF page。字段与mapping双accept、Decimal保值、n别名、AI/human及移根重放规则不变。无实际人审时human_confirmed字段视图为空；raw_observation可保留central转录和excluded/unresolved处置，但不能链接为组摘要或自动汇总。

## 4. 接入已有附件绑定

```bash
python3 <skill-dir>/scripts/review_bundle.py add-candidates work/linkage-v3.json work/candidates/candidates.json \
  --source-id PDF --reason '已核对同论文来源与研究范围；候选保留未决项' \
  --reviewer '实际agent或研究者' --out work/linkage-v31.json
python3 <skill-dir>/scripts/review_bundle.py build work/linkage-v31.json --out work/review-v31
```

先有同论文的add-supplements绑定。候选artifact是可选引用，不改变V3.0登记的unparsed历史状态。
包保留原ZIP、成员/读取/候选来源链与重新派生对照，首页显示未读/无目标/未知±/不可比和复核入口。
原观测、图形估计、引文未决及analysis_ready=false保留；有新的附件数字也不自动解决旧问题。
移动整包后用包内linkage.json再次build到新目录，检查包内文件SHA和新报告。正式meta仍需研究者确认数据角色、单位、实际分析n和统计依赖。
