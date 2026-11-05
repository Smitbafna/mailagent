"""CLI entry point for mailagent using Typer."""

from __future__ import annotations

import typer
import yaml
from typer import Option

from mailagent.config.loader import load_config
from mailagent.logging import get_logger, init_logging

app = typer.Typer(
    name="mailagent",
    help="LLM-powered email automation agent.",
)

logger = get_logger(__name__)


@app.command()
def validate(
    c: str = Option(
        ..., "--config", "-c", help="Path to configuration file to validate"
    ),
) -> None:
    """Validate the mailagent configuration file.

    Checks that the configuration file exists, contains valid YAML,
    and passes Pydantic validation.
    """
    logger.info("Validating configuration file", extra={"config_path": c})
    try:
        load_config(c)
        logger.info("Configuration validated successfully")
        typer.echo(f"Configuration is valid: {c}")
    except FileNotFoundError as exc:
        logger.exception("Configuration file not found")
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    except yaml.YAMLError as exc:
        logger.exception("Invalid YAML in configuration")
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    except ValueError as exc:
        logger.exception("Configuration validation failed")
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


@app.command()
def help_command() -> None:
    """Show help message and exit."""
    typer.echo("Mailagent - LLM-powered email automation agent")
    typer.echo("Use `mailagent --help` for available commands.")


def main(argv: list[str] | None = None) -> None:
    """Main entry point for the mailagent CLI.

    Args:
        argv: Command-line arguments. If None, uses sys.argv.
    """
    init_logging()
    app(argv=argv)


if __name__ == "__main__":
    main()
