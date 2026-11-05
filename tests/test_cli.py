"""Tests for mailagent CLI."""

from __future__ import annotations

import subprocess


def test_cli_help() -> None:
    """Test that `mailagent --help` runs successfully."""
    result = subprocess.run(
        ["uv", "run", "mailagent", "--help"],
        capture_output=True,
        text=True,
        check=False,
        cwd="/home/smit-bafna/Projects/mailagent",
    )
    assert result.returncode == 0
    assert "mailagent" in result.stdout.lower() or "mailagent" in result.stdout


def test_cli_validate_help() -> None:
    """Test that `mailagent validate --help` runs successfully."""
    result = subprocess.run(
        ["uv", "run", "mailagent", "validate", "--help"],
        capture_output=True,
        text=True,
        check=False,
        cwd="/home/smit-bafna/Projects/mailagent",
    )
    assert result.returncode == 0
    assert "validate" in result.stdout.lower()


def test_cli_validate_valid_config(tmp_path, monkeypatch) -> None:
    """Test that `mailagent validate -c PATH` succeeds with valid config."""
    config_path = __import__("pathlib").Path(tmp_path) / "mailagent.yml"
    config_path.write_text("""providers: {}
defaults: {}
inboxes: {}
settings: {}
""")

    result = subprocess.run(
        ["uv", "run", "mailagent", "validate", "-c", str(config_path)],
        capture_output=True,
        text=True,
        check=False,
        cwd="/home/smit-bafna/Projects/mailagent",
    )
    assert result.returncode == 0, f"Expected success but got: {result.stderr}"
    assert "valid" in result.stdout.lower()


def test_cli_validate_missing_config(tmp_path, monkeypatch) -> None:
    """Test that `mailagent validate -c PATH` fails with missing config."""
    config_path = __import__("pathlib").Path(tmp_path) / "nonexistent.yml"
    assert not config_path.exists()

    result = subprocess.run(
        ["uv", "run", "mailagent", "validate", "-c", str(config_path)],
        capture_output=True,
        text=True,
        check=False,
        cwd="/home/smit-bafna/Projects/mailagent",
    )
    assert result.returncode != 0
    assert (
        "error" in result.stderr.lower()
        or "not found" in result.stderr.lower()
        or "Error:" in result.stdout
    )


def test_cli_validate_invalid_yaml(tmp_path, monkeypatch) -> None:
    """Test that `mailagent validate -c PATH` fails with invalid YAML."""
    config_path = __import__("pathlib").Path(tmp_path) / "invalid.yml"
    config_path.write_text("this is not: yaml: [unclosed")

    result = subprocess.run(
        ["uv", "run", "mailagent", "validate", "-c", str(config_path)],
        capture_output=True,
        text=True,
        check=False,
        cwd="/home/smit-bafna/Projects/mailagent",
    )
    assert result.returncode != 0
    assert result.stderr or result.stdout
