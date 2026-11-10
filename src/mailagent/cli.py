"""CLI entry point for mailagent using Typer."""

from __future__ import annotations

import typer

from mailagent.classification.engine import ClassificationEngine
from mailagent.config.loader import load_config
from mailagent.email.parser import parse_email
from mailagent.logging import get_logger, init_logging

app = typer.Typer(
    name="mailagent",
    help="LLM-powered email automation agent.",
)

logger = get_logger(__name__)


@app.command()
def test(
    path: str = typer.Argument(..., help="Path to the .eml file to test"),
) -> None:
    """Test command: read and parse an EML file.

    Args:
        path: Path to the .eml file to test.

    Raises:
        typer.Exit: With non-zero code if file is unreadable or parsing fails.
    """
    try:
        # Read the EML file
        try:
            with open(path, "rb") as f:
                raw = f.read()
        except (OSError, FileNotFoundError) as exc:
            logger.error("Failed to read email file", extra={"path": path})
            typer.echo(f"Error: Failed to read file: {exc}", err=True)
            raise typer.Exit(code=1) from exc

        # Parse the email
        try:
            email_data = parse_email(raw)
        except ValueError as exc:
            logger.error("Failed to parse email", extra={"path": path})
            typer.echo(f"Error: Failed to parse email: {exc}", err=True)
            raise typer.Exit(code=1) from exc

        # Print human-readable summary
        typer.echo(f"From: {email_data.sender or 'Unknown'}")
        if email_data.sender_name:
            typer.echo(f"Sender Name: {email_data.sender_name}")
        typer.echo(f"To: {', '.join(email_data.to) if email_data.to else 'None'}")
        typer.echo(f"CC: {', '.join(email_data.cc) if email_data.cc else 'None'}")
        typer.echo(f"Subject: {email_data.subject}")
        typer.echo(f"Date: {email_data.date}")
        typer.echo("-" * 40)

        # Body preview
        if email_data.text_body:
            typer.echo(
                f"Text Body: {email_data.text_body[:100]}{'...' if len(email_data.text_body) > 100 else ''}"
            )
        if email_data.html_body:
            typer.echo(
                f"HTML Body: {email_data.html_body[:100]}{'...' if len(email_data.html_body) > 100 else ''}"
            )

        # Attachment count
        typer.echo(f"Attachment count: {len(email_data.attachments)}")

        # Run classification
        try:
            engine = ClassificationEngine(fallback_enabled=True)
            result = engine.classify(email_data)

            # Print classification results
            typer.echo("")
            typer.echo("Classification:")
            typer.echo(f"  Category: {result.classification.category}")
            typer.echo(f"  Intent: {result.classification.intent}")
            typer.echo(f"  Confidence: {result.classification.confidence:.2f}")
            typer.echo(f"  Urgency: {result.classification.urgency}")
            typer.echo(f"  Summary: {result.classification.summary}")
            typer.echo(f"  Requires Reply: {result.classification.requires_reply}")
            typer.echo(
                f"  Labels: {', '.join(result.classification.labels) if result.classification.labels else 'None'}"
            )
            typer.echo(f"  Source: {result.source}")

        except Exception as exc:
            logger.exception("Classification failed")
            typer.echo(f"Error: Classification failed: {exc}", err=True)

    except typer.Exit:
        raise
    except Exception as exc:
        logger.exception("Unexpected error during email testing")
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


@app.command()
def validate(
    c: str = typer.Option(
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
        typer.echo(f"Configuration is valid: {c}")
    except FileNotFoundError as exc:
        logger.exception("Configuration file not found")
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    except Exception as exc:
        logger.exception("Configuration validation failed")
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc


def main(argv: list[str] | None = None) -> None:
    """Main entry point for the mailagent CLI.

    Args:
        argv: Command-line arguments. If None, uses sys.argv.
    """
    init_logging()
    app(argv=argv)


if __name__ == "__main__":
    main()
