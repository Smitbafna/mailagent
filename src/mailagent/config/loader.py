"""YAML configuration loader for mailagent."""

from __future__ import annotations

from pathlib import Path

import yaml

from mailagent.config.models import MailagentConfig


def load_config(path: str | Path) -> MailagentConfig:
    """Load and validate mailagent configuration from a YAML file.

    Args:
        path: Path to the YAML configuration file.

    Returns:
        Validated MailagentConfig instance.

    Raises:
        FileNotFoundError: If the configuration file does not exist.
        yaml.YAMLError: If the YAML file is malformed.
        ValidationError: If the configuration does not validate against
            the Pydantic schema.
    """
    config_path = Path(path).resolve()

    if not config_path.exists():
        msg = f"Configuration file not found: {config_path}"
        raise FileNotFoundError(msg)

    try:
        with config_path.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        msg = f"Invalid YAML in configuration file {config_path}: {exc}"
        raise yaml.YAMLError(msg) from exc

    if not isinstance(raw, dict):
        msg = (
            f"Configuration file {config_path} must contain a top-level mapping "
            f"(dictionary), got {type(raw).__name__}"
        )
        raise TypeError(msg)

    try:
        config = MailagentConfig.model_validate(raw)
    except Exception as exc:
        msg = f"Configuration validation failed for {config_path}: {exc}"
        raise ValueError(msg) from exc

    return config


__all__ = ["load_config"]
