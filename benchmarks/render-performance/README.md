# 二维完整出图耗时

以下是 Windows 上、同一输入的配对测量。原版为 `469fd34`，候选版提前结束字体搜索、在单次审图内复用文字边界、避免在固定纸幅上重复计算字形边界。每组先预热，再交替先后顺序跑八轮。计时从启动 Python 到进程退出，包括建图、DXF 重读、审图 JSON、200 dpi PNG 和矢量 PDF。

| 对象 | 原版中位数 | 优化版中位数 | 加速比 | 十倍目标 |
| --- | ---: | ---: | ---: | ---: |
| SKF 30206 轴承剖面 | 2.316 s | 1.873 s | 1.24× | 0.232 s |
| 减速箱输出轴下支承 | 2.501 s | 1.952 s | 1.28× | 0.250 s |

两项仅启动解释器并导入生成器的中位数已分别达到 1.046 和 1.354 s。新图要接近十倍，需同时改变启动方式并继续缩短建图、审图和渲染耗时。重复请求命中已有文件的速度要单列。这里也没有计算模型理解题目、写脚本及人工审图的时间。

两侧使用相同字体、图幅、比例、随机种子和 PDF 时间。PNG 逐像素、PDF 页框及矢量内容、审图 JSON、规范化日期和 GUID 后的 DXF 均一致。[环境与输入哈希](environment.json) · [逐轮计时](timings.json) · [输出对照](verification.json)

集成复测同样做了八轮配对。轴承从 2.024 s 降至 1.643 s，下支承从 2.168 s 降至 1.784 s。四种产物的独立对照再次通过。[复测原始记录](integration-timings.json) · [复测产物核验](integration-checks.json)

## 在自己的机器复跑

将此目录的 `benchmark.py`、`compare_outputs.py` 和 `seed-control/` 复制到临时目录。在其下分别准备 `baseline/`（提交 469fd34）和 `candidate/`（当前候选）的**独立副本**。生成器会写入每份副本的 examples 目录。在同一 Python 环境安装项目依赖、配置相同字体和 Poppler 的 pdftoppm。从临时目录执行：

```shell
python benchmark.py compare 8
python compare_outputs.py baseline candidate
```

计时写入临时目录的 timings.json。要看批量模式的后续单张时间，可另跑 `python benchmark.py batch`。
