# CAD skill 重新检索与复用建议

核查日期：2026-11-28（America/Tijuana）。这是候选评估，不是出图质量排名或安装记录。

## 检索与证据范围

通过 skills.sh、GitHub 搜索扩大到 CAD drafting、mechanical drawing、GD&T review、DXF inspection、FreeCAD standard parts、SolidWorks drawing reconstruction。核对了12个仓库的 GitHub API 元数据及 SKILL.md 路径；重点读取7个仓库的实际 skill，并静态检查相关生成、比较、验证或建模入口脚本。固定提交见下表和旁边的来源 JSON。

当前环境没有 npx，未运行 `npx skills find`，使用网站及 GitHub 替代。skills.sh 部分页面不可访问或搜索无结果，其安装量记“未核实”，不等于0。Star为本轮 GitHub API 快照；安装量为本轮打开的 skills.sh 页面值，页面可能存在缓存。仓库 Star 属于整个项目，不能归给其中单个 skill。

没有安装或执行候选 skill、没有启动候选 MCP、没有升级 CAD 框架。以下维护日期是仓库最近 push 的 UTC 日期，不证明所读模块当天更新。许可证来自 GitHub SPDX 元数据；实际复制文件前仍须核对其文件头、依赖和完整许可条款。

## 按仓库 Star 排列的重点候选

| 仓库 / 实际 skill 路径 | 仓库 Star | 单项安装量 | 最近 push（UTC） / 许可 | 能借鉴什么、主要限制 |
|---|---:|---:|---|---|
| [text-to-cad](https://github.com/earthtojake/text-to-cad)，`skills/engineering-drawing/SKILL.md` | 27,725 | [约3.6K](https://www.skills.sh/earthtojake/text-to-cad/engineering-drawing) | 11-29 / MIT | 模型事实驱动尺寸、投影与标注行布局。工程图skill仅输出PDF，明确没有剖视/局部/辅助视图；不检查标注与图形线条相撞。适合作3D→2D对照，不替代可编辑DXF装配剖视。 |
| [CAD-Agent-Hub](https://github.com/Cai-aa/CAD-Agent-Hub)，`skills/solidworks-drawing-modeling/SKILL.md`、`skills/solidworks-cad-agent/SKILL.md` | 203 | 未核实 | 11-28 / MIT | PDF文字/矢量证据→DrawingSpec→原生SolidWorks特征图→几何读回；契合未来SW路线。需要其MCP、Python依赖及可用SW COM；不是万能截图反建，也不保证所有参考面完全关联驱动。 |
| [ai-mechanical-3dcad-design-agent](https://github.com/Milkdomeda/ai-mechanical-3dcad-design-agent)，`.agents/skills/freecad-standard-parts/SKILL.md`、`freecad-model-validation/SKILL.md` | 55 | 未核实 | 11-04 / Apache-2.0 | Fasteners/Gears/采购件来源分流、BOM与哈希、实体和安装检查。需要FreeCAD MCP、Part/OCCT及相应工作台；是三维标准件/验证，不能当二维规定画法库。 |
| [mechanical-engineering-skills](https://github.com/BaratiLab/mechanical-engineering-skills)，`skills/drawing-gdt-review/SKILL.md`、`skills/tolerance-stackup/SKILL.md` | 33 | [50 / 55](https://www.skills.sh/baratilab/mechanical-engineering-skills)（目录展示） | 11-03 / MIT | 审图问题分级、尺寸链CSV与贡献分析。ASME/ISO规则和统计假设需重新核验；不能整套当国标判错引擎。 |
| [AutoCAD-skills](https://github.com/beiming183-cloud/AutoCAD-skills)，`skills/mechanical-drafting-gbt/SKILL.md` | 24 | 未核实 | 07-19 / MIT | 装配组件归属、连接图、线型与DRC分层、输出比例和证据核查。文档规则较重；MCP接口示例并非现成能力，不能把校验仓库文档的脚本当图纸DRC。 |
| [mechanical-cad-skills](https://github.com/capwitf/mechanical-cad-skills)，`cad-visual-layout/SKILL.md`、`cad-region-compare/SKILL.md`、`cad-final-verification/SKILL.md` | 7 | 未核实 | 08-11 / MIT | 最终文件放大检查、同部位裁图与差异图、过期输出检查。最贴近漏线/重叠反馈；采用证据弱，像素分数不证明技术正确。 |
| [cad-drawings](https://github.com/numikel/cad-drawings)，`skills/cad-drawings/SKILL.md` | 2 | 未核实 | 11-02 / MIT | DXF实体指纹、语义差异、编辑副本、窄JSON报告；适合修图前后独立核对。Python/ezdxf路线较接近现有项目；DWG与真实CAD打印另需转换器或AutoCAD，通用QA不检查所有箭头/基准语义。 |

除text-to-cad外，本轮没有找到兼具高采用量、可编辑二维机械装配剖视、完整国标语义审查及本地验收证据的skill。小仓库可以有有用模块，但不能称为已经成熟可靠的解决方案。以上不是全网完整排名。

## 已读代码与最小复用位置

### 1. 先补局部对照和实体证据，不换生成后端

- `mechanical-cad-skills/cad-region-compare/scripts/compare_regions.py`：已静态读。用Pillow、NumPy，对PDF另用PyMuPDF，输出裁图、差异图、灰度/边缘指标与JSON。允许参考/候选分别裁同一部位；将两图缩到相同像素大小，**没有自动几何配准**，可能掩盖比例变化。可借鉴其证据组织；优先复用我们已有PDFium渲染，避免为裁图增添第二套PDF后端。
- `cad-drawings/skills/cad-drawings/scripts/cadlib/fingerprint.py`：已静态读，提取实体位置/类型/图层/范围/文字哈希、视口与图层属性。可借鉴“修改前后比较技术值和几何”的结构；还需审查其entities/diff模块及匿名尺寸块处理，不能现在宣称能检出全部漏箭头。
- 同库 `cad.py`、`cadlib/dxf.py`、`cadlib/qa.py`：已检查入口和相关检查代码。QA主要针对单位、图框、文本变大换行、纸张和PDF裁切；不是几何公差项目的自动正确答案。

接入成本判断：前者低至中，后者中；以现有依赖和失败样例验证后再决定复制最小模块。保留MIT来源。不得把它们的清理、覆盖或启动COM功能随检索一并执行。

### 2. 规则只取适用部分

- AutoCAD-skills：已读skill及 `scripts/validate_repo.py`。后者校验链接、文档、示例/安装结构，**不等于验证实际机械图正确**。装配按组件/连接/视图建立语义登记可以用于P1/P6；它的特定 `D:\Codex\TOOLS-INVENTORY.md` 路径及事务工具名称不能直接变成本项目的必需依赖。
- Barati：已读两个skill、GD&T清单与 `skills/tolerance-stackup/scripts/stackup.py`。脚本有不对称公差均值平移、最坏情况、RSS和Monte Carlo结构；默认normal/Cpk=1及未知分布处理不能未经数据确认用于正式结论。其公差审图正文有把规则概括成无条件要求的风险，例如形状公差与尺寸公差比较、把GD&T统一折成一维±值。先按题设标准及教材核验，不直接导入为自动判错。

接入成本：流程检查表低，技术规则核验中至高；不能因为标为GB/T/ISO就跳过标准版本核查。

### 3. 高Star项目保留为对照

`text-to-cad/packages/cad/src/cad/eng_drawing.py`：静态查看尺寸行、原生尺寸块MTEXT占用、字形宽度与堆叠偏差测量、标注重叠报告。值得借鉴完整文字包围范围的思路；其字体失败退回字符估宽、标题栏自动缩字/截断，不符合我们“不静默替字/缩字/丢内容”的要求，不能整段照搬。技能标明适用 `cad==0.11.20`，新旧接口不得混用。

当前同仓库 `skills/cad/SKILL.md` 支持二维轮廓DXF；这是切割轮廓工作流，**不能由此推断engineering-drawing能输出可编辑工程图DXF**。旧轮次PDF测试结果仅属于旧固定版本，本轮并未重跑当前版本。

### 4. 三维阶段再接入

- CAD-Agent-Hub：已读两项skill和 `MCP/DrawingModeling/server.py`。入口确实抽取PDF文字/矢量、保存来源SHA、拒绝阻塞歧义、调用原生特征图并读回范围/实体数。其 `vector_geometry` 来源和固定范围比较阈值需要按我们的数据政策收紧：矢量比例估计不能变成精确制造尺寸，验证容差必须显式有依据。本机SW COM未验收，暂不执行。
- Milkdomeda：已读标准件/验证skill，静态检查 `freecad_model_validation.py` 的报告、来源、实体及装配接口检查位置，未完整审计所有三维算法。可借鉴标准件提供者、BOM/哈希与验证状态设计；不能采用它默认20°压力角等工程参数，也不能把其库生成的三维实体当作已核验二维规定画法。Apache-2.0代码复用时另保留所需许可与NOTICE。

## 其他筛选结果

另外核对元数据与skill路径：`almightyshui/Mechanical-AI-Skill`（35 Star）、`2836048681/cad-operations-skill`（11）、`orionsheep/inkwork-mechanical-drawing`（5）、`QiuYi111/cad-skill`（1）。未完成相同深度的脚本审查，暂不优先推荐接入。`proecheng/cad-spec-gen`（11）本轮递归树未发现SKILL.md，应列为提示/工具流程，不冒充可安装skill。

扩展检索还发现 `dnviti/artcraft-skills/cadcraft-drawings`、`wuyuanjiang1/drawing-to-dxf`、`kasc0206/dwg-reader-skill` 等入口，尚未核查固定版本/许可/新鲜Star，不纳入已核实排序。架构示意图、动效“dimensional drawing”、渲染器和MCP本体也不能混作机械出图skill。FreeCAD TechDraw、OmniCAD及各CAD MCP继续单列为工具，见HANDOFF。

## 建议下一步与公平测试

1. **P1优先**：保留cad-coder生成器，用“实体重读/技术值差异＋同部位局部图＋人工语义审查”组合处理已知错误。直接验证旧失败的基准悬空、缺箭头、文字压线、缺倒角投影和不闭合啮合矩形；不要先安装整套skill。
2. **规则补充**：按需借鉴AutoCAD-skills的组件归属与视图计划；标准仍以题设/已核实国标和教材为准。
3. **单独对照**：固定Codex模型、完整题面、版本、预算和修图机会，比较现有skill与text-to-cad工程图（接受PDF-only）。原生输出能力分别标注，结果匿名给用户看。
4. **组合消融**：基础skill、加规则、加独立审查、两者都加分别测试；记录真实时间/token，不能只比较最后成功图而忽略返工。
5. **后续三维**：先用一件有完整尺寸的零件验证FreeCAD库与SW证据→特征图链，再扩展装配。当前二维阶段不新增大框架。

本次仅更新检索证据和项目交接。没有执行候选脚本，没有新增出图能力，没有上传教材、下载源码快照或本轮图纸到GitHub。
