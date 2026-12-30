"""TDS 太极调度层 · ComfyUI 节点包（桥接薄壳，Apache-2.0）。

设计约束（写死，避免以后违规）：
- 本包只 import 商业库的公共入口，不复制 `tds/core`、`tds/kv`、`tds/security` 的任何实现；
- 任何节点在依赖缺失或运行时异常时都必须降级返回，不能让 ComfyUI 因本包加载失败；
- 节点只读状态，不写全局状态、不阻塞、不改变工作流既有行为。

许可证：本包（桥接层）为 Apache-2.0；运行时依赖的 `tds-core` 为分层许可，见
https://github.com/mxh678988/LMSL-TDS/blob/main/NOTICE.md
"""

from .nodes.system_probe import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]

__version__ = "0.1.0"
