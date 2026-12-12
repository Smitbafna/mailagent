"""CLI entry point for mailagent using Typer."""

from __future__ import annotations

import typer

from mailagent.classification.engine import ClassificationEngine
from mailagent.config.loader import load_config
from mailagent.email.parser import parse_email
from mailagent.logging import get_logger, init_logging
from mailagent.providers.base import ProviderError
from mailagent.workflow.engine import evaluate_workflows

app = typer.Typer(
    name="mailagent",
    help="LLM-powered email automation agent.",
)

logger = get_logger(__name__)


@app.command()
def test(
    path: str = typer.Argument(..., help="Path to the .eml file to test"),
    inbox: str | None = typer.Option(
        None,
        "--inbox",
        "-i",
        help="Name of the inbox to use (required if multiple inboxes are configured)",
    ),
    execute: bool = typer.Option(
        False,
        "--execute",
        help="Execute the matched workflow's actions",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Build actions but do not perform external side effects (SMTP, HTTP)",
    ),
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

        # Load configuration (optional - if no config file exists, use empty config)
        config = None
        for config_path in ["config.yml", "./config.yml"]:
            try:
                config = load_config(config_path)
                break
            except FileNotFoundError:
                continue

        # Parse the email
        try:
            email_data = parse_email(raw)
        except ValueError as exc:
            logger.error("Failed to parse email", extra={"path": path})
            typer.echo(f"Error: Failed to parse email: {exc}", err=True)
            raise typer.Exit(code=1) from exc

        # Resolve the applicable inbox
        if config is None or len(config.inboxes) == 0:
            # No configuration - use empty inboxes (no workflows will match)
            selected_inbox_name = None
            selected_inbox = None
            inbox_names = []
        else:
            inbox_names = list(config.inboxes.keys())
            if len(inbox_names) == 0:
                typer.echo(
                    "Error: No inboxes configured in the configuration file.", err=True
                )
                raise typer.Exit(code=1)
            elif len(inbox_names) == 1:
                selected_inbox_name = inbox_names[0]
                if inbox is not None and inbox != selected_inbox_name:
                    typer.echo(
                        f"Error: Only one inbox '{selected_inbox_name}' is configured, but "
                        f"--inbox {inbox} was specified.",
                        err=True,
                    )
                    raise typer.Exit(code=1)
            else:
                # Multiple inboxes configured; --inbox is required
                if inbox is None:
                    typer.echo(
                        f"Error: Multiple inboxes are configured: {', '.join(inbox_names)}. "
                        f"Use --inbox NAME to select one.",
                        err=True,
                    )
                    raise typer.Exit(code=1)
                if inbox not in inbox_names:
                    typer.echo(
                        f"Error: Inbox '{inbox}' not found. Available inboxes: {', '.join(inbox_names)}",
                        err=True,
                    )
                    raise typer.Exit(code=1)
                selected_inbox_name = inbox

            selected_inbox = config.inboxes[selected_inbox_name]
        if len(inbox_names) == 0:
            typer.echo(
                "Error: No inboxes configured in the configuration file.", err=True
            )
            raise typer.Exit(code=1)
        elif len(inbox_names) == 1:
            selected_inbox_name = inbox_names[0]
            if inbox is not None and inbox != selected_inbox_name:
                typer.echo(
                    f"Error: Only one inbox '{selected_inbox_name}' is configured, but "
                    f"--inbox {inbox} was specified.",
                    err=True,
                )
                raise typer.Exit(code=1)
        else:
            # Multiple inboxes configured; --inbox is required
            if inbox is None:
                typer.echo(
                    f"Error: Multiple inboxes are configured: {', '.join(inbox_names)}. "
                    f"Use --inbox NAME to select one.",
                    err=True,
                )
                raise typer.Exit(code=1)
            if inbox not in inbox_names:
                typer.echo(
                    f"Error: Inbox '{inbox}' not found. Available inboxes: {', '.join(inbox_names)}",
                    err=True,
                )
                raise typer.Exit(code=1)
            selected_inbox_name = inbox

        selected_inbox = config.inboxes[selected_inbox_name]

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

            # Evaluate workflows from the selected inbox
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

                # Evaluate workflows from the selected inbox (empty if no config)
                workflows = (
                    selected_inbox.workflows if selected_inbox is not None else []
                )
                try:
                    workflow_result = evaluate_workflows(
                        workflows, email_data, classification, classification_source
                    )
                    workflow_match_info = workflow_result
                except (ValueError, TypeError) as exc:
                    logger.warning("Workflow evaluation failed: %s", exc)
                    workflow_match_info = None
            except (ProviderError, TypeError) as exc:
                logger.warning("Classification or config failed: %s", exc)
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
