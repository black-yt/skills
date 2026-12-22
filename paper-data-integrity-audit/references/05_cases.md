# 公开案例与检测路线

按 [ETH Zürich SRI 原文](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities) 正文顺序，链接直达各案例和证据图。栏目编号是导航序号。下表是针对这些结构设计的核查步骤，未对涉文作独立认定。复查时先看原站更正，再下载对应版本。不要把案例名单作为任何稿件的先验标签。

[检索数据](https://www.sri.inf.ethz.ch/assets/blog/iclr2027-irregularities/iclr2027-submissions.json) 的 case 和 finding 字段可定位其他记录。只有索引摘要的条目必须回到原件。随机曲线转 02 或 03，复制曲线、图像和视频转 03，基线、统计冲突和重复行转 04。纯文本复用排除。没有全文、无法取得原始图表或无法确认数值身份时不输出。

## 从站方材料复算三种结构

在 skill 根目录用新的工作目录运行。站方给出了候选公式，以下检查可用于校准工具。它们未使用原稿的矢量坐标或训练日志，不能独立证明论文数据的来源。

```bash
mkdir calibration
base=https://www.sri.inf.ethz.ch/assets/blog/iclr2027-irregularities
curl -fsSL "$base/CQhfkgeoPM/t1_overlay.webp" -o calibration/curve.webp
curl -fsSL "$base/ZFCw6a3QKH/t1_overlay.webp" -o calibration/scatter.webp
curl -fsSL "$base/JCbLToErpJ/t1_table2_avg_check.webp" -o calibration/table.webp
python -B scripts/public_cases.py calibration/curve.webp calibration/scatter.webp calibration/check
```

- 06 曲线。按[站方参数图](https://www.sri.inf.ethz.ch/assets/blog/iclr2027-irregularities/CQhfkgeoPM/t2_code.webp)重建四组指数饱和与正态扰动，输出 4 份 CSV。对左图可见色块计算像素距离。此次原尺寸图的 164 个预测位置中有 160 个在 2 px 内，错误种子也有 127 个。线宽、折线连线与重叠使这个量非常宽松。禁止将它当成顶点误差。
- 07 散点。按 03 复算 184 个位置，另比较两个错误种子。报告 in-frame 计数与总数，不能悄悄剔除越界位置。
- 41 表格。先打开 table.webp 对照脚本内手工转录的三行。假定七个任务等权且四舍五入，三行均值分别为 43.1、42.8、44.7。计入舍入后与显示均值的最小间距分别为 0、2.6、3.0。三行中最高者仍相同。若权重未知或采用其他汇总方式，应重新算界。脚本不自动识别表格图。

## 案例导航

| 原站案例 | 分类 | 复核时的关键动作 |
| --- | --- | --- |
| [01](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-pIJ0FMoWhq) | AC | 按方法连续取三条运行，重算粗线。先查作者提供的更正日志与撤回的比较结论。 |
| [02](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-ifnqPJaf0e) | AB | 先消耗恢复轨迹再重建预算点和对数正态分位。两面板必须共用相同调用顺序。 |
| [03](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-RT78MFtfKQ) | B | 一组均匀横轴配两批正态纵轴。横轴共享可以是同样本配对，需核实两组纵向偏差。 |
| [04](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-t09qJcvW7h) | A | 在训练段同时搜索饱和趋势、噪声和 EMA 权重。分面换种子作对照。 |
| [05](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-bkwlR0ND2g) | C | 按五行一组生成噪声并逐列中心化，检验细线偏离与下一组波动。 |
| [06](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-CQhfkgeoPM) | A | 每条曲线独立种子，饱和指数叠加高斯噪声。核实更正说明及真实日志。 |
| [07](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-ZFCw6a3QKH) | B | 二维联合重放。03 给出站方栅格复核，公开答案不能充当盲测。 |
| [08](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-wUmx9uhfE5) | B | 按图例连续取每组横纵轴，拟合组中心和尺度。检查图表对应的真实样本。 |
| [09](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-n9zG3wmMK9) | A | 去趋势后的重复残差只供筛查。原站未恢复完整趋势，严格模式排除单凭相关的判断。 |
| [10](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-hoVTOkIhvt) | B | 部分点无法配准。保留全部未命中点，拒绝只对齐子集的结果。 |
| [11](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-znMifjkjwr) | A | 分离 AR 创新与共用峰形。固定峰位和宽度，预测其他面板的连续块。 |
| [12](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-9tCqG6qhEe) | A | 固定预热长度，随后指数衰减。两组按流顺序改变时间常数。 |
| [13](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-k3WJE02qjS) | A | 对指数衰减的振幅和噪声分别估计时间常数，再检验后段。 |
| [14](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-DYddkBo6u2) | AC | 检查 logistic 极限、图表对应及常宽阴影。以重复运行重算标准差。 |
| [15](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-MIGbmge2uJ) | A | 多面板共用连续正态块，先按表中终值约束渐近线，预测下一面板。 |
| [16](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-AktlF0PRUP) | A | 分阶段用 sigmoid、三次样条、阻尼波和滚动平均，生成完整时间轴后再投影可见顶点。 |
| [17](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-7LfPeP4cXE) | AC | 分别提取原始折线、平滑线和线性半宽，用同一组运行核查三者。 |
| [18](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-lfFCdrDhP6) | A | 比较面板间重新置种与继续消耗。验证卷积边界、截断时刻和额外噪声。 |
| [19](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-1N4J7tr6aB) | A | 指数与 Weibull 候选共用连续块，锁定端点不作验证点。 |
| [20](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-6LAmMM4UIV) | A | 比较尾随均值与节点插值后加噪，用跨图留出防止节点过拟合。 |
| [21](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-pep79Uc1B8) | A | 指数加周期项，交替消耗均匀和正态流，对照一步错位与平滑。 |
| [22](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-uZy3BzTx20) | B | 逐版拆开散点和条件分组。修订前的点序不能直接沿用到修订后。 |
| [23](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-5QXqEF9niI) | B | 按已知分组拟合多个正态簇，区分密度层与底层点，单独验证上限截断。 |
| [24](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-YKHB1yEnWz) | B | 先重建均匀评分，再验证同一流下一块对预测值的偏差。 |
| [25](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-Hoj8bAyczQ) | B | 分阶段对数正态横轴及线性加噪响应。单点不符也不能报告全图精确命中。 |
| [26](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-PIGKDEmNPQ) | B | 按查询类别固定分组，核对连续正态块与各自中心和尺度。 |
| [27](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-mJmUiHJyf9) | B | 对 log 横轴与 logit 纵轴拟合，核实随机项位于 sigmoid 内或外。 |
| [28](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-yFskqfP4mX) | AC | 先验子指标，再重算复合均值，去除重复计数。 |
| [29](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-w5JR2zPMQM) | A | 补尾假设用另一面板验证断点与截断。部分匹配不能外推整段。 |
| [30](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-BcLTOzeLdx) | A | 比较跨图种子复用，逐版核实替换后的曲线。种子复用本身排除。 |
| [31](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-50upNlZ0Z2) | AC | 分开拟合 EMA 目标、AR 创新与指数半宽，再对齐重复运行。 |
| [32](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-7hFGTe1Y1j) | A | 正弦、注释事件共享高斯峰、截断噪声。以外部时间戳锁定峰位。 |
| [33](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-4kWaRylmcv) | A | 核验固定凹陷、阶跃和正弦项。先排除披露的示意用途。 |
| [34](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-tjPAfnz7Iv) | B | 核验相似度轴和装饰性横向抖动的调用次序，抖动单独命中排除。 |
| [35](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-yThP9SXO5W) | AB | 分组均匀变量配线性正态响应，另查正弦趋势与移动平均曲线。 |
| [36](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-RoZ1M00W0a) | D | 跨任务检查共同倍数、对照线映射和视频重合，排除同一公开演示。 |
| [37](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-VzgEv5RS75) | D | 锁定横坐标，用一段估计比例，在其余原始点验证固定有理倍数。 |
| [38](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-VkZkJ9Pw3Z) | D | 核对纵轴归一化、漂移与准确率轨迹，只有近似相关时排除。 |
| [39](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-6vvzb6nMSe) | E | 统一比例与百分数，逐格重算排名，检查原始基线是否实际重跑。 |
| [40](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-D7Pc87gHKB) | E | 全部基线格按变化方向和严格反转分组。方向偏斜不构成归因。 |
| [41](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-JCbLToErpJ) | E | 重算多任务平均，分开判断表内排名和外部来源对照的影响。 |
| [42](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-NUkP7guv48) | F | 分别检查整行恒差与分块偏移，独立验证模型规格与隐私设置。 |
| [43](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-nu3KHzX29K) | F | 按消融配置核对均值和标准差，避免将同一派生值当多次证据。 |
| [44](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-fpY4neF0kD) | F | 分离均值变化与方差保留，核实公共基线和迁移任务身份。 |
| [45](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-u5PBzl1YZJ) | DF | 逐格核实消融表，再对嵌入流与渲染内容分别比对。 |
| [46](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-3pQM2t3RJi) | DEF | 按同一键重算平均，复核嵌入图，区分表格重复与实际计算矛盾。 |
| [47](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-4fEnZd9kF4) | F | 固定列顺序和指标对应后全表核对，只有改标签而无实证冲突时排除。 |
| [48](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-ZJyRsnodEd) | F | 区分公共基线、干扰统计与归一化口径，只查独立结果身份。 |
| [49](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-aRCnhTjvwp) | F | 共享基础模型可合法产生相同结果。缺乏独立实验冲突时排除。 |
| [50](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-YkOvTOQ2l8) | DF | 对齐百分数与小数，按模型规模核对完整数列和图中点。 |
| [51](https://www.sri.inf.ethz.ch/blog/iclr2027-irregularities#case-aqsOlxs5FH) | 排除 | 原站涉及文本、理论结构和共同基线，按本任务范围跳过。 |
