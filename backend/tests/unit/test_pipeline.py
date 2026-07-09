from unittest.mock import MagicMock, patch

from app.analysis.schemas import AnalysisResult
from app.intake.models import IntakeRequest
from app.intake.pipeline import run_intake_pipeline
from app.intake.schemas import IntakeInput, IntakeResult


def _mock_analysis() -> AnalysisResult:
    return AnalysisResult(
        request_type="billing",
        summary="Customer reports duplicate charge. Contact: +38269123456.",
        details={"contact": "+38269123456"},
        needs_human=True,
        provider="ollama",
    )


def _to_intake_result(row: IntakeRequest) -> IntakeResult:
    return IntakeResult.model_validate(
        {
            "channel": row.channel,
            "request_type": row.request_type,
            "summary": row.summary,
            "details": row.details,
            "needs_human": row.needs_human,
            "analysis_provider": row.analysis_provider,
            "source_payload": row.source_payload,
        }
    )


def test_pipeline_uses_injected_analyzer() -> None:
    analyzer = MagicMock(return_value=_mock_analysis())

    with patch("app.intake.pipeline.save_intake_request") as save_mock:
        save_mock.side_effect = lambda row: row
        row = run_intake_pipeline(
            IntakeInput(channel="text", raw_text="charged twice"),
            analyzer=analyzer,
        )

    analyzer.assert_called_once_with("charged twice", {})
    save_mock.assert_called_once()
    assert row.request_type == "billing"
    assert row.analysis_provider == "ollama"
    assert row.channel == "text"


def test_pipeline_builds_source_payload() -> None:
    analyzer = MagicMock(return_value=_mock_analysis())

    with patch("app.intake.pipeline.save_intake_request", side_effect=lambda row: row):
        row = run_intake_pipeline(
            IntakeInput(
                channel="voice",
                raw_text="transcript",
                collected={"customer_name": "Anna"},
                metadata={"voice_session_id": "00000000-0000-0000-0000-000000000099"},
            ),
            analyzer=analyzer,
        )

    assert row.source_payload["raw_text"] == "transcript"
    assert row.source_payload["collected"]["customer_name"] == "Anna"


def test_pipeline_normalizes_voice_collected_text() -> None:
    analyzer = MagicMock(return_value=_mock_analysis())

    with patch("app.intake.pipeline.save_intake_request", side_effect=lambda row: row):
        run_intake_pipeline(
            IntakeInput(
                channel="voice",
                raw_text="ignored",
                collected={
                    "issue_description": "Device offline",
                    "customer_name": "Anna",
                    "contact": "+38269123456",
                },
            ),
            analyzer=analyzer,
        )

    analyzer.assert_called_once_with(
        "Device offline. Anna. +38269123456",
        {
            "issue_description": "Device offline",
            "customer_name": "Anna",
            "contact": "+38269123456",
        },
    )


def test_pipeline_persists_intake_request() -> None:
    analyzer = MagicMock(return_value=_mock_analysis())

    with patch("app.intake.pipeline.save_intake_request") as save_mock:
        save_mock.side_effect = lambda row: row
        run_intake_pipeline(
            IntakeInput(channel="text", raw_text="billing issue"),
            analyzer=analyzer,
        )

    saved_row = save_mock.call_args.args[0]
    assert saved_row.request_type == "billing"
    assert saved_row.channel == "text"
    assert saved_row.analysis_provider == "ollama"


def test_pipeline_result_passes_schema_validation() -> None:
    analyzer = MagicMock(return_value=_mock_analysis())

    with patch("app.intake.pipeline.save_intake_request", side_effect=lambda row: row):
        row = run_intake_pipeline(
            IntakeInput(channel="text", raw_text="billing"),
            analyzer=analyzer,
        )

    result = _to_intake_result(row)
    validated = IntakeResult.model_validate(result.model_dump())
    assert validated == result
