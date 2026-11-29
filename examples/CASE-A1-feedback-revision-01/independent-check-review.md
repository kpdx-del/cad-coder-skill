# 显式布局检查独立审查

审查日期：2026-11-29。独立复跑者为主代理另行安排的替代审查代理，未冒称 GPT-6.2 Astra。只审查 `scripts/layout_checks.py`、`tests/test_layout_checks.py` 的三个显式检查，并只读原失败图和原 01 源码；未修改仓库、绘图源码或原图，未安装依赖，未重生成原图，未渲染或声称完成视觉验收。

## 首轮结论（修复前历史记录，当前状态见文末复核）

现有 5 个回归测试通过，原图左侧 7 比 40 更外及两处轴肩缺边均被正确报告。发现 1 项可复现 P2 缺陷：LWPOLYLINE 使用 OCS 坐标却直接与声明线段比较，导致非默认 extrusion 的二维折线既漏报又误报。对于当前默认 +Z 平面生成图，以下定向反例中未发现额外失败。三个检查不能称为全面碰撞检查、投影自动识别或 PDF 偏差可见性验收。

## [P2，已修复并独立复核] LWPOLYLINE 坐标系未转换，错误轮廓可通过

位置：`D:/codex/cad-release-review-1128/scripts/layout_checks.py:73`、`:77`。

可复现输入：

```python
p = m.add_lwpolyline([(1, 0), (5, 0)],
                    dxfattribs={'extrusion': (0, 0, -1)})
```

`p.virtual_entities()` 给出的实际 WCS 直线为 `(-1,0,0) → (-5,0,0)`。这仍是 XY 平面内的直线，不依赖三维投影推断。当前结果：

- 声明需要 `(1,0) → (5,0)`：返回 `[]`，实际缺线却通过。
- 声明需要 `(-1,0) → (-5,0)`：报告 `MISSING_PROJECTED_EDGE`，实际存在却误报。

根因已核实：代码直接取 `get_points('xyb')` 的 OCS xy，未转换为与 LINE / 声明输入一致的 WCS；原回归只构造默认 extrusion 折线，故漏检。建议使用实体坐标变换后的直线边，或明确拒绝不支持的坐标系并写清只支持默认 +Z；不要静默返回通过。应以此正负 x 对照例建立回归。此审查按只读约束未实施修复。

## 其余实际检查结果

| 检查 | 实际输入及结果 |
|---|---|
| 原图嵌套尺寸 | 冻结 `02/attempt-02/output/CASE-A1.dxf`：B0 为 40，FC 为 7；检查 `[B0, FC]` 返回 `DIMENSION_ORDER`，entity 为 FC |
| 原图轴肩 | 显式声明 `(185,155)→(185,185)`、`(235,157.5)→(235,182.5)`，分别返回 `MISSING_PROJECTED_EDGE` |
| 原图偏差 | 13F=`(0,-.021)`、14E=`(.042,.026)`、15D=`(0,-.021)`，与已保存原生尺寸块匹配，返回 `[]` |
| 旋转与端点反向 | 尺寸对转 0、30、90、150、180、270°，各正反端点；12/12 识别短尺寸在外 |
| 合法关系 | 相反侧、非嵌套相交跨度、完全内含但无共同端点、等长、分离跨度，5/5 不报错；这是显式尺寸顺序规则，不代表通用交点分类 |
| 直线覆盖 | 两段共线拼接覆盖，6 个旋转角度及正反声明端点，12/12 通过 |
| 隐藏线不能冒充轮廓 | 实体 HIDDEN、BYLAYER 继承 HIDDEN、关闭图层、冻结图层、invisible=1、CENTER 线型，6/6 拒绝覆盖；CENTER 层已显式放入允许层，故不是仅靠层名过滤 |
| 原 01 字面量 | 在独立最小尺寸块中放入 `01/source.py` 原始 `\\S0^-0.021;`、`\\S+0.042^+0.026;`（无 caret 后空格），2/2 报偏差不匹配；未运行原生成器 |
| 上下偏差互换 | 使用 caret 后空格的合法堆叠，交换上下偏差，2/2 报不匹配；与转义错误分开验证 |

## 首轮已确认的范围限制（第 1 项已修复，见文末）

1. `audit_rendered_deviations` 的 `layout_checks.py:116-117` 解析块内全部 MTEXT，未检查其 invisible 标记。将唯一正确堆叠 MTEXT 设为 invisible=1，仍返回 `[]`。这证明确认的是解析值，不是实际可见性；文档 `:108-109` 已要求 PDF 字形与布局检查，因此列为范围限制，不把它当全面渲染检查失败来夸大结论。若将来声称“可见偏差已验收”，需补可见性规则和实际预览。
2. 现有 `tests/test_layout_checks.py:53-63` 的所谓 hidden 测试只覆盖 CENTER 层及 invisible；未直接覆盖 HIDDEN 实体线型、继承线型、关闭或冻结层。本次独立探针已确认这些分支目前正确，仍建议把相关代表例留作正式回归。
3. `nested_dimension_order` 依赖调用方圈定一个视图的尺寸句柄；`required_segments` 依赖调用方提供预期可见线段和允许层。原图检出来自显式声明，不能写成自动理解轴肩或自动识别整个投影。

## 可复跑命令与记录

工作目录：`D:/codex/cad-release-review-1128`。PowerShell：

```powershell
$env:PYTHONPATH='D:/codex/2026-11-26/x9-agents-md/work/cad-deps;D:/codex/cad-release-review-1128/scripts'
$reviewPython='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe'
& $reviewPython -m unittest discover -s tests -p test_layout_checks.py -v
& $reviewPython 'D:/codex/cad-skill-trial-20261129/revision-01/review-layout-probes.py'
```

实际结果：第一条退出码 0，`Ran 5 tests in 0.693s / OK`；只有现有 matplotlib/pyparsing 弃用提示。第二条退出码 0，所有断言通过，同时打印上述 OCS 缺陷和不可见堆叠限制的真实结果。探针文件保存在同目录 `review-layout-probes.py`，只写独立审查临时文件，不生成或修改正式图。


## 修复后独立复核（2026-11-29，当前结论）

本轮只读修复后的同两份代码，复跑原已保存探针和专项测试，未扩大审查范围、未修改任何代码或图纸。原发现及首轮结果保留于上文，原行号均为修复前位置。

**当前结果：原 P2 坐标缺陷与隐藏 MTEXT 漏检均已修复，独立反例复验通过；本次限定范围内无未解决的已复现缺陷。** 这不代表全面碰撞、自动投影语义识别、PDF 字形或最终图纸的视觉验收。最终图路径 `revision-01/attempt-04/output` 与本次代码反例复核分开，本次没有对该最终图渲染或视觉结论。

实际复跑仍使用上文相同两条命令与 Python/PYTHONPATH：

- `-m unittest discover -s tests -p test_layout_checks.py -v`：退出码 0，`Ran 7 tests in 0.584s / OK`；包含新增 OCS 坐标专项及隐藏 MTEXT / 块 0 层继承专项；只有既有 matplotlib/pyparsing 弃用提示。
- `review-layout-probes.py`：退出码 0，原所有断言继续通过。原图左 7/40 和两处轴肩漏边仍准确检出；旋转/反向尺寸 12/12、合法关系 5/5、隐藏线冒充轮廓 6/6、错排偏差 2/2、旋转/反向直线覆盖 12/12 均维持原结果。

原失败反例的修后实际输出：

```text
OCS_world_edges [([-1.0, 0.0, 0.0], [-5.0, 0.0, 0.0])]
OCS_missing_positive_expected ['MISSING_PROJECTED_EDGE']
OCS_present_negative_expected []
invisible_stack_limit ['DEVIATION_RENDER_MISMATCH']
```

修复依据与检查覆盖：

1. `layout_checks.py:82` 通过 `vertices_in_wcs()` 转换坐标，`:86` 使用转换后的端点；仍按原始 bulge 判断直线边。原先缺失的正 x 线现在报错，实际存在的负 x 线现在通过，正反对照闭合。新增 `tests/test_layout_checks.py:77` 回归覆盖同根因。
2. `layout_checks.py:11` 的 `_visible` 检查实体隐藏和图层关闭/冻结，并支持块 0 层继承；偏差检查对尺寸和块内文字应用该规则（`:125`、`:127`）。原先 invisible=1 堆叠现报不匹配。新增 `tests/test_layout_checks.py:85` 验证块 0 层随 DIM 所在层继承、文字隐藏、DIM 图层冻结；新增专项实跑通过。
3. 预期偏差在 `layout_checks.py:122` 显式解包为 upper/lower；代码读取得到确认。本轮未额外扩大到非法长度输入测试。

防复发状态：本轮已由实施者落实上述两项正式回归测试，审查者独立运行通过。首轮“隐藏 MTEXT 仍通过”的旧限制已经关闭；解析值通过仍不能替代 PDF 可见字形和布局审阅，这一边界保留。首轮关于 HIDDEN 等分支未全部进入正式回归的覆盖建议仍是非阻塞建议，本次独立探针已实际覆盖且通过。
