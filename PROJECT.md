> **v2（2026-11）**：已基于 `common/kit` 重写，现行说明见 [README.md](README.md)；下文描述的是 v1（源码在 `legacy/src-v1/`）。

# 粉末工坊 · POWDER —— 格子沙盒元素模拟

> 一个格子沙盒（falling-sand）游戏：喷洒沙/水/油/火/木，看它们按物理规则
> 流动、燃烧、蔓延，照着图纸把活干完。
> 素材清单见 [`client/ASSETS.md`](client/ASSETS.md)；交付标准见 zan-lang 仓库的
> `docs/REAL_GAME_STANDARD.md`。

## 玩法

**世界**：160×90 的网格，每格 6 像素。格子记录"一种材料 + 一个年龄"。

| 材料 | 行为 |
|---|---|
| 沙 | 下落 → 斜下滑 → 停住 |
| 水 | 下落 → 斜着淌 → 沉过油（油比水轻）→ 水平铺开 |
| 油 | 下落 → 浮在水面上不动 → 可燃 |
| 火 | 寿命 45 帧，遇水立刻熄灭 → 点燃相邻木/油 → 没有可燃物就上烧 |
| 烟 | 上升，寿命 40 帧后消散 |
| 木 | 静态，被相邻的火点燃后变成火，烧完原地留灰 |
| 墙 | 静态（石柱 / 容器 / 地面） |
| 灰 | 木烧完的残留 |

**操作**

| 输入 | 作用 |
|---|---|
| 数字键 `1`~`5` | 选材料：沙 / 水 / 油 / 火 / 木 |
| `0` | 切橡皮模式（也可以一直用右键擦） |
| `[` `]` | 笔刷大小 1~5 格（边长） |
| 按住**左键**在网格上拖 | 持续喷洒当前材料（只填空格，不覆盖已有材料） |
| **右键** | 擦除格子（什么都能擦——擦掉图纸结构会导致关卡失败） |
| `Esc` | 设置浮层（笔刷大小 / 音效 / 网格辅助线） |
| 空格 | 当前画面的主操作（开始 / 下一关 / 重来） |

**关卡与目标**（右侧"图纸"卡片实时显示进度）

1. **第一关 · 引火**：木架横在两根石柱上——用火从下面点它，等火自己烧过去。
   目标：烧尽木架（**灰烬数**达到初始木格数才算数，擦掉木架不算）。
2. **第二关 · 灌水**：把水浇进石杯，攒够 60 格。
3. **第三关 · 堆沙**：石台上有道料槽，把沙灌进去堆到标线（槽里 25 格）。
4. **第四关 · 燃油**：点燃油，火会顺着油烧过去再爬上木梁（两个目标都要达成）。
5. **第五关 · 合流**：左边装水、右边烧木，两件事都得干完。

**失败与成长**

- 失败：目标损毁（擦掉木架/结构）或工坊超载（材料超过 5000 格）→ 停工浮层，可重来。
- 成长：累计通关数、最佳通关用时、累计投放材料格数写进存档，菜单与结算可见。

**结算**：全部通关进结算画面——本局用时 / 完成关卡数 / 本局投放材料量，
外加累计战绩。

## 确定性

模拟是**确定性**的：扫描顺序写死（自下而上、从左往右），随机只来自显式
种子（斜坡左右选择、水平流向平手时用）。同一关同一批输入必然得到同一张网格
——`client/tests/powder_test.zan` 里有"同种子两次模拟结果完全一致"的断言。

## 目录

    powder/
      client/
        src/          玩法与渲染代码（11 个 .zan，分模块）
        assets/       22 张位图 + skins/powder/skin.css + sfx/ 下 8 个 WAV
        tests/        powder_test.zan（96 条断言）
        tools/        build.ps1 / test.ps1 / bake_assets.py（位图烘焙脚本）
      build/          编译产物（不入库）

`client/src/` 模块划分：

| 文件 | 职责 |
|---|---|
| `main.zan` | GuiHost 入口 |
| `PowderGame.zan` | 状态机：菜单 / 游戏中 / 过关 / 结算 / 失败，输入与音效触发 |
| `PowderGrid.zan` | 网格与材料表（材料号、直方图统计；兜底色取自色板） |
| `PowderSim.zan` | 元素更新规则（确定性模拟） |
| `PowderTools.zan` | 画笔与材料选择 |
| `PowderLevel.zan` | 关卡图纸、目标判定、损毁判定 |
| `PowderPalette.zan` | **项目唯一色板**（铁灰 + 炉火橙 + 黄铜） |
| `PowderPaint.zan` | 画布美术原语：九宫格切图、带阴影/描边的文字 |
| `PowderFx.zan` | 短促反馈（放置/擦除的涟漪） |
| `PowderView.zan` | 渲染 + 贴图加载（CDraw.BlitImage 真实位图 + 美术底板） |
| `GameShell.zan` | 存档（累计通关/最佳用时/累计投放/峰值）+ 设置浮层 |

## 界面

- **皮肤包**：`client/assets/skins/powder/skin.css`（工坊风：铁灰 + 炉火橙 +
  黄铜）。构建时拷到 `build/powder/skins/powder/`；控件基线 `base.css`
  **不拷**（zanc 自动内嵌 stdlib 的 Gui 皮肤基线，运行时磁盘找不到就回落内嵌
  那份）；启动时 `UseSkin("dark")` 之后 `UseSkin("powder")`（顺序反了会被盖回去）。
- **画布 UI**：面板 / 按钮 / 材料槽 / 进度条导轨 / 底部工具条都走美术底板，
  九宫格由 `PowderPaint.NineSlice` 自己切（引擎没有 border-image）。
- **颜色**：一律从 `PowderPalette` 取；皮肤包里的同名色值与它对齐。

## 编译

```powershell
# 用干净的包 worktree 编译（公共包在它的 packages/ 下）
pwsh -File client/tools/build.ps1 -PackageProject "$env:ZAN_HOME"

# 或者指向 zan-lang 仓库本体
$env:ZAN_HOME = 'D:/path/to/zan-lang'
pwsh -File client/tools/build.ps1
```

`build.ps1` 会自己找编译器：`$ZANC` → `$ZAN_HOME/build/zanc.exe` → PATH 上的
`zanc` → 本项目旁边的 `zan-lang/build/zanc.exe`。产物在 `build/powder/Powder.exe`，
`client/assets/` 会同时拷一份到 exe 旁边（运行时磁盘优先，换图即生效），
皮肤包拷到 `build/powder/skins/`（exe 同级，`Skin.Roots` 才找得到）；控件基线
`base.css` 由编译器内嵌，不手工拷。

## 位图烘焙

位图全部由脚本程序化生成（可复现，不依赖外部服务）：

```powershell
python client/tools/bake_assets.py
```

底板、格子贴图、UI 底板都由这一个脚本烘出；改配色先改脚本里的调色板，
再改 `client/src/PowderPalette.zan` 与 `skin.css`（三处对齐）。

## 测试

```powershell
pwsh -File client/tools/test.ps1 -PackageProject "$env:ZAN_HOME"
```

三段全绿才算过：

```
powder_test_OK                 # 玩法断言（96 条）：材料规则 / 画笔 / 关卡判定 / 确定性 / 完整流程 / UI 底板与皮肤包
powder_SAVE_OK runs=1 -> runs=2   # 第一遍进程写存档，第二遍（新进程）读回
powder_SMOKE_OK                # 无头冒烟跑满帧自行退出
```

存档落在 `build/powder/savetest/`（临时目录，不碰玩家机器上的
`%LOCALAPPDATA%/Powder`）。

## 运行与调试开关

| 环境变量 | 作用 |
|---|---|
| `POWDER_SMOKE=1` | 无头冒烟：直接进关卡，跑满 `POWDER_FRAMES` 帧后自行退出 |
| `POWDER_FRAMES=<n>` | 冒烟帧数（默认 120） |
| `POWDER_DEMO=1` | 演示：在空地自动放火/水/沙（截图验收用） |
| `POWDER_DEMO=2` | 演示：一直往木架点火烧，演示"关卡完成"浮层 |
| `POWDER_DEMO=3` | 演示：直接进结算画面 |
| `POWDER_DEMO=4` | 演示：直接弹出设置浮层（皮肤包验收用） |
| `POWDER_SAVE=<dir>` | 存档目录（测试脚本用临时目录） |

截图（抓窗口像素，不是后端画布）：

```powershell
$env:POWDER_DEMO = '1'
python "$env:ZAN_HOME/scripts/shot_window.py" `
    build/powder/Powder.exe build/powder/shot.png 5 build/powder
```

## 参考源与授权边界

- **参考**：The Powder Toy（GPL-3.0）——只借鉴**元素粒子反应表与模拟/渲染分层
  的思路**，没有取用任何素材文件。
- **红线**：本项目所有位图由 `client/tools/bake_assets.py` **程序化烘焙**（自有
  代码，零外部素材），音效由本项目脚本合成，无第三方素材授权问题。
