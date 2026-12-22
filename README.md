# 胸片肺野分割 U-Net

给一张正面胸片，标出左右肺野的像素范围。

输入是 256×256 灰度图，输出同尺寸二值掩码；外层再加一个 Streamlit 页面，上传、看叠加图、下载结果。

## 为什么做

肺野边界是很多胸片分析的第一步。这个项目不判断肺炎，也不分左肺右肺，只回答一个问题：每个像素是不是肺野。

项目目录里的数据是 Montgomery 和 Shenzhen 两个公开胸片集：800 张原图，704 张带掩码，另外 96 张 Shenzhen 图片没有对应掩码。训练和评估只使用 704 对，96 张没有拿去做伪标签。这个取舍后面会再说一次。

## 结果

测试集 108 张，Montgomery 22 张，Shenzhen 86 张。

| 方法 | Dice mean | Dice std | Dice min | IoU mean | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| U-Net（base=32） | 0.9652 | 0.0277 | 0.8147 | 0.9340 | 0.9684 | 0.9636 |
| Otsu 阈值 | 0.3422 | 0.3727 | 0.0000 | 0.2751 | 0.9908 | 0.2787 |

按来源拆开看：

| 来源 | 张数 | U-Net Dice | Otsu Dice |
|---|---:|---:|---:|
| Montgomery | 22 | 0.9753 | 0.1817 |
| Shenzhen | 86 | 0.9626 | 0.3832 |

训练 30 轮，Adam，学习率 1e-3，batch 8，损失是 0.5 BCE + 0.5 Soft Dice。保存验证集 Dice 最好的权重，最佳是第 29 轮，val Dice 0.9619；模型 7,762,465 参数。第 30 轮 val Dice 掉到 0.9515，所以最后加载的仍是第 29 轮的权重。

Otsu 只有 0.34，不是参数写错了。以 `CHNCXR_0152_0` 为例，肺野内像素中位灰度约 0.623，全图 Otsu 阈值约 0.496。阈值落在肺野灰度分布下面，肺野又和纵隔、腹部软组织大量重叠，肋骨还带来纹理，所以全局阈值只能切到肺内最暗的一小块。Precision 0.99、Recall 0.28 就是这么来的。它更适合当“朴素基线”，不是调得很好的强基线。

## 数据

数据放在：

```text
data/raw/CXR_png/   *.png
data/raw/masks/     *.png
```

掩码按文件名配对。原图是 `CHNCXR_0001_0.png` 时，掩码可以是 `CHNCXR_0001_0_mask.png`，也可以是 `masks/CHNCXR_0001_0.png`。

`patient_id` 取文件名前两段。`CHNCXR_0001_0` 和 `CHNCXR_0001_1` 算同一个患者。这个规则直接影响划分，不能省。

按 `source` 分层，按 `patient_id` 分组，随机种子 42，目标比例 70/15/15。实际划分：

```text
配对总数: 704，没有 mask 跳过: 96
train: 492 | montgomery= 96 | shenzhen=396 | other=  0
val  : 104 | montgomery= 20 | shenzhen= 84 | other=  0
test : 108 | montgomery= 22 | shenzhen= 86 | other=  0
```

三个集合之间没有同名样本，也没有同一个患者跨集合。`prepare_data.py` 里写了断言，换数据时会先报这个错，不会直接拿错误的划分去训练。

## 怎么跑

运行环境是 Windows、Python 3.12.10、PyTorch 2.11.0+cu128、CUDA 12.8，显卡是 RTX 5060 Ti 16GB。CPU 也能跑，第一轮会更慢。

### 建环境

在项目根目录执行：

```powershell
cd D:\lung-seg
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

PowerShell 不给激活脚本时，只对当前终端放行：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

确认 torch 能用 GPU：

```powershell
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

输出里 `torch.cuda.is_available()` 应为 `True`。如果是 `False`，先检查是不是装成了 CPU 版 torch。

用 PyCharm 的话，打开 `D:\lung-seg`，在 `Settings -> Project: lung-seg -> Python Interpreter` 里把解释器指向 `.venv\Scripts\python.exe`。后面每个脚本都用这个解释器跑，Working Directory 保持 `D:\lung-seg`。

### 生成划分

```powershell
python prepare_data.py
```

输出 `data/splits.csv`，同时打印各集合数量和来源分布。没有掩码的 96 张会跳过，这是预期行为。

### 检查数据

```powershell
python check_data.py
```

检查图片和 mask 是否存在、尺寸是否一致、mask 是否为 0/1 或 0/255、有没有全黑或全白。704 张全部通过，问题数 0；mask 前景占比最小 0.084，最大 0.433，均值 0.253。

样例拼图在 `artifacts/data_preview.png`。

### 训练

```powershell
python train.py
```

终端每轮打印 `train_loss`、`val_dice` 和单轮时间，同时写 `artifacts/train_log.csv`。验证集 Dice 变高时覆盖 `artifacts/unet_best.pth`；checkpoint 里存了模型权重、`base_ch`、`img_size` 和阈值，评估和页面都从这一份恢复配置。

本次 30 轮总耗时约 250 秒。第 1 轮 81 秒，主要是第一次读 3000 多像素的原图并缩放到 256；后面每轮约 5.8 秒。最佳是第 29 轮，val Dice 0.9619。

训练曲线：

```powershell
python plot_history.py
```

如果改了 `config.py` 再训练，旧的 `unet_best.pth` 会被覆盖。想保留多组实验，先改输出目录或备份权重。

### 测试

```powershell
python evaluate.py
```

输出：

- `artifacts/test_metrics.csv`：每张图的 `name, source, dice, iou, precision, recall, pred_fg_ratio, gt_fg_ratio`；
- `artifacts/summary.csv`：按方法、来源汇总；
- `artifacts/test_samples.png`：最差、中位、最好三张样例；
- `artifacts/worst_cases.png`：Dice 最低的 10 张；
- 终端打印 U-Net 和 Otsu 的对比。

叠加图里，红色是模型多分的部分，绿色是 GT 有但模型漏掉的部分，黄色是重叠。`test_samples.png` 三行分别是最差、中位、最好，标题里有各自 Dice。

### 页面

```powershell
python -m streamlit run app.py
```

PyCharm 里新建 Python 运行配置：Module name 填 `streamlit`，Parameters 填 `run app.py`，Working directory 填 `D:\lung-seg`，解释器选 `.venv`。

启动后打开终端里显示的地址，默认是 `http://localhost:8501`。左侧上传 PNG/JPG，右侧看原图、红色掩码、前景占比、模型前向耗时和输入尺寸，还能下载 256×256 的二值掩码。

`python app.py` 不会启动服务，只会把文件当普通脚本执行。

页面里的耗时统计模型前向和结果回传，不含图片读取、缩放和界面渲染。单独测：

```powershell
python benchmark.py
```

batch=1 约 2.87 ms/张，batch=8 约 3.19 ms/张（RTX 5060 Ti，预热后，随机输入，不含 I/O）。结果是 `artifacts/inference_time.csv`。

## 代码里几个关键点

### 按患者分组，不按图片随机分

如果按图片随机分，同一个患者的两张图可能一张进训练、一张进测试，测试集里就会出现训练时见过的患者，Dice 会虚高。

`patient_id` 取文件名前两段，先把同一患者的图放在一组，再以组为单位分。`source` 也要分层，否则 Montgomery 或 Shenzhen 可能整批落到同一个集合。

### 256×256

原图普遍在 3000×3000 左右，直接进 U-Net 显存和时间都不现实。256 是课程项目里的折中：肺野是大结构，轮廓能保留；训练 30 轮只要 4 分钟，迭代快。代价是肺尖、肋膈角和肋骨边缘的细节会变粗。

我没有一上来就上 512。512 会让缓存、显存、每轮时间和调参成本一起上升。后面要做更细的边界，512 是我会先试的改动。

### 第一轮 81 秒

`dataset.py` 在第一次访问某个样本时，把原图读进来、缩放到 256，然后把图像和 mask 缓存在内存里。第一轮要把 492 张训练图都读一遍，所以慢；后面每轮直接用缓存。

代价是内存占用上升。按 704 张、256×256、单通道 float32 估算，图像和 mask 加起来几百 MB，16GB 内存可以接受。如果以后改成 512，缓存按面积变成四倍，要重新算内存。

### 增强

训练时做水平翻转、±5° 旋转、亮度 0.85–1.15 的扰动。翻转和旋转同时作用在图像和 mask 上，亮度只动图像。验证集不做增强。

水平翻转会交换左右肺的解剖位置，但这里输出的是“肺野”二值掩码，不区分左右肺，所以不会把标签弄错。旋转角度也没开大，胸片是正面位，大角度旋转在真实场景里少见，边界还会出现黑边。

### 损失

BCE 逐像素判断“这个像素是不是肺野”，Dice 直接看预测区域和真实区域的重叠。如果只用 BCE，背景像素通常占多数，模型容易偏向“少分一点”；Dice 项把区域重叠拉回来。

用的是 `BCEWithLogitsLoss`，所以模型输出 logits，不在模型里先做 sigmoid。BCE 和 Dice 的输入才对得上，数值也更稳。

### Otsu 基线

`utils.otsu_mask` 在 256×256 图像上算全局 Otsu 阈值，取 `image < threshold`，去掉接触边界的连通域，保留面积在图像 1% 到 45% 之间的连通域。

它只适合当参照。胸片的肺野不是“全图最暗的一类”，全局阈值无法同时处理肺野、纵隔、腹部和肋骨纹理。这个失败在后面解释模型为什么需要空间上下文时比一个好看的基线更有用。

## 失败样例

测试集最差的三类：

- `CHNCXR_0511_1`，Dice 0.815。肺野里有大片高密度影，灰度变亮，模型把一部分肺野判成背景，Recall 0.693、Precision 0.988，属于保守漏分。
- `CHNCXR_0550_1`，Dice 0.890。腹部/胃泡附近出现假阳性，Precision 0.843、Recall 0.942。胃泡是暗的，形状又接近肺底，模型没有足够的全局空间信息时会把它当成肺野。
- `CHNCXR_0002_0`，Dice 0.862。主要是肺尖漏分。

还有一些样例在膈肌、肋骨边缘出现细条状假阳性。共同点是模型依赖局部灰度对比，遇到肺内实变、渗出、胃泡气体、肺尖低对比时，边界会偏。

继续做的话，我会先试 512 输入和测试时增强，再做外部数据验证；形态学后处理要在验证集上确认不会伤到正常样例，不能只在测试集上挑阈值。现在的阈值 0.5 和后处理都没有针对测试集改过。

## 限制

- 只做二值肺野分割，不做病变分类、左右肺分离、肺叶分割。
- 输入缩到 256×256，细边界和极小结构会损失。
- 96 张没有 mask 的图片没有用于训练或测试。
- 没有外部测试集、跨中心验证和医生阅片。
- 页面只支持单张 PNG/JPG，不支持 DICOM；没有登录、审计、批量导出。
- 这是一个课程/学习项目，不能用于临床诊断。
- 模型选择只看验证集；验证集 104 张，单轮 Dice 会波动，没有做多随机种子重复实验，也没有报告置信区间。

## 参考

- Candemir S, Jaeger S, Palaniappan S, et al. Lung Segmentation in Chest Radiographs Using Anatomical Atlases With Nonrigid Registration. IEEE Transactions on Medical Imaging, 2014, 33(2): 577-590. doi:10.1109/TMI.2013.2290491.
- Jaeger S, Candemir S, Antani S, et al. Two Public Chest X-ray Datasets for Computer-Aided Screening of Pulmonary Diseases. Quantitative Imaging in Medicine and Surgery, 2014, 4(6): 475-477. doi:10.3978/j.issn.2223-4292.2014.11.20.

## 产物

```text
artifacts/
├─ data_preview.png        数据样例
├─ workflow.png            项目流程图
├─ architecture.png        U-Net 结构图
├─ train_log.csv           每轮 loss / val Dice / 时间
├─ train_curve.png         训练曲线
├─ train_console.log       训练终端日志
├─ unet_best.pth           最佳权重
├─ test_metrics.csv        每张测试图指标
├─ summary.csv             汇总指标
├─ evaluate_console.log    评估终端日志
├─ test_samples.png        最差/中位/最好样例
├─ worst_cases.png         最差 10 张及图例
├─ app_screenshot.png      页面截图
└─ inference_time.csv      推理耗时
```
