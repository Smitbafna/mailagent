"""CLI entry point for mailagent using Typer."""

from __future__ import annotations

import typer

from mailagent.classification.engine import ClassificationEngine
from mailagent.config.loader import load_config
from mailagent.email.parser import parse_email
from mailagent.logging import get_logger, init_logging
from mailagent.workflow.engine import evaluate_workflows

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
            classify_result = engine.classify(email_data)
            classification_source = classify_result.source

            # Evaluate workflows - load from config if available, otherwise empty
            try:
                from mailagent.classification.models import EmailClassification

                # Build EmailClassification without source field (source is from ClassificationResult)
                classification = EmailClassification(
                    category=classify_result.classification.category,
                    intent=classify_result.classification.intent,
                    confidence=classify_result.classification.confidence,
                    urgency=classify_result.classification.urgency,
                    summary=classify_result.classification.summary,
                    requires_reply=classify_result.classification.requires_reply,
                    labels=classify_result.classification.labels,
                )

                # For now, use empty workflow list - proper integration requires
                # loading inbox config which is beyond M3 scope for now
                workflow_result = evaluate_workflows([], email_data, classification)
                workflow_match_info = workflow_result
            except Exception as exc:
                logger.warning("Workflow evaluation failed: %s", exc)
                workflow_match_info = None

            # Print classification results
            typer.echo("")
            typer.echo("Classification:")
            typer.echo(f"  Category: {classify_result.classification.category}")
            typer.echo(f"  Intent: {classify_result.classification.intent}")
            typer.echo(f"  Confidence: {classify_result.classification.confidence:.2f}")
            typer.echo(f"  Urgency: {classify_result.classification.urgency}")
            typer.echo(f"  Summary: {classify_result.classification.summary}")
            typer.echo(
                f"  Requires Reply: {classify_result.classification.requires_reply}"
            )
            typer.echo(
                f"  Labels: {', '.join(classify_result.classification.labels) if classify_result.classification.labels else 'None'}"
            )
            typer.echo(f"  Source: {classification_source}")

            # Print workflow decision
            if workflow_match_info is not None and workflow_match_info.matched:
                typer.echo("")
                typer.echo("Workflow:")
                typer.echo(f"  Matched: {workflow_match_info.workflow_name}")
                action_types = [a.type for a in workflow_match_info.action_plan]
                typer.echo(f"  Planned actions: {', '.join(action_types)}")
                typer.echo(f"  Reason: {workflow_match_info.match_reason}")
                typer.echo("  Note: Actions are not executed in M3 (declarative only)")
            elif workflow_match_info is not None:
                typer.echo("")
                typer.echo("Workflow:")
                typer.echo("  No matching workflow")
                typer.echo(f"  Reason: {workflow_match_info.match_reason}")
                typer.echo("  Note: Actions are not executed in M3 (declarative only)")
            else:
                typer.echo("")
                typer.echo("Workflow:")
                typer.echo("  No matching workflow")
                typer.echo("  Note: No workflows configured or evaluation failed")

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
