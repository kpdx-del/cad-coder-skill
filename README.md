# CAD-Coder · 机械零件工程图加强版

**CAD-Coder 面向机械专业大一、大二学生，按课程作业要求直接代绘二维 CAD 工程图。** 把任务书或参考图发给 Codex，给出已知尺寸以及老师指定的图幅和视图。遇到缺少的关键尺寸，它会先问清楚，再生成可在 CAD 中编辑的 DXF，并附上 PDF 和 PNG 供你核对。

## 从教材照片到减速箱装配图

这张一级圆柱齿轮减速器装配图，是根据教材图 2-1 的照片复绘的。下图是修订 08。下载 DXF 可以在 CAD 里编辑尺寸和引出线；教材未给出整机的全部制造尺寸，因此保留原图标注，按示意布局绘制。

![一级圆柱齿轮减速器装配图，修订 08](replicas/revision-08/完整减速箱_修订08_审阅版.png)

[下载可编辑 DXF](replicas/revision-08/完整减速箱_修订08_审阅版.dxf) · [放大查看整张 PDF](replicas/revision-08/完整减速箱_修订08_审阅版.pdf)

### 这张图是怎么改出来的？

1. **修订 06 · 先确认配合标的是哪两个零件。** φ100H7/f9 表示箱体孔与轴承盖 14 止口的配合。把文字移到剖面外，尺寸界线仍接在止口轮廓上，读图时能顺着两个箭头找到配合面。[看止口局部](replicas/revision-06/止口配合_局部.png)
2. **修订 07 · 补全轴端整圈倒角的投影。** 上一版轴端只画出了两侧斜边，漏了倒角锥面与轴圆柱面的交线。补画这条交线的投影，并在开口键 16 遮挡处断开，留下两段可见实线。[看轴端局部](replicas/revision-07/倒角局部.png)
3. **修订 08 · 对照教材，重新画齿轮啮合区。** 修订 07 的几条竖线挤在一起。确认左边属于大齿轮 12 的齿顶、右边属于小齿轮 5 的齿顶后，补齐上下两条边，保留中间的点画线。只去掉窄矩形内部的剖面线，上下两侧被剖到的材料仍画剖面线。

| 修订 07 · 看中间挤在一起的竖线 | 修订 08 · 看闭合窄矩形和两侧剖面 |
| --- | --- |
| ![修订 07 齿轮啮合区放大图](replicas/revision-07/啮合局部.png) | ![修订 08 同一啮合区放大图](replicas/revision-08/啮合局部.png) |

修订 08 保存后重新打开 DXF，逐项核对了 9 组原始尺寸，18 个应有的尺寸箭头都在。整机其他部位仍需结合教材复核。[修订记录与待核验项](replicas/revision-08/阅读说明.md) · [检查结果](replicas/revision-08/检查.json)

## 课程出图与模型选择

**模型怎么选？** 目前的同题试画还不足以给模型排出通用名次。可以先匿名比较三份阶梯轴图，重点看槽宽文字有没有压住中心线、尺寸箭头是否完整，再看作者、会话用时和 token。装配图和标注改错需要分题比较。[匿名图纸](benchmarks/codex-A1/compare.pdf) · [模型与测试记录](benchmarks/codex-A1/README.md)

课程作业可以直接说明“老师要求 A4 横向、第一角画法，只交主视图和右视图”。正式出图前确认图幅和视图，交付时核对 PDF 的物理尺寸和 DXF 中登记的视图。自动检查之后仍需看图确认投影方向、轮廓和剖切位置。[课程输入与交付检查](references/inputs.md#课程图幅与视图)

首次完整出图的本地对照中，SKF 30206 轴承剖面从 2.316 秒降到 1.873 秒，减速箱下支承从 2.501 秒降到 1.952 秒。十倍提速仍是研发目标。[测量条件和结果](benchmarks/render-performance/README.md)

[查看维护者使用的全局 AGENTS.md](docs/author-rules/AGENTS.md)，了解参数来源、出图前澄清、发布前审图和错误复盘的约定。

本仓库是 [alexzeng2014/cad-coder-skill](https://github.com/alexzeng2014/cad-coder-skill) 的二次开发版本，由 **kpdx-del** 维护，保留上游作者署名与 [MIT许可证](LICENSE) 来源（含历史 generator 快照中的 MIT `cad_support` 副本）。本项目不代表上游作者或相关论文作者的官方版本。本仓库使用 Git 保存修订历史。

基于 Python + ezdxf，提供“读取条件 → 询问缺项 → 选择标注 → 生成可编辑DXF → 检查改错 → PNG/PDF验证”工作流。支持课程模式与指定标准版本的通用工程模式。数字默认采用直体工程字体 ISOCP，中文默认采用仿宋；个别示例（如紧固件画法对照）显式改用 Times，不附带字体文件。

![输出轴零件图案例，已去除个人信息](docs/shaft-300-preview.png)

**上图是课程输出轴图的匿名展示案例，标注和设计仍需结合题目与标准复核，不能直接用于制造。** 此图展示阶梯轴、键槽、断面及公差标注；姓名、学号和日期已移除。原有合成测试及[可编辑DXF](examples/CASE-A1-feedback-revision-02/drawing.dxf)、[PDF](examples/CASE-A1-feedback-revision-02/drawing.pdf)和[生成源码](examples/CASE-A1-feedback-revision-02/source.py)仍保留。

在 [φ60 箭头对照](examples/phi60-review/README.md) 中可比较漏画两端箭头、修正和基准替代三种情况。[轴承教学样图](examples/bearing-profiles/sources.md)分别提供 SKF 30206 剖面和减速箱输出轴下支承局部的可编辑 DXF 与预览。

## 新增与修复

- 绘图前先读取已知信息，仅询问影响当前交付的缺项；区分必需、条件必需、可选和待确认设计建议。来源不足不能编造参数补成正式图，允许明确标记的已知内容草图。
- 六类专项询问/复核：轴、齿轮、轴承配合件、键/花键、螺纹、圆锥。本次不提供六套自动生成器，也不自动选材料、载荷、公差或配合。
- 六类二维零件候选索引（螺栓、螺母、垫圈、单列圆锥滚子轴承、平键、隔套）：`scripts/part_library.py` 提供 `list/search/show/check`，不加载 CAD 依赖、不下载、不自动选近似零件、不填制造参数；目录状态不等于尺寸表已核验，未核验尺寸不能标成正式尺寸库。
- ISOCP/仿宋显式样式与真实字宽测量，普通3.5 mm、偏差2.5 mm。字体缺失或字符不支持即报错。修复Ø错误填充，预览正常填充字形，ISOCP细轮廓按标注笔宽显示。
- 原生尺寸的文字/箭头独立选择；外置文字保持完整公称值及偏差，尺寸线延长到文字处。支持外置箭身朝内、教材内置箭头、反向端点与基准替代箭头。
- 倒角引线验证与真实倒角延长线共线；优先直线/一次转折。公差框默认左边中点连接，实际字宽定格宽；基准用贴边实心三角。
- 按教材第三章区分表面/导出要素连接、公共/有顺序基准、公差带前缀。剖面标注对准真正受控尺寸，避免槽深与槽宽混淆。
- 粗糙度采用所选课程版式：Ra在长横线下，方法在上，材料去除短横线不填实心三角。
- 尺寸关系检查可找出声明链中的重复独立约束与矛盾。保留功能尺寸，不自动删除最短环；公称值与极限区间分别计算。
- 整组布局与关联定位：C/D上下镜像、断面与对应剖切位置共线、名称居中，粗糙度避开剖切符号；检查文字与引线/轮廓、其他标注的线穿框和标题栏禁入。尺寸MTEXT存储真实堆叠宽度，文字整体位于水平线上方/竖直线左侧。
- 紧固件结构审图：`thread_end`/`hex_head_side` 将粗整圆与细3/4弧、外轮廓与两条投影面边以 XDATA 关联并随DXF保存；`audit_fasteners(msp)` 保存重开后能检出缺图元、粗/细角色（按有效线宽判断，实体覆盖优先、BYLAYER 取图层、BYBLOCK 走 review）、半径错误、弧角非约270°、sibling 互指断裂、重复角色、中心偏移、外轮廓未闭合或自相交、面边缺失/错位及关联断裂。只按传入 major/minor 校验，不推断产品规格；外来DXF不推断螺栓/螺母，缺关联旧图元仅提示人工复核。
- DXF/脚本/截图改错流程；结构化报告含问题、位置、依据和建议。可安全修字体到新副本，保留原文件与技术数值；复杂布局和技术含义仍需有依据地修改。

## 使用

Python 3.10+，本版接口按 ezdxf 1.4.5 验证：

```bash
python -m pip install -r requirements.txt
python examples/engineering_annotations.py out
python -m unittest discover -s tests -v
```

新图和字体修订分别选择西文与中文字体。显式传入的 `font`、`cjk_font` 优先，其次读取 `CAD_TEXT_FONT`、`CAD_CJK_FONT`。均未指定时沿用 ISOCP (`isocp___.ttf`) 和仿宋 (`simfang.ttf`)。填写字体文件名，非系统目录用 `CAD_FONT_DIRS` 指定，多个目录用系统路径分隔符。缺少指定字体或字符时会报错。渲染已有 DXF 仍尊重图内样式。

Ubuntu 没有工程字体时可用以下命令复测。字体变化会影响字宽和排版，正式交付前请换回题目指定字体重画并审图。

```bash
sudo apt-get install -y fonts-dejavu-core fonts-wqy-microhei
export CAD_TEXT_FONT=DejaVuSans.ttf CAD_CJK_FONT=wqy-microhei.ttc
python -m unittest discover -s tests -v
python examples/engineering_annotations.py out
```

### 检查与更新本机技能

在仓库根目录使用 Git 和 Python 执行以下命令。工具只跟随 [GitHub main](https://github.com/kpdx-del/cad-coder-skill/tree/main)，不会复制开发目录里的未发布改动。

```bash
python scripts/sync_skill.py --check
python scripts/sync_skill.py --update
```

默认只读检查，返回 0 表示一致，1 表示未安装或版本有差异，2 表示受阻。只有 `--update` 会安装或快进更新 `$CODEX_HOME/skills/cad-coder`（默认 `~/.codex/skills/cad-coder`）。有本机改动、未跟踪文件、独立提交、来源或分支不符时停止。旧的手工复制目录没有 Git 历史，请先对照、备份并移出 skills 目录，再首次安装。更新后核对依赖，在新会话中验证入口。

将此仓库安装到Codex skills目录后，通过 `cad-coder` 绘图或改错。主入口是 [SKILL.md](SKILL.md)，按需读取：

- [询问、参数与来源](references/inputs.md)
- [通用标注规则](references/annotation-rules.md)
- [六类专项](references/parts.md)
- [二维零件库与六类候选索引](references/part-library.md)
- [检查、尺寸链与改错](references/checking.md)
- [来源索引与核实边界](references/sources.md)
- [CAD后端（FreeCAD二维Draft导入/保存重开等）](references/cad-backends.md)
- [协作方式与Codex分工](docs/collaboration.md)

输入预检 `validate_inputs`/`assert_ready`，结构化检查 `audit_drawing`，尺寸链 `check_dimension_chain`，差值区间 `derive_difference`；既有 `audit_annotations` 仍返回字符串列表。原有辅助函数保留，新增参数均为关键字参数。

```bash
python scripts/drawing_checks.py part.dxf --spec parameters.json --report report.json
python scripts/repair_dxf.py original.dxf revised.dxf --report changes.json
python scripts/render_dxf.py part.dxf part.png
python scripts/render_dxf.py part.dxf part.pdf --paper A3 --scale 1
```

修复输出必须为未占用的新路径。repair_dxf仅自动处理字体样式；报告仍有问题时不能称全部改错完成。源截图只用于诊断，缺少尺寸时不能据比例重建。

`--scale 0.5` 表示1:2，图幅溢出明确报错。固定纸张支持 A0 至 A4，可指定横向或纵向。sheet.py 可画 A3/A4 横向或纵向装订式图框和180×56教学标题栏；固定纸张选项本身不自动画图框。已有整张图框覆盖幅面时使用 `--margin 0`，普通局部图默认10 mm页边距。

## 验证与边界

[CI 工作流](.github/workflows/ci.yml) 在推送 main、提交 PR 或手动触发时，用 Ubuntu 24.04、Python 3.10 和 3.12 检查技能元数据并跑全部测试。3.12 额外生成合成阶梯轴，在 Actions 中保留 7 天的 DXF、PNG、PDF、参数和检查报告供人工复核。可在 [Actions](https://github.com/kpdx-del/cad-coder-skill/actions/workflows/ci.yml) 核对具体提交的结果。

[阶梯轴独立用例](tests/check_demo.py) 按样例题面核对 10 个原生尺寸、19 个普通箭头的位置和 1 处基准替代，并重现历史图漏画的两条轴肩投影边。其他零件仍需按题面补充预期要素。检查报告没有错误也可能漏掉未声明的结构。

行为测试覆盖参数不足、来源追溯、未确认建议、真实字宽、内外箭头、反向端点、共享箭头、断线、长框格、教材表3-3的连接错误、尺寸链、极限区间、修订副本保护及PDF实际图幅。另执行示例，重新读取DXF并检查整图/局部。

2026-11-29发布前完整运行 **170项 unittest，通过**；含原失败/修订图、尺寸短内长外、轴肩声明投影边、偏差转义解析、OCS坐标、隐藏文字以及宽6尾线净距回归。skill quick_validate已通过。当前融合示例保存重读12个原生尺寸、24个实心普通箭头，最后PDF整图及拥挤局部均已检查；这些检查不等于全面标准合规。

历史154项测试、紧固件41项变异/几何保持及零件库18项黑盒/语义验收的范围见[原收口记录](docs/closeout-review.md)，不把旧记录冒充新版本的全部验证。

自动检查覆盖有明确特征关联的部分语义、文字/线碰撞以及已声明的布局关系；**不能验证任意DXF的全部技术含义、所有特殊图线或所有标准条文**。外来文件无关联信息时报告需复核。公差框为可编辑线/文字，不是原生TOLERANCE；未在特定CAD软件中编辑验证，不声称该软件兼容性已验证。本项目输出DXF，不是原生DWG。

尚未完成：六类候选索引的正式尺寸表未核验、不是六套自动生成器；**仍不能杜绝漏箭头、漏投影边及标注重叠，需要更多测试和数据集**；FreeCAD二维Draft导入/保存重开已验证，但GUI手工编辑及SolidWorks2023原生草图/特征树未验收。GitHub更新不代表已同步本机安装的skill。欢迎大家批评指正，并提供可复现的DXF、位图及预期结果。

课程教材只用于本地核对，仓库不附教材/课件原件。教材例图中的参数不能套入其他零件，旧标准版式与现行标准的适用性须区分。项目默认画法不等于唯一合法画法。

## 当前审阅入口

- [三组 Codex 同题测试、用量与匿名 PDF](benchmarks/codex-A1/README.md)
- [最新融合修订02：DXF、PDF、源码与右侧6净距修正](examples/CASE-A1-feedback-revision-02/)
- [两套skill同题原始结果、失败表现与用户反馈](benchmarks/skill-A1-20261129/)
- [重新检索的skill及具体可借鉴模块](references/skill-research-20261128.md)
- [P0工程示例的基准、倒角修订](examples/p0-review/engineering_annotations/)
- [CASE-A1 标注避让修订示例](examples/CASE-A1-layout-fix/)
- [完整减速箱修订08审阅资料](replicas/revision-08/)（已复核本轮指定局部，仍有其他待查项；docs/replicas为历史上传副本）
- [工程标注与紧固件示例](examples/review-20261127/)
