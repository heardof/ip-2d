# 同一角色的动画风格适配

一套角色，八种动画语言。母版沿用 `assets/ip_a/base.png`，只做风格转译，不改设定。

| 风格 | 生成方式 | 样片 | 关键处理 |
| --- | --- | --- | --- |
| 像素风 16-bit | 绘图模型转译 + 程序化 | clips/pixel.mp4 | 低分辨率采样 + 24 色量化 + 扫描线 + 逐像素放大 |
| 黏土定格 | 绘图模型转译 + 程序化 | clips/clay.mp4 | 12fps 抽帧 + 微抖动 + 顶光 + 次表面柔光 |
| 三维卡通 | 绘图模型转译 + 程序化 | clips/toon3d.mp4 | 三点光 + 轮廓光 + 缓推 + 软阴影 |
| 美式漫画 | 绘图模型转译 + 程序化 | clips/comic.mp4 | 粗描边 + 网点 + 分格黑框 + 6 阶色 |
| 水彩手绘 | 绘图模型转译 + 程序化 | clips/watercolor.mp4 | 纸纤维底 + 边缘晕染 + 轻微漂移 |
| 剪纸定格 | 绘图模型转译 + 程序化 | clips/papercut.mp4 | 双层硬投影 + 纸纹 + 轻微摆动 |
| 国风水墨 | 绘图模型转译 + 程序化 | clips/ink.mp4 | 宣纸底 + 淡墨远山 + 朱红印章 |
| 低多边形 | 绘图模型转译 + 程序化 | clips/lowpoly.mp4 | 面片化 + 冷光轮廓 + 软影 |

原图在 `raw/`，全部透明底 PNG；合成参数见 `scripts/make_styles.py` 的 `render()` 分支。

## 统一规格
- 1080×1920，24fps（黏土按 12fps 抽取），2.2 秒循环
- crf 29 压制，单条 50–650KB
- 呼吸周期统一 3.0 秒，底边落在 1160

## 加新风格
1. 用 `image_edit` 以 `assets/ip_a/base.png` 为参考，写明风格 + 保持设定 + 纯白背景 + 全身
2. `mediakit-cli image remove-image-background --scene general` 抠底
3. 在 `scripts/make_styles.py` 里加一个 `elif style=='xxx'` 分支
