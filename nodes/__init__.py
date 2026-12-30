"""节点注册表：目前只暴露一个节点（VRAM/版位状态读取）。

后续要加节点就在这里注册，保持 `__init__.py` 只做转发、不写逻辑。
"""

from .system_probe import TDSSystemProbe

NODE_CLASS_MAPPINGS = {
    "TDSSystemProbe": TDSSystemProbe,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "TDSSystemProbe": "TDS 状态读取（显存/版位）",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
