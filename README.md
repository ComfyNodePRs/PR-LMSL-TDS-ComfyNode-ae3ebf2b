# TDS 太极调度层 · ComfyUI 节点

把「这台机器此刻还能不能吃下这一档」变成工作流能读到的输入。

显存爆掉之前，ComfyUI 不会提醒你；等 OOM 了，前面几十秒的采样全白跑。本包只做一件小事：在出片之前，让工作流自己知道显存还剩多少、当前授权版位能开到多大。

> 本包是**桥接薄壳**。真正的调度内核在 [tds-core](https://github.com/mxh678988/LMSL-TDS)，需要完整体验（桌面应用、本地模型运行时、显存分层调度）请用**太易 · 紫梅桌面**（Microsoft Store，上架审核中）。

## 节点：TDS 状态读取（显存/版位）

| 位置 | 说明 |
|---|---|
| 分类 | `TDS/状态` |
| 输入 | `vram_budget_gb`（可选，默认 0）：计算占用百分比的预算；填 0 按物理显存总量算 |
| 输出 1 | `report_json`：完整状态 JSON（显存 + 版位 + 时间戳） |
| 输出 2 | `pressure`：`low` / `mid` / `high` / `critical` / `unknown` |
| 输出 3 | `used_pct`：占用百分比（浮点，可直接接条件分支或数学节点） |

`report_json` 结构示例：

```json
{
  "node": "TDSSystemProbe",
  "node_version": "0.1.0",
  "generated_at": "2026-12-30T02:40:00Z",
  "vram": {
    "available": true, "index": 0, "device": "NVIDIA GeForce RTX 3060",
    "total_mb": 12288.0, "free_mb": 9010.5, "used_mb": 3277.5,
    "allocated_mb": 2800.1, "reserved_mb": 3020.0
  },
  "vram_budget_gb": 0.0,
  "used_pct": 26.7,
  "pressure": "low",
  "pressure_note": "本节点自定阈值，非引擎四象策略结论",
  "tds": {
    "available": true,
    "edition_caps": {"edition": "pro", "max_params_b": 1000, "max_ctx": 131072},
    "license": {"state": "licensed", "edition": "pro", "label": "专业版", "redacted": ["license_file", "serial", "machine_fingerprint"]}
  }
}
```

典型用法：把 `used_pct` 接到「条件分支」上，高于阈值就走小分辨率 / 少帧数的分支，低于阈值走高质量分支——同一条工作流在 8G 和 24G 卡上都能跑，不用维护两份。

## 安装

**方式一（当前可用，推荐）**：

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/mxh678988/LMSL-TDS-ComfyNode.git
pip install -r requirements.txt
```

**方式二（已在 Comfy Registry 收录）**：版本 `0.1.0` 已转为 `NodeVersionStatusActive`，可在 ComfyUI-Manager 的 `Custom Nodes Manager` 里搜 `lmsl-tds-nodes` 安装，或用 comfy-cli：

```bash
comfy node install lmsl-tds-nodes
```

> `comfy node install` 依赖 ComfyUI-Manager 的 `cm-cli`，而 comfy-cli 只在 Manager 以 **pip 包形态**（`comfyui_manager`）安装时才启用该集成。Manager 若是以 git clone 方式放在 `custom_nodes/` 下（legacy clone），这条命令会报 `ComfyUI-Manager not found`——那是 comfy-cli 的既定限制，不是本包的问题，改用 Manager GUI 安装即可。
>
> Windows 上使用 `comfy node install` / `comfy node publish` 前，请确认 `git` 在 PATH 中，否则 comfy-cli 会报 `Bad git executable`，或静默退化为全量打包。

`tds-core` 未安装时节点仍能加载，只是 `tds` 字段降级为 `available: false`，显存部分照常工作。

## 边界（先说清楚，免得误会）

- **`pressure` 是本节点自定的简化分级**（阈值 60 / 80 / 92），**不是**引擎内部的「四象压力」策略结论。名字相近，不是一回事。
- 节点**只读**：不改显存状态、不干预调度、不落盘、不联网。
- **授权信息脱敏**：只输出 `state` / `edition` / `label` / `days_left`；`license_file`（含本机路径）、`serial`、`machine_fingerprint` 一律剔除并在 `redacted` 里注明——工作流经常被截图分享，这些不该跟着外泄。
- 依赖缺失、CUDA 不可用、读取异常都会返回可读的降级 JSON，**不会抛异常**，也不会让 ComfyUI 因为本包加载失败。

## 许可

- 本仓库（桥接层）：**Apache-2.0**，见 [LICENSE](LICENSE)。
- 运行时依赖 `tds-core`：**分层许可**（社区层 Apache-2.0 / 引擎本体商业许可），完整清单见 [NOTICE.md](https://github.com/mxh678988/LMSL-TDS/blob/main/NOTICE.md)。
- 本仓库不含 `tds/core`、`tds/kv`、`tds/security` 的任何实现代码，只 import 公共入口。

## 相关

- 调度内核：[LMSL-TDS](https://github.com/mxh678988/LMSL-TDS)（`pip install tds-core`）
- 官网 / 文档：<https://mxh678988.github.io/LMSL-TDS/>
