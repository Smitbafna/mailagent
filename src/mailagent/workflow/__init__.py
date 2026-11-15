"""Workflow package for mailagent.

Deterministic workflow engine for evaluating email classifications
against configured workflows and returning declarative action plans.

Do not execute actions — this package is purely for evaluation and
configuration validation. Action execution belongs to a later milestone.
"""

from __future__ import annotations

from typing import Any

from mailagent.workflow.conditions import (
    evaluate_all,
    evaluate_any,
    evaluate_condition,
    evaluate_workflow_conditions,
)
from mailagent.workflow.engine import evaluate_workflows
from mailagent.workflow.models import (
    ActionSpec,
    ConditionSpec,
    Workflow,
    WorkflowConditions,
    WorkflowMatch,
)

__all__ = [
    "ActionSpec",
    "ConditionSpec",
    "Workflow",
    "WorkflowConditions",
    "WorkflowMatch",
    "evaluate_all",
    "evaluate_any",
    "evaluate_condition",
    "evaluate_workflow_conditions",
    "evaluate_workflows",
]
