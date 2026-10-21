# 粉末工坊 · POWDER —— 素材清单

> 位图全部由 `client/tools/bake_assets.py` **程序化烘焙**（自有代码，零外部
> 素材、可复现、不依赖任何生成服务）；音效由 Python 合成（22050Hz / 单声道 /
> 16bit PCM WAV）。参考源 The Powder Toy（GPL-3.0）只提供**玩法思路**（元素
> 粒子反应表），**没有取用任何素材**。
>
> **改色改图只改三处**：`bake_assets.py` 的调色板 → `client/src/PowderPalette.zan`
> （画布 UI）→ `client/assets/skins/powder/skin.css`（标准库控件）。三处对齐，
> 画布上的 HUD 与设置浮层才是同一套观感。

**总量**：位图 22 张（合计 97 KB）+ 皮肤包 1 份（4.4 KB）+ 音效 8 个（70 KB）
= 约 0.17 MB。

## 一、烘焙脚本

```powershell
python client/tools/bake_assets.py            # 默认写 client/assets/
python client/tools/bake_assets.py --assets <dir>
```

脚本一次烘出下面三组位图，全部带 alpha 的地方都做羽化；随机数全部定种子，
同样的输入永远得到同样的图。

## 二、位图（client/assets/）

### 2.1 底板

| 文件 | 尺寸 | 字节 | 用途 | 做法 |
|---|---|---|---|---|
| `bg_board.png` | 960×540 | 89.5 KB | **工坊石台**（铺在网格区底） | 不规则条石（行高/块宽随机、每行错缝）+ 2~3px 缝隙 + 8×5 低频噪声斑驳 + 8 块大半径烟熏/油渍 + 轻暗角 |

**为什么不用高频噪点**：上一轮那张底板是 AI 生成的"细密噪点石台"，整块画面
都在动，实际看不见结构，格子弹上去更像铺了一层沙。这轮换成**低频有结构**：
大块条石看得见接缝与错缝，污渍是局部的暗斑。噪声场的"细胞数"只取 8×5
（放大后是大片斑驳），不是逐像素噪点。

### 2.2 格子贴图（24×24 = 格子 6px 的 4 倍）

| 文件 | 字节 | 材质 | 做法 |
|---|---|---|---|
| `sand.png` | 0.7 KB | 沙 | 暖金底 + 双频颗粒 + 上左亮/下右暗（低对比，避免平铺出格） |
| `wood.png` | 1.2 KB | 木梁 | 横向木纹 + 结疤 + 上下明暗（贴成 6px 高的木梁时读作一根圆木） |
| `wall.png` | 0.6 KB | 石柱 / 容器 / 地面 | 整块石头 + 低频斑驳 + 上下明暗 + 左沿亮边（**不画砖缝**：格子只有 6px，砖缝缩到不足 1px 会糊成噪点） |
| `ash.png` | 0.8 KB | 灰烬 | 灰色细粉 + 上沿微亮 |
| `water.png` | 0.8 KB | 水（帧 1） | 圆润水滴 + 左上高光 + 斜向波光带 |
| `water2.png` | 0.8 KB | 水（帧 2） | 同上，高光与波光带位置错开 → 两帧交替 = 水面波光 |
| `oil.png` | 0.6 KB | 油 | 暗橄榄油滴 + 中心更厚（更暗）+ 两处镜面反光 |
| `fire.png` | 0.5 KB | 火苗（帧 1） | 泪滴形火苗：红尖 → 橙身 → 黄芯，边缘 1~2px 羽化 |
| `fire2.png` | 0.5 KB | 火苗（帧 2） | 更高的火苗（更黄的芯）→ 两帧交替 + 每格抖动 = 在烧 |
| `smoke.png` | 0.7 KB | 烟 | 软圆烟团，**alpha 向上渐隐**（上缘趋 0，像在飘散）+ 左上受光 |

材质贴图找不到时**退回纯色**（`PowderGrid.ColorOf` → 色板里的兜底色），不崩。

### 2.3 UI 底板（九宫格可拉伸）

引擎**没有 border-image**，所以 UI 底板自己切 9 块（`PowderPaint.NineSlice`
用 `CDraw.BlitSource` + `Canvas.BlitImage` 裁源矩形拼）。因此每张底板的
**细节全在角上**（切角、铆钉、托架），中间保持平滑——中间会被横向拉到
1200px，放噪声就成条纹了。

| 文件 | 尺寸 | 字节 | 用途 | 九宫格切角 |
|---|---|---|---|---|
| `ui_panel.png` | 64×64 | 0.4 KB | 面板底板（顶栏 / 图纸卡 / 浮层 / 战绩框） | 14px |
| `ui_plate.png` | 48×36 | 0.3 KB | 次要按钮常态 | 10px |
| `ui_plate_hi.png` | 48×36 | 0.3 KB | 次要按钮悬停 | 10px |
| `ui_plate_down.png` | 48×36 | 0.3 KB | 次要按钮按下 | 10px |
| `ui_plate_primary.png` | 48×36 | 0.3 KB | 强调按钮常态（炉火橙） | 10px |
| `ui_plate_primary_hi.png` | 48×36 | 0.3 KB | 强调按钮悬停 | 10px |
| `ui_plate_primary_down.png` | 48×36 | 0.3 KB | 强调按钮按下 | 10px |
| `ui_slot.png` | 64×48 | 0.3 KB | 材料槽（凹陷） | 12px |
| `ui_slot_on.png` | 64×48 | 0.4 KB | 材料槽（选中：抬起 + 炉火橙描边 + 内发光） | 12px |
| `ui_rail.png` | 48×16 | 0.1 KB | 进度条金属导轨（上沿黄铜唇口 + 深色内槽 + 两端铆钉） | 8px |
| `ui_strip.png` | 64×80 | 0.3 KB | 底部工具条（黄铜唇口 + 深钢台面 + 角上铆钉） | 14px |

进度条的"火焰填充"是运行时画的（竖向渐变 + 亮前沿 + 火星），不是贴图——
填充比例每帧都变，贴图做不到。

## 三、皮肤包（client/assets/skins/powder/skin.css）

- 位置：源码在 `client/assets/skins/powder/`，构建时拷到
  `build/powder/skins/powder/`（**必须与 exe 同级**，`Gui.Styling.Skin.Roots`
  查的是 `exe/skins/` 与 `exe/assets/skins/`）。
- 控件基线 `base.css` **不拷**：zanc 会自动内嵌 stdlib 的 Gui 皮肤基线
  （含 base.css 与 dark/light），运行时 `Skin.BaseCss()` 磁盘找不到就回落到
  内嵌那份——exe 旁再放一份反而会盖住内嵌的新基线。
- 启动：`host.App().UseSkin("dark")` 之后 `UseSkin("powder")`（顺序反了会被
  默认皮肤盖回去）。
- 令牌：`:root` 覆写 `--primary(+hover/pressed)`、`--bg-primary/secondary/
  tertiary/hover/active/disabled`、`--text-primary/secondary/tertiary/disabled/
  inverse`、`--border-primary/secondary/hover/focus`、`--divider`、`--overlay`、
  `--shadow-color`、`--scrollbar*`、`--tooltip-*`、`--radius-*` 与
  `--border-radius-*`、`--border-width`、`--font-size-*`。
- 规则：`button`（常态/hover/active/focus/`.primary` 三态/`:disabled`）、
  `label`、`panel.card, card`（设置浮层那张卡）+ 标题色。
- **圆角两组令牌都写**：真正生效的是 `--border-radius-*`（Theme 字段
  `borderRadiusSmall/Medium/Large`），`--radius-*` 只在本皮肤自己的规则里
  有效（消费 `var(--radius-small)` 之类）。漏一组就会出现"改了没反应"。

## 四、音效（client/assets/sfx/）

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

## 五、可直接取用

无。本项目的位图与音效全部自制（程序化烘焙 / 本项目脚本合成），第三方素材
仅作玩法参考（The Powder Toy，GPL-3.0，不取用任何文件）。
