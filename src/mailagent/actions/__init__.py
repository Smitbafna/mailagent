"""Action execution layer for mailagent."""

from mailagent.actions.base import ActionContext, ActionResult
from mailagent.actions.executor import ActionExecutor

__all__ = ["ActionContext", "ActionExecutor", "ActionResult"]
