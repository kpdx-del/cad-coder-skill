# φ60 历史漏箭头回归

before.dxf 与 after.dxf 是真实历史05/09版的 φ60 原生 DIMENSION（handle 9B）及原渲染块局部提取，并非重新绘制的假错图。仅保留模型空间这一尺寸；不附课程整图、同学资料、教材或字体。PNG 是对应局部 DXF 的渲染，已目视核对：before 两端均无普通箭头，after 两端均有闭合实心箭头。局部不展示另布的基准，不能用于单独判断完整基准方案。

来源文件名、原件 SHA256、重读后普通 audit_drawing 入口输出见 evidence.json。extract_history.py --source <历史目录> 可重新提取，历史原件始终只读。05版脚本曾主动设 NONE 并以 blank_ends 放行，历史说明《防漏箭头方案与验证.md》确认这一根因；09版保留双普通箭头。此处按独立验收要求 required_arrows={'9B': (1,2)} 判断，不能用生成器的 blank_ends 反推验收。

运行：python -m unittest discover -s tests -p test_phi60_history.py -v。测试覆盖历史坏例、修正版、声明尺寸被删除和合法基准替代。替代测试在项目案例层明确核验实心三角形三个顶点位置，并故意移走和删除三角形确认失败；普通 audit_drawing(required_arrows=...) 只核对声明端的普通箭头，不自动证明被排除端存在合法替代。未传独立要求时保留原接口行为。CHAIN_REVIEW 等完整性提示不等于箭头错误，也不声称整图全面合规。

复现渲染：python scripts/render_dxf.py examples/phi60-review/before.dxf examples/phi60-review/before.png；after 同理。原生 CAD 中的重排效果仍待验证。

正式CLI复跑（在仓库根目录）：

```powershell
python scripts/drawing_checks.py examples/phi60-review/before.dxf --required-arrows examples/phi60-review/required-arrows.json --report before-report.json
python scripts/drawing_checks.py examples/phi60-review/after.dxf --required-arrows examples/phi60-review/required-arrows.json --report after-report.json
```

退出码分别为1、0。`required-arrows.json` 独立于生成器，不需要 `--spec`。格式不符退出2并说明原因。命令行回归检查这三种退出码。

![历史漏箭头局部](before.png)
![历史双箭头修版局部](after.png)
![明确基准替代的独立合成示意](legal-replacement.png)

合法替代图是独立合成布局，不冒充历史课程原图。两条水平孔壁相距60 mm，具有水平中心线；竖直φ60尺寸上端（端2）实心基准三角形底边贴水平尺寸界线，B连线竖直并与尺寸线共线，下端（端1）保留普通箭头。可通过 build_legal_replacement.py 重建并用现有render_dxf.py渲染。测试在保存重读后核验替代三角形位置，并确认移走或删除后不能通过本例的替代物检查。
