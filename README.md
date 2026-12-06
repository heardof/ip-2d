# 吃饭不放盐 · 2D 角色资产库

个人科普/教学视频用的可复用 2D 角色 IP。一个主角两套体能：**A 少年版**（头身比 1:5，正片主讲）和 **B Q 版**（头身比 1:4.5，吉祥物、表情包、封面）。每期视频直接调用这里的立绘与姿态，不用重画。

![A 版姿态](assets/demo/A_poses.png)
![B 版姿态](assets/demo/B_poses.png)

## 目录

```
assets/
  ip_a/                 A 少年版
    base.png            正面母版（透明，1254×1881）
    p_blink.png         眨眼补丁（与母版像素级对齐，局部贴脸）
    p_talk.png          说话补丁（口型微张，同上）
    gestures/           挥手 / 指向 / 摊手
    walk/               侧身走路 4 帧循环
  ip_b/                 B Q 版
    base.png            正面母版（透明，1254×1881）
    eyes_closed.png     闭眼（整图替换）
    happy.png           开心大笑
    expressions.png     三种表情横向拼图
    gestures/           挥手 / 指向 / 摊手 / 说话张口
    walk/               n1–n4 侧身走路 4 帧循环
  rig_a/                A 版正面骨架图层 + 关节轴心
    body.png / armL.png / armR.png / legL.png / legR.png
    pivots.json         armL(420,486) armR(868,486) legL(566,742) legR(722,742)
assets/transition/       ★ 主用：透视镜转场，不占视频时长
  A_lens_in.mp4         0.8s，全身 → 眼睛推镜 → 收黑，接正片第一帧
  B_lens_in.mp4         0.8s，Q 版同款
  A_lens_out.mp4        0.7s，正片末尾 → 收回到眼睛 → 黑
  B_lens_out.mp4        0.7s
assets/audio/          ★ 固定男主人声（一条声线用到底）
  voice_main_youth.wav 定版声线：青春明亮男大（F0≈197Hz）
  voice_open_youth.wav 开场句「大家好，我是吃饭不放盐。」2.08s
  voice_c1_cool.wav    清冷低沉少年音（已弃用，留档）
  voice_c2_bright.wav  明亮元气但偏胸声（已弃用，留档）
  voice_c3_narrator.wav 旁白腔（备选）
  voice_c3_narrator.wav 纪录片旁白音（备选）
  voice_open_hello.wav 开场固定口播，2.19s，对齐 0.36s 起播
assets/branding/
  badge_vertical.png    竖排角标（透明底，常驻）
  badge_horizontal.png  横排角标
  avatar_mark.png       圆形头像章
assets/opening/v3/        ★ 个人 IP 开场（3.4s，人先出场）
  A_open_3s_9x16.mp4    竖屏 1080×1920
  B_open_3s_9x16.mp4    Q 版竖屏
  A_open_3s_16x9.mp4    横屏 1920×1080
  B_open_3s_16x9.mp4    Q 版横屏
assets/opening/optional/
  title_5s.mp4          旧的长片头（5s），不推荐，仅留档
  end_6s.mp4            旧的长片尾（6s），不推荐，仅留档
assets/styles/          ★ 风格适配（同一角色 8 种动画语言）
  README.md             风格对照表与复刻步骤
  raw/                  8 张风格转译母图（透明底）
  clips/                8 条 2.2s 样片
  styles_poster.jpg     八宫格总览
assets/demo/            成品演示
  A_actions.mp4        站立（呼吸/眨眼/说话）→挥手→指向→摊手，8.4s
  A_walk.mp4           侧身走路循环，3s
  A_idle.mp4           纯站立讲解，5s
  B_actions.mp4        站立→挥手→指向→摊手，7.8s
  B_walk.mp4           侧身走路循环，2.7s
  A_poses.png 等        姿态总表
style-bible.json        色板 / 字体 / 版式规矩
characters.json         角色参数与动作清单
docs/RIG.md             合成与绑定说明（画布、缩放、轴心、补丁）
voice.json              音色 / 固定口播 / 音效 / 混音链路的机器可读规范
docs/VOICE.md           音色规范、固定口播、开源 TTS 方案（Kokoro）
build.sh                一条命令重建与自检（check / sync / captions / audio / opening / styles / all）
assets/captions/        开场、片尾的 SRT 字幕与纯文本台词（`bash build.sh captions` 重出）
scripts/compose.py      把一个序列帧目录打包成 mp4
scripts/make_opening.py 开场 v3 生成器（四版：A/B × 竖/横）
scripts/tts_kokoro.py  用 Kokoro-82M 本地合成固定人声
scripts/mix_opening_vo.sh  人声+音效混进开场四版（换声线可一键重出）
scripts/mix_opening_sfx.sh 把花字/光带音效混进配音版开场
legacy/                 已废弃的手写矢量方案（仅留档，不再迭代）
```

## 配音

一条声线贯穿所有期，开场固定一句「大家好，我是吃饭不放盐。」（2.19s，0.36s 起播、2.55s 收在光带之前）。详见 `docs/VOICE.md`。

- **定版声线 `assets/audio/voice_main_youth.wav`**：20 岁青春男大、明亮清透、尾音上扬；不要低沉气声、不要胸声闷
- 后续所有动画台词统一以它作参考音（`audio_to_audio_plus`，参考 @音频1），音色不许漂
- 已混好配音的开场：`assets/opening/v3/*_vo.mp4`（四版，仍为 3.0s）
- 配音 + 音效成片：`*_vo_sfx.mp4`（人声 0.36s 起、咔 0.86s、呼鸣 2.52s；`scripts/mix_opening_vo.sh <声线wav>` 一键重出）
- 旧低沉声版本留档：`*_vo_c1.mp4` / `*_vo_sfx_c1.mp4`
- 本地开源方案：Kokoro-82M（Apache-2.0，82M，CPU 可跑，中文 103 音色）——`python3 scripts/tts_kokoro.py --text "..." --out x.wav`

## 花字

- 默认竖排（style-bible「标题竖排、右对齐、一次只出现一行」）：`吃饭不放盐` 五字竖列在左上，右挂竖向紫色渐变线
- 想回横排旧版：`OP_FLAT=1 python3 scripts/make_opening.py`
- 手势姿态为硬切换（手势层是整身重绘，交叉淡化会在中段露出母版旧手）

## 片尾

- 生成：`python3 scripts/make_closing.py`（A/B × 竖/横，3.5s / 84 帧；`--who b` 只出 Q 版）
- 配音：`bash scripts/mix_closing.sh` → `assets/closing/closing_{9x16,16x9}_vo.mp4`（`vo_line_close.wav` 0.30s 起）

## 动作清单

| 动作 | A 少年版 | B Q 版 |
| --- | --- | --- |
| 呼吸（±1%，周期 3.2s） | ✅ 程序化 | ✅ 程序化 |
| 眨眼 | ✅ 局部补丁，不跳帧 | ✅ 整图替换 |
| 说话（8fps 交替） | ✅ 局部口型补丁 | ✅ 张口整图切换 |
| 正面摆臂 ±10° | ✅ rig_a 切层旋转 | — |
| 侧身走路 | ✅ 4 帧循环 | ✅ 4 帧循环 |
| 挥手 | ✅ | ✅ |
| 指向 | ✅ | ✅ |
| 摊手 | ✅ | ✅ |

> 侧面姿态靠绘图模型生成，正面手部姿态也用姿态图而不是旋转原画——旋转会把袖子撕开。

## 合成规矩

- 画布 720×1080，底色 `#0E1116`，角色统一缩放到高 940，底边对齐 y=1030
- 呼吸为整帧缩放 ±1%，不改构图
- 姿势切换用 0.1s 交叉淡化，避免整图跳帧
- 输出 `ffmpeg -framerate 24 -i f%04d.png -c:v libx264 -preset slow -crf 29 -pix_fmt yuv420p`
- 转场画布 1080×1920（竖屏）：0.8s 从整身推到眼睛、再收黑，直接接内容，不单独占用时长
- 品牌识别靠常驻角标，不靠片头卡

## 开场 v3（光带擦除版）

`python3 scripts/make_opening.py` 一次出四版：A/B × 9:16/16:9，72 帧 / 3.0s / 24fps。

| 时间 | 内容 |
| --- | --- |
| 0 – 0.62s | 人物从右侧滑入（惯性缓出 + 地面投影），不占时长、不做片头卡 |
| 0.95 – 2.30s | 挥手（与站立姿态 0.12s 交叉），左上花字「吃饭不放盐」，左下钩子数据 |
| 2.32 – 2.50s | 花字、数据一起淡出，花字轻微上浮，画面只剩人物 |
| 2.52 – 2.98s | 光带从左侧扫过：亮核 + 三层辉光 + 横向光丝，带 6–11° 倾斜，卡片从光带**后侧**揭开；人物在光带到达前先溶解，避免被竖线切断 |
| 2.98 – 3.0s | 纯内容卡（EP.01 钠藏在哪儿 + 三条钠含量条），标题上滑、数值淡入 |

- 竖屏：人物高 1500 / 底边 1790 / 中线 762（B 版 1500 / 1800 / 762）；花字 56px，钩子 52px
- 横屏：人物高 968（A）/ 985（B）、底边 1030 / 1036、中线 1395；花字 62px，钩子 54px
- 卡片：竖屏文字压左上、条形图竖排；横屏文字压左下、条形图放右侧
- 擦除用 `reveal = clamp((x - (band - 58)) / 56)`，光带与边界都随高度斜 0.10，边缘被辉光盖住，不出现硬竖线

## 本地预览

直接打开 `index.html`（视频与素材都在同目录，双击即可，无需服务器）。

## 使用

```bash
git clone https://github.com/heardof/ip-2d.git
```

取 `assets/ip_a/base.png` 或 `assets/ip_b/base.png` 作为立绘底，按 `docs/RIG.md` 叠补丁和姿态，导出序列帧后用 `scripts/compose.py` 打包。

## 规矩

- 角色形象、配色、字体一套到底，不外借、不改比例
- 新动作以**姿态图**放入 `gestures/`，不要靠旋转/拉伸原画
- 每张新素材必须是透明底 PNG、全身完整、构图与原版一致
