"""Agent runtime. Wraps nanobot so the rest of the core does not depend on it directly."""

from meli.runtime.nanobot_runtime import NanobotRuntime

__all__ = ["NanobotRuntime"]
