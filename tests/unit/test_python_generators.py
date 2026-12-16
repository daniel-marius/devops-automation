import sys

import pytest

from devops_automation.generators.python_generators import (
    LazyPipeline,
    LazyPipelineService,
    PipelineInterface,
)


def test_extract_from_logs_returns_stripped_field_values() -> None:
    pipeline = LazyPipeline()
    logs = [
        {"message": "  started  "},
        {"level": "INFO"},
        {"message": None},
    ]

    assert list(pipeline.extract_from_logs(logs)) == ["started", "", ""]


def test_extract_from_logs_supports_custom_field() -> None:
    pipeline = LazyPipeline()
    logs = [{"level": " INFO "}, {"level": "ERROR"}]

    assert list(pipeline.extract_from_logs(logs, field="level")) == [
        "INFO",
        "ERROR",
    ]


def test_filter_from_logs_matches_level_and_message_case_insensitively() -> None:
    pipeline = LazyPipeline()
    logs = [
        {"level": "INFO", "message": "File processed successfully"},
        {"level": "Error", "message": "File failed to process"},
        {"level": "INFO", "message": "Database connection failed"},
    ]

    result = list(
        pipeline.filter_from_logs(
            logs,
            level="error",
            message_substring="PROCESS",
        )
    )

    assert result == [
        {"level": "Error", "message": "File failed to process"},
    ]


def test_filter_from_logs_accepts_single_filter() -> None:
    pipeline = LazyPipeline()
    logs = [
        {"level": "INFO", "message": "started"},
        {"level": "WARNING", "message": "started"},
    ]

    assert list(pipeline.filter_from_logs(logs, level="info")) == [
        {"level": "INFO", "message": "started"},
    ]
    assert list(pipeline.filter_from_logs(logs, message_substring="WARN")) == []


def test_read_from_logs_skips_blank_and_invalid_lines(
    tmp_path,
    caplog,
) -> None:
    log_file = tmp_path / "logs.txt"
    log_file.write_text(
        "\n"
        '{"level": "INFO", "message": "valid"}\n'
        "not-json\n"
        '{"level": "ERROR", "message": "also valid"}\n',
        encoding="utf-8",
    )

    pipeline = LazyPipeline()
    assert list(pipeline.read_from_logs(str(log_file))) == [
        {"level": "INFO", "message": "valid"},
        {"level": "ERROR", "message": "also valid"},
    ]
    assert "Error decoding JSON from line: not-json" in caplog.text


def test_lazy_pipeline_service_delegates_to_pipeline() -> None:
    class RecordingPipeline:
        def __init__(self) -> None:
            self.calls = []

        def extract_from_logs(self, logs, field="message"):
            self.calls.append(("extract", logs, field))
            return iter(["extracted"])

        def filter_from_logs(
            self,
            logs,
            level=None,
            message_substring=None,
        ):
            self.calls.append(("filter", logs, level, message_substring))
            return iter(["filtered"])

        def read_from_logs(self, file_path):
            self.calls.append(("read", file_path))
            return iter(["read"])

    pipeline: PipelineInterface = RecordingPipeline()  # type: ignore
    service = LazyPipelineService(pipeline)
    logs = [{"message": "test"}]

    assert list(service.extract_from_logs(logs, field="level")) == ["extracted"]  # type: ignore
    assert list(
        service.filter_from_logs(
            logs,
            level="info",
            message_substring="test",
        )  # type: ignore
    ) == ["filtered"]
    assert list(service.read_from_logs("/tmp/logs.txt")) == ["read"]  # type: ignore
    assert pipeline.calls == [  # type: ignore
        ("extract", logs, "level"),
        ("filter", logs, "info", "test"),
        ("read", "/tmp/logs.txt"),
    ]


@pytest.mark.parametrize(
    ("limit", "expected"),
    [
        (0, []),
        (2, [{"message": "one"}, {"message": "two"}]),
        (10, [{"message": "one"}, {"message": "two"}]),
    ],
)
def test_get_first_n_logs_limits_output(limit, expected) -> None:
    service = LazyPipelineService(pipeline=LazyPipeline())  # type: ignore
    logs = [{"message": "one"}, {"message": "two"}]

    assert list(service.get_first_n_logs(logs, n=limit)) == expected


def test_generate_object_size_measures_named_generator_objects() -> None:
    service = LazyPipelineService(pipeline=LazyPipeline())  # type: ignore
    logs_gen = (log for log in ["one", "two"])
    extract_gen = (message for message in ["started"])

    sizes = service.generate_object_size(
        {
            "logs_gen": logs_gen,
            "extract_gen": extract_gen,
        }
    )

    assert sizes == {
        "logs_gen": sys.getsizeof(logs_gen),
        "extract_gen": sys.getsizeof(extract_gen),
    }
    assert next(logs_gen) == "one"
