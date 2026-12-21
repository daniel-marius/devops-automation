import logging

from devops_automation.logging.logger_adapter import Message, StyleAdapter


def test_message_formats_brace_style_arguments() -> None:
    message = Message("Deploying {0} to {1}", ("app", "production"))

    assert str(message) == "Deploying app to production"


def test_style_adapter_logs_formatted_message(caplog) -> None:
    logger = logging.getLogger("test.logger_adapter")
    logger.setLevel(logging.INFO)
    adapter = StyleAdapter(logger)

    with caplog.at_level(logging.INFO, logger=logger.name):
        adapter.log(logging.INFO, "Deploying {} to {}", "app", "production")

    assert caplog.messages == ["Deploying app to production"]


def test_style_adapter_respects_disabled_level(caplog) -> None:
    logger = logging.getLogger("test.logger_adapter_disabled")
    logger.setLevel(logging.ERROR)
    adapter = StyleAdapter(logger)

    adapter.log(logging.INFO, "This should not be logged")

    assert caplog.messages == []


def test_style_adapter_includes_extra_fields(caplog) -> None:
    logger = logging.getLogger("test.logger_adapter_extra")
    logger.setLevel(logging.INFO)
    adapter = StyleAdapter(logger=logger, extra={"service": "api"}, merge_extra=True)

    with caplog.at_level(logging.INFO, logger=logger.name):
        adapter.log(
            logging.INFO,
            "Request from {}",
            "192.168.1.10",
            extra={"environment": "test"},
        )

    assert caplog.messages == ["Request from 192.168.1.10"]
    assert caplog.records[-1].service == "api"
    assert vars(caplog.records[-1])["environment"] == "test"
