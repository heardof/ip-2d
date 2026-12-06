# 同一角色的动画风格适配

一套角色，十一种动画语言。母版沿用 `assets/ip_a/base.png`，只做风格转译，不改设定。

| 风格 | 生成方式 | 样片 | 关键处理 |
| --- | --- | --- | --- |
| 像素 16-bit | 程序化（60×170 sprite 整数放大，无生图） | clips/pixel.mp4 | 15 色量化 + ×9 最近邻，像素块 9px 硬边；脚本 `scripts/style_pixel.py` |
| 黏土定格 | 程序化（原图提亮 + 手捏光照） | clips/clay.mp4 | 人物 1552px、提亮 1.22、左上主光、2 帧一拍微抖动；脚本 `scripts/style_fix4.py` |
| 三维卡通 | 绘图模型转译 + 程序化 | clips/toon3d.mp4 | 三点光 + 轮廓光 + 缓推 + 软阴影 |
| 美式漫画 | 程序化（原图 6 阶色 + 2px 墨线 + 暗部网点） | clips/comic.mp4 | 网点只落暗部（点距 26px、点径 60%），脸与亮面不铺网；脚本 `scripts/style_fix4.py` |
| 水彩晕染 | 程序化（base.png 柔化+湿边，无生图） | clips/watercolor.mp4 | 冷白纸底 + 三块淡蓝水洗 + 湿边加深 + 纸纹颗粒 + 外圈淡蓝晕；脚本 `scripts/style_watercolor.py` |
| 剪纸定格 | 程序化（base.png 色阶分层，无生图） | clips/papercut.mp4 | 3px 纸边白茬 + 纸片厚度 + 双层零模糊硬投影 + 静态纸纤维；脚本 `scripts/style_papercut.py` |
| 国风水墨 | 程序化（原图墨青分染 + 3px 墨线） | clips/ink.mp4 | 人物 1552px、提亮 1.10 提对比、宣纸底 + 虚化远山 + 朱红「盐」印；脚本 `scripts/style_fix4.py` |
| 低多边形 | 程序化（面片化回溶 40% 原图） | clips/lowpoly.mp4 | 11px 面片 + 青蓝轮廓光 + 提亮，保五官；脚本 `scripts/style_fix4.py` |
| 沙动画 | 绘图模型转译（全幅保留底） | clips/sand.mp4 | 灯箱金沙 + 飘落沙粒 + 暖光呼吸 |
| VHS 录像带 | 绘图模型转译（全幅保留底） | clips/vhs.mp4 | 扫描线 + 红蓝色差 + 噪点 + 跟踪亮带 + PLAY/REC/时间码 OSD |
| 蜡笔手绘 | 绘图模型转译（全幅保留底） | clips/crayon.mp4 | 粗纹纸 + 蜡质描边 + 低频纸纹 + 2 帧手绘抖动 |

原图在 `raw/`。前八种为透明底 PNG（抠底后合成），沙画 / VHS / 蜡笔三种保留原幅背景（灯箱、电视屏、纸面本身就是风格的一部分），合成只做横向推镜与质感叠加。

- 前八种：`scripts/make_styles.py`（已归档，见 git 历史）
- 后三种：`scripts/style_render_extra.py`，直接 `python3 scripts/style_render_extra.py sand vhs crayon` 出片

## 统一规格
- 1080×1920，24fps（黏土 12fps 抽帧后 2 倍延展，统一 52 帧），2.2 秒
- crf 29 压制，单条 50–650KB
- 呼吸周期统一 3.0 秒，底边落在 1160

## 加新风格
1. 用 `image_edit` 以 `assets/ip_a/base.png` 为参考，写明风格 + 保持设定 + 纯白背景 + 全身
2. `mediakit-cli image remove-image-background --scene general` 抠底
3. 在 `scripts/make_styles.py` 里加一个 `elif style=='xxx'` 分支
