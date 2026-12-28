"""Action execution layer for mailagent."""

from mailagent.actions.base import ActionContext, ActionResult
from mailagent.actions.executor import execute_actions, register_handler

__all__ = ["ActionContext", "execute_actions", "register_handler", "ActionResult"]
