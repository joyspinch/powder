# 粉末工坊 · POWDER —— 素材清单

> 位图与音效全部为本项目自制：位图由 `gpt-image-2.5` 生成后经洪泛抠底 / 裁边 /
> 缩放入库，音效由 Python 合成（22050Hz / 单声道 / 16bit PCM WAV）。
> 参考源 The Powder Toy（GPL-3.0）只提供**玩法思路**（元素粒子反应表），
> **没有取用任何素材**。

**总量**：位图 10 张（合计 521 KB）+ 音效 8 个（合计 70 KB）= 约 0.53 MB
（口径要求单项目 0.3~1.5 MB）。

## 一、位图（client/assets/）

| 文件 | 尺寸 | 字节 | 用途 | 生成提示词（英文） |
|---|---|---|---|---|
| `bg_board.png` | 384×384 | 401 KB | **噪点底板**：整块工坊石台地面，铺在网格区底 | seamless dark speckled charcoal stone workshop bench surface texture, fine grain and dust, flat even top-down lighting, fills the entire frame, no objects, no text |
| `sand.png` | 24×24 | 1.1 KB | 沙粒贴图（每格 6px，贴图 4 倍） | seamless texture of fine dry golden beach sand grains, top-down flat even lighting, fills the entire frame, tileable |
| `wood.png` | 24×24 | 1.3 KB | 木梁 / 木料贴图 | seamless texture of weathered warm brown oak plank wood grain, top-down flat even lighting, fills the entire frame, tileable |
| `wall.png` | 24×24 | 1.5 KB | 石砖贴图：石柱 / 容器壁 / 地面 / 灰烬 | seamless texture of old grey stone brick masonry wall, flat even lighting, fills the entire frame, tileable |
| `water.png` | 24×24 | 1.8 KB | 水滴贴图 | a single glossy blue cartoon water droplet splash, game sprite, centered, isolated on a pure black background |
| `oil.png` | 24×24 | 1.7 KB | 油滴贴图 | a single glossy dark olive green cartoon oil blob, game sprite, centered, isolated on a pure black background |
| `fire.png` | 24×24 | 1.4 KB | 火苗贴图（动画帧 1） | a single small bright orange cartoon flame with glowing yellow core, game sprite, centered, isolated on a pure black background |
| `fire2.png` | 24×24 | 1.6 KB | 火苗贴图（动画帧 2，与帧 1 按格子坐标交替） | a single tall yellow and orange cartoon flame with red tips, game sprite, centered, isolated on a pure black background |
| `smoke.png` | 24×24 | 1.7 KB | 烟团贴图 | a single soft round puff of grey cartoon smoke, game sprite, centered, isolated on a pure black background |
| `panel.png` | 512×96 | 117 KB | **底部工具面板底板**（金属条），材料槽画在它上面 | a long horizontal dark brushed steel workshop tool panel strip, riveted border, worn metal with faint amber accent stripe, flat front view, fills the entire frame, no text, no icons |

### 后处理（为什么 AI 图不能直接入库）

- AI 生成图**没有 alpha 通道、底色是纯黑**：精灵类（水/油/火/烟）先从四边做
  **黑底洪泛抠图**（只抠与边缘连通的暗色，主体内部的暗部保留），再裁透明边、
  缩放到显示尺寸的 2~4 倍。
- 满幅贴图类（底板/沙/木/砖/面板）不做抠图：整幅缩放，运行时按段拉伸贴图。
- 入库尺寸按显示尺寸的 2 倍以上取（格子 6px → 贴图 24px；底板 384×384 铺
  960×540 的网格区），避免放大糊。
- 找不到贴图时**退回纯色绘制**（`PowderGrid.ColorOf`），不崩。

## 二、音效（client/assets/sfx/）

| 文件 | 字节 | 触发时机 | 合成方式 |
|---|---|---|---|
| `click.wav` | 1.1 KB | UI 按钮点击、键盘切材料 | 1.18kHz 方波 + 1.76kHz 正弦，5ms 起音 |
| `paint.wav` | 3.4 KB | 喷洒材料（沙/油/火/木） | 低通噪声 + 指数衰减包络（沙沙声） |
| `erase.wav` | 2.8 KB | 右键擦除格子 | 下滑低通噪声 |
| `splash.wav` | 5.6 KB | 喷洒水 | 900→160Hz 指数下滑正弦 + 水声噪声 |
| `ignite.wav` | 7.3 KB | 火点燃木/油（有冷却限频） | 宽带噼啪噪声 + 70Hz 低频火声 |
| `levelup.wav` | 13.4 KB | 关卡完成 | C-E-G-C 上行琶音（铃状包络） |
| `fail.wav` | 11.8 KB | 关卡失败（目标损毁 / 超载） | 420→70Hz 下滑锯齿 |
| `win.wav` | 24.8 KB | 全部通关（结算画面） | 六音号角式旋律 |

音效走公共包 `Game.Foundation.SfxBank`：`SfxBank.LoadAll("assets/sfx", names)`
磁盘优先 + 内嵌兜底，`bank.Play(name, gain, cooldownMs)` 限频；**没有声卡时
整个音效库静默失效，游戏照常跑**。

## 三、可直接取用

无。本项目的位图与音效全部自制，第三方素材仅作玩法参考（The Powder Toy，
GPL-3.0，不取用任何文件）。
