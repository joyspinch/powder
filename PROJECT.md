# 沙盒反应炉 —— 2D 元素粒子沙盒

> 本文件是 powder 项目的落地说明。**素材清单见 `client/ASSETS.md`**，全局规格见工作区根的 `ASSET-PIPELINE.md`。

## 参考源与授权边界

- **参考**：The Powder Toy（GPL-3.0，**零位图素材**）
- **抄什么**：抄元素粒子反应表、热量传导、重力/压力、绘制层与模拟层分离的架构。元素表数值自行推导。

**红线与差异**：

- The Powder Toy 无任何可取用素材，只借鉴**元素表与程序化绘制思路**。
- 元素图标（100 张 16×16）如需出图，按程序化生成路线，不占画师人力。
- 音频采用运行时合成（沙沙/爆裂/低鸣），不出 ogg 文件。

## 渲染路线

**全程序化**，零位图。元素颜色是代码常量表（100 元素 × 主色/发光色），不产出图片文件。

## 目录

    powder/
      client/       src/ 源码、assets/ 素材、data/ 数据、skins/ 皮肤、tools/ 脚本、tests/ 用例
      build/        编译产物（不入库）

所有命令都在**项目根**下执行（路径相对项目根）。

## 编译

```powershell
$env:ZAN_HOME = 'D:/project/zan-lang'   # 编译器与 stdlib 同源；公共包在它的 packages/ 下
pwsh -File client/tools/build.ps1
```

ZAN_HOME 指向 zan-lang 仓库时用它的 `build/zanc.exe` 与 `stdlib/`；不设则用 PATH 上的 `zanc`。
编译时加 `--package-project $env:ZAN_HOME` 可直接吃仓库里的 `packages/`。

## 测试

```powershell
pwsh -File client/tools/test.ps1     # 无头冒烟：跑满 90 帧后自行退出
```

工作区批量冒烟：在 zan-lang 仓库侧跑 `pwsh -File scripts/smoke_all_game_projects.ps1`（一次跑完仓库外全部游戏项目）。

## 当前状态

骨架可编译可运行（90 帧无头冒烟通过）：粒子场、元素反应、热量传导。

## 后续（按优先级）

1. 接入真实位图 sprite 与音效（素材见 `client/ASSETS.md`）。
2. 补玩法深度：参照源的关卡/数值/AI 三个维度逐项对齐。
3. 需要时再评估联网（`legend` 有服务端可参考）。