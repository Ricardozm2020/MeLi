"""Delegating tasks to other agents (Claude Code, Codex...) through the context broker."""

from meli.delegation.acp import AcpAgent, AcpError, AcpEvent, reject_all, render_prompt
from meli.delegation.agents import DelegationResult, ExternalAgent, delegate

__all__ = [
    "AcpAgent",
    "AcpError",
    "AcpEvent",
    "DelegationResult",
    "ExternalAgent",
    "delegate",
    "reject_all",
    "render_prompt",
]
