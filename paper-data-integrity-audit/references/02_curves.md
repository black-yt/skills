# 曲线、随机流与误差带

## 1 固定噪声序列，消去线性参数

对 t 取真实步数。候选模型 y = a + b·g(t;θ) + σ·z(seed,offset,t)。例如饱和增长 12 + A(1−exp(−t/τ)) 等价于 a=12+A、b=−A、g=exp(−t/τ)。在训练前缀上固定离散选择与 θ，拼设计矩阵 X=[1,g,z]，用 QR 或 SVD 最小二乘解 β，保留 β 的顺序与单位。先用仅含趋势的空模型估计可辨认噪声的幅度。噪声系数约为零、几乎共线或所有种子都能拟合时，停止随机来源判断。负 σ 可能表示坐标翻转，应先检查轴向。

保存以下为 `search.json`，适用于 100 个按步采样的点。运行 `python scripts/replay.py xy.csv search.json work/fit`。示例数值只用于说明接口。

```json
{
  "train": 65,
  "tolerance": [0.0001, 0.0002],
  "fixed": {"mode":"curve", "trend":"exp", "noise":"normal",
            "filter":"ema", "filter_target":"all", "prefix":[["uniform",10]]},
  "grid": {"rng":["legacy","modern"], "seed":[0,1,7,11,12,13,42],
           "tau":[12,16,18,20,24], "weight":[0.8,0.85,0.9]}
}
```

- `train` 是前缀行数，至少 12 且每个线性参数至少有 3 点，至少留 10 点。这是计算下限。重要判断另留整组数据。`tolerance` 按 x、y 的绝对单位填写。曲线的 x 已给定，只有 y 是预测。脚本按两轴标准化均方根排序，曲线的排序分数包含一列恒零，解释误差请直接看 y 列。
- `fixed` 是固定项，`grid` 是笛卡尔积，单次上限 5 万组。保存完整配置与搜索总数。`internal.json` 中最优及后继参数只按训练集排名。`residuals.csv` 列出观测、预测与预测减观测。`outside_rows` 从零开始，任何越界都要回看原点。曲线参数顺序为常数、趋势（若有）、正弦与余弦（若有）、合并事件项（若有）、噪声。直接比较复制曲线时为截距和比例。
- 支持 legacy 即 NumPy RandomState 和 modern 即 default_rng。固定 NumPy 版本。`uniform` 取 [0,1)，`normal` 取标准正态。`prefix` 是先消耗的 [分布,长度] 列表。此前若画了 150 个均匀 x、150 个正态偏差，下一条噪声应填写 `[["uniform",150],["normal",150]]`。不可用一次 300 个正态替换混合调用。组间核实重新置种、按组连续取块、按行交错三种假设。用错一位、交换两组、错误生成器作对照。不能从种子值相同推断数据造假。

## 2 估计趋势与非线性参数

- `constant`、`linear` 先试。指数 `exp` 在接近平台处估计 a，用训练段远离平台且同号的两段中心值估 τ≈−(t₂−t₁)/log((y₂−a)/(y₁−a))。围绕初值按倍率取网格。平台不可辨时不要外推终值。
- `logistic` 为 expit((t−center)/tau)。从上下平台中点估 center，由 10% 到 90% 的时间跨度除以 2log(9) 估 tau。`weibull` 为 exp(−(t/tau)^shape)，t≥0。对归一化剩余量 q∈(0,1)，log(−log(q)) 对 log(t) 的斜率给出 shape。初始化只用训练段。
- `period` 增加 sin、cos 两列。等间隔时从去趋势训练段的周期图找候选，换算频率为 t 的倒数，检查混叠与倍频。用 hypot 和 atan2 恢复振幅与相位。`events` 与 `width` 加入所有指定中心共享振幅的高斯峰之和。事件必须来自独立注释或训练段。不得逐点添加峰。
- `knots` 与 `levels` 配合 trend=knots 使用线性插值。未知高度可对每个固定节点构造单位向量，插值成基函数列，再一起拟合，删除冗余截距。三次样条可用 scipy.interpolate.CubicSpline 代替，并固定边界条件。留出段没有支撑的节点不可辨。任意手调节点、逐点自由参数、动态时间规整只可辅助定位。
- 对预热、分段切换、固定端点，在拟合前写出连续性约束。如六步预热，令 u=max(t−6,0)，预热列 min(t/6,1)，衰减列 1−exp(−u/τ)。保留单独的随机列。钉死的端点不算预测成功。局部补尾先用一个版本定位断点，在另一面板或未查看日志核查同一时间段，列出全部前缀、尾部和缺口。扫描 100 个断点算 100 次搜索。

在训练集上细化 τ 和 EMA 权重的例子。在 skill 根目录以 `PYTHONPATH=scripts python refine.py` 运行。`refine.py` 使用下面内容，`work/fit` 必须来自上面的指数加 EMA 配置。独立盲测应先封存另一组，避免先前看过的验证结果影响模型选择。

```python
import json
import numpy as np
from scipy.optimize import least_squares
from replay import predict

info = json.load(open("work/fit/internal.json"))
base = info["parameters"]
n = info["train"]
data = np.loadtxt("xy.csv", delimiter=",")[:n]
def residual(theta):
    trial = dict(base, tau=float(np.exp(theta[0])), weight=float(theta[1]))
    prediction, _ = predict(data, trial, n)
    return prediction[:, 1] - data[:, 1]

start = [np.log(base["tau"]), base["weight"]]
opt = least_squares(residual, start, bounds=([np.log(2), 0], [np.log(200), .98]))
assert opt.success and np.linalg.matrix_rank(opt.jac) == 2
print(np.exp(opt.x[0]), opt.x[1], np.linalg.cond(opt.jac))
```

细化后把参数移入 fixed 再重放。对竞争种子给予同样细化预算。比较不同训练窗、参数微扰和条件数，报告精度不能高于标定。连续参数搜索的次数和边界需另记。居中卷积、完整 x 块后才生成 y 的散点应生成全长再截取损失，不能直接截短随机流。

## 3 平滑与随机过程

| 选择 | 生成与区分 |
| --- | --- |
| none | 保留原始高频细节。对照一阶差分与二阶差分，差分噪声也须做同一变换 |
| ema | s₀=v₀，sᵢ=w·sᵢ₋₁+(1−w)·vᵢ。已知 v 时以 (sᵢ−vᵢ) 对 (sᵢ₋₁−vᵢ) 过原点回归估 w。检查首值、adjust 参数和预热 |
| ar | e₀=z₀，eᵢ=w·eᵢ₋₁+zᵢ。先按去趋势残差的一阶自回归斜率预估 w，再联合拟合。零初值、平稳初值需另写列。仅凭稳态振幅难分 EMA 与 AR |
| rolling | 尾随 window 点均值，开头按实有个数。白噪声移动平均的自相关近似三角形，首个近零滞后给窗口候选 |
| same | 零填充同长卷积，端点分母仍为 window。核对偶数窗相位和两端衰减 |

默认只滤噪声。filter_target=all 将每列做相同线性滤波。指数衰减噪声可设置 decay，先乘 exp(−t/decay)。趋势滤波与噪声滤波不同则分别做列，例如 EMA(logistic) 和 AR(z)。滤波与截断不能任意交换。上下限截断时先在未触界训练点估计参数，再用 np.clip 前向预测全部点；对触界点只验证不等式，不充当精确随机值。若拟合包含截断，可把下界点残差写成 max(预测−下界,0)，上界点反向。独立信息只计未饱和点。

## 4 运行轨迹与误差带

- 将每次运行按相同日志步对齐，核实插值、缺失、失败剔除、平滑顺序和权重。用 U[运行,步] 重算 m=U.mean(0)，s=U.std(0,ddof=1)，SE=s/√k。若声明总体 SD 用 ddof=0。t 区间、bootstrap、分位带按原定义重算。逐点检验中线和上下线，保留逐步样本数。
- 阴影填充路径往往上界正序、下界倒序，先按 x 分离并去掉闭合重复端点。计算中心 (hi+lo)/2 和半宽 h=(hi−lo)/2。对 h 分别拟合常数、线性、指数。线性半宽或恒定带自身没有证明力。用原始重复运行检验独立的 h。对非对称区间直接比两端。
- 若有 k 条细线围绕粗线，形成 R=U−m。用相同顺序生成 Z[k,n]，按列减去 k 条线的均值，训练段解 σ=〈R,Zc〉/〈Zc,Zc〉，以同一缩放预测余段及下一组。列残差和为零是均值定义，只有完整随机细节具有区分力。聚合曲线先核实是否按子指标算出，禁止把派生线再计一次独立命中。
- 原始实验本就以随机过程为观测、同一数据增强掩码、共同随机数降方差、随机模拟或明确教学示例时，先复核任务设计。相同种子或噪声一致只能说明数学关系，按 01 排除未证明的生成归因。
