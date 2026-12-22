import logging

import pytest

from devops_automation.regex.regex import (
    back_references,
    capturing_groups,
    common_metachars,
    essential,
    find_all_matches,
    greedy_non_greedy,
    named_capturing_groups,
    non_capturing_groups,
    special_chars,
    splitting_strings,
    substituting_text,
)

LOGGER_NAME = "devops_automation.regex.regex"


def test_essential_logs_search_and_match(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        essential()

    assert "search 'WARN': True" in caplog.messages
    assert "match 'WARN': True" in caplog.messages


def test_common_metachars_logs_regex_results(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        common_metachars()

    assert "Dot matches any character: ['code', 'cxge']" in caplog.messages
    assert "Start anchor (finds): ['Error']" in caplog.messages
    assert "End anchor: ['cxge']" in caplog.messages


def test_special_chars_logs_quantifier_results(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        special_chars()

    assert "Word boundary: ['cat']" in caplog.messages
    assert "Digits: ['1024']" in caplog.messages
    assert "Non-greedy a{1,3}?: ['a', 'a', 'a', 'a']" in caplog.messages


def test_greedy_and_non_greedy_log_different_matches(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        greedy_non_greedy()

    assert "Greedy: ['<p>One</p><p>Two</p><></>']" in caplog.messages
    assert any(message.startswith("Non-greedy:") for message in caplog.messages)


def test_numbered_capturing_groups_log_log_fields(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        capturing_groups()

    assert "Level: ERROR" in caplog.messages
    assert "User: admin" in caplog.messages
    assert "IP: 10.0.0.5" in caplog.messages


def test_named_capturing_groups_log_dictionary(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        named_capturing_groups()

    assert (
        "Group dictionary: {'level': 'ERROR', 'user': 'admin', 'ip': '10.0.0.5'}"
        in caplog.messages
    )


def test_non_capturing_groups_log_optional_extension_matches(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        non_capturing_groups()

    assert caplog.messages == ["('report', 'OK')", "('report', 'OK')"]


def test_back_references_find_repeated_words_and_tags(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        back_references()

    assert "Doubled words: ['This', 'test']" in caplog.messages
    assert "Tags: [('p', 'Paragraph'), ('b', 'Bold')]" in caplog.messages


def test_find_all_matches_logs_numbers_groups_and_positions(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        find_all_matches()

    assert "Numbers found: ['404', '500', '403', '500', '123', '99']" in caplog.messages
    assert (
        "Key-value pairs: [('timeout', '60'), ('retries', '3'), ('workers', '5')]"
        in caplog.messages
    )
    assert any(
        message.startswith("Whole match: timeout=60; key: timeout")
        for message in caplog.messages
    )


def test_splitting_strings_logs_delimiter_variants(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        splitting_strings()

    assert any(
        message.startswith("Character class split:") for message in caplog.messages
    )
    assert any(
        message.startswith("Capturing group split:") for message in caplog.messages
    )


def test_substituting_text_logs_redacted_and_reformatted_values(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        substituting_text()

    assert any(
        "Start: 27/10/2023, End: 15/01/2024" in message for message in caplog.messages
    )
