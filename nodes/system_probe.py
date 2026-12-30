"""TDS 状态读取节点：把本机显存压力与授权版位变成工作流可用的输入。

为什么做这个节点
----------------
ComfyUI 工作流里最缺的不是模型，而是「此刻这台机器还能不能吃下这一档」。
显存爆掉之前没有任何一环会提醒你；等到 OOM，前面几十秒的采样全白跑。
本节点把两件事摊开给工作流看：

1. 显存：总/空闲/已分配/已保留，以及按预算算出的占用百分比；
2. 版位：当前授权状态与额度上限（读 ``tds.sdk`` 公共入口，不复制商业实现）。

边界（请别误读）
----------------
- ``pressure`` 是本节点自己的简化分级（阈值见 ``PRESSURE_LEVELS``），**不是**引擎内部的
  「四象压力」策略结论，两者名字相近但不是同一个东西；
- 节点只读不写：不改显存状态、不改引擎决策、不落盘、不联网；
- 依赖缺失（没装 torch / 没装 tds-core）时返回可读的降级 JSON，绝不抛异常拖垮工作流。

隐私
----
授权信息只保留 ``state`` / ``edition`` / ``label`` / ``days_left`` 四个白名单字段，
``license_file``、``serial``、``machine_fingerprint`` 一律剔除——工作流经常被截图分享，
路径和指纹不该跟着外泄。
"""

import json
from datetime import datetime, timezone

NODE_VERSION = "0.1.0"

# 占用百分比 → 简化压力等级。阈值是本节点自定的，不来自引擎策略。
PRESSURE_LEVELS = (
    (92.0, "critical"),
    (80.0, "high"),
    (60.0, "mid"),
    (0.0, "low"),
)

_LICENSE_WHITELIST = ("state", "edition", "label", "days_left")


def _grade(pct):
    if pct is None:
        return "unknown"
    for edge, name in PRESSURE_LEVELS:
        if pct >= edge:
            return name
    return "low"


def _vram_snapshot():
    """读 cuda 显存。任何异常都转成 available=False，不向上抛。"""
    try:
        import torch
    except Exception as exc:  # noqa: BLE001 - 降级是设计目标
        return {"available": False, "reason": "torch 不可用：{}".format(exc)}

    try:
        if not torch.cuda.is_available():
            return {"available": False, "reason": "没有可用的 CUDA 设备"}
        idx = torch.cuda.current_device()
        free_b, total_b = torch.cuda.mem_get_info(idx)
        return {
            "available": True,
            "index": int(idx),
            "device": torch.cuda.get_device_name(idx),
            "total_mb": round(total_b / 1048576.0, 1),
            "free_mb": round(free_b / 1048576.0, 1),
            "used_mb": round((total_b - free_b) / 1048576.0, 1),
            "allocated_mb": round(torch.cuda.memory_allocated(idx) / 1048576.0, 1),
            "reserved_mb": round(torch.cuda.memory_reserved(idx) / 1048576.0, 1),
        }
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "reason": "读取显存失败：{}".format(exc)}


def _tds_snapshot():
    """读 tds-core 公共入口（sdk）。缺库时降级，不影响节点加载。"""
    try:
        from tds import sdk
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "reason": "tds-core 不可用：{}".format(exc)}

    out = {"available": True}
    try:
        out["edition_caps"] = sdk.edition_caps()
    except Exception as exc:  # noqa: BLE001
        out["edition_error"] = str(exc)
    try:
        info = sdk.license_info() or {}
        out["license"] = {
            k: info.get(k) for k in _LICENSE_WHITELIST if k in info
        }
        out["license"]["redacted"] = [
            k for k in ("license_file", "serial", "machine_fingerprint") if k in info
        ]
    except Exception as exc:  # noqa: BLE001
        out["license_error"] = str(exc)
    return out


def _used_pct(vram, budget_gb):
    if not vram.get("available"):
        return None
    total = vram.get("total_mb") or 0.0
    used = vram.get("used_mb") or 0.0
    denom = total
    if budget_gb and budget_gb > 0:
        denom = budget_gb * 1024.0
    if denom <= 0:
        return None
    return round(min(100.0, max(0.0, used / denom * 100.0)), 1)


class TDSSystemProbe:
    """只读状态节点：显存 + 版位 → JSON / 压力等级 / 占用百分比。"""

    CATEGORY = "TDS/状态"
    FUNCTION = "probe"
    RETURN_TYPES = ("STRING", "STRING", "FLOAT")
    RETURN_NAMES = ("report_json", "pressure", "used_pct")
    DESCRIPTION = (
        "读取本机显存占用与 TDS 授权版位，输出可供条件分支使用的 JSON 与压力等级。"
        "只读、不改变任何工作流行为；依赖缺失时降级返回。"
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
            "optional": {
                "vram_budget_gb": (
                    "FLOAT",
                    {
                        "default": 0.0,
                        "min": 0.0,
                        "max": 1024.0,
                        "step": 0.5,
                        "tooltip": "用于计算占用百分比的预算（GB）；填 0 表示按物理显存总量算",
                    },
                ),
            },
        }

    def probe(self, vram_budget_gb=0.0):
        vram = _vram_snapshot()
        pct = _used_pct(vram, vram_budget_gb)
        report = {
            "node": "TDSSystemProbe",
            "node_version": NODE_VERSION,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "vram": vram,
            "vram_budget_gb": float(vram_budget_gb or 0.0),
            "used_pct": pct,
            "pressure": _grade(pct),
            "pressure_note": "本节点自定阈值，非引擎四象策略结论",
            "tds": _tds_snapshot(),
        }
        return (
            json.dumps(report, ensure_ascii=False, indent=2),
            report["pressure"],
            float(pct or 0.0),
        )


NODE_CLASS_MAPPINGS = {"TDSSystemProbe": TDSSystemProbe}
NODE_DISPLAY_NAME_MAPPINGS = {"TDSSystemProbe": "TDS 状态读取（显存/版位）"}
