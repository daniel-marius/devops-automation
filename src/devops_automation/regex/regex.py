"""Demonstrate various regular expression techniques in Python."""

import logging
import re

logger = logging.getLogger(__name__)


def essential() -> None:
    """Demonstrate the difference between search and match."""

    line: str = "WARN: Disk usage at 91%"
    pattern: str = r"WARN"

    logger.info("search '%s': %s", pattern, bool(re.search(pattern, line)))
    logger.info("match '%s': %s", pattern, bool(re.match(pattern, line)))


def common_metachars() -> None:
    """Show dot, anchors, and character-set matching."""

    test: str = "Error code: E1234. cxge"

    logger.info("Dot matches any character: %s", re.findall(r"c..e", test))
    logger.info("Start anchor (finds): %s", re.findall(r"^Error", test))
    logger.info("Start anchor (does not find): %s", re.findall(r"^E1234", test))
    logger.info("End anchor: %s", re.findall(r"cxge$", test))
    logger.info("Character set: %s", re.findall(r"[E0-9]+", test))


def special_chars() -> None:
    """Demonstrate shorthand character classes and quantifiers."""

    text: str = "The cat scattered 1024 catalogues."

    logger.info("Digits: %s", re.findall(r"\d+", text))
    logger.info("Word characters: %s", re.findall(r"\w+", text))
    logger.info("Whitespace: %s", re.findall(r"\s+", text))
    logger.info("Word boundary: %s", re.findall(r"\bcat\b", text))

    text = "aaaa"

    logger.info("%s", re.findall(r"a?", text))
    logger.info("%s", re.findall(r"a*", text))
    logger.info("%s", re.findall(r"a+", text))
    logger.info("%s", re.findall(r"a{2}", text))
    logger.info("%s", re.findall(r"a{1,3}", text))

    logger.info("Non-greedy a*: %s", re.findall(r"a*?", text))
    logger.info("Non-greedy a+: %s", re.findall(r"a+?", text))
    logger.info("Non-greedy a{1,3}?: %s", re.findall(r"a{1,3}?", text))


def greedy_non_greedy() -> None:
    """Contrast greedy and non-greedy repetition."""

    html: str = "<p>One</p><p>Two</p><></>"

    logger.info("Greedy: %s", re.findall(r"<.*>", html))
    logger.info("Non-greedy: %s", re.findall(r"<.*?>", html))


def capturing_groups() -> None:
    """Extract numbered groups from a structured log entry."""

    log_entry: str = (
        "Ts=2023-10-27T12:00:00Z Level=ERROR User=admin Action=login_fail IP=10.0.0.5"
    )

    # Our goal:
    # Group 1. The log level
    # Group 2. The user name
    # Group 3. The IP address

    pattern: str = r"Level=(\w+)\s+User=(\w+).*?\s+IP=([\d\.]+)"
    match: re.Match[str] | None = re.search(pattern, log_entry)

    if match:
        logger.info("Full match: %s", match.group(0))
        logger.info("Level: %s", match.group(1))
        logger.info("User: %s", match.group(2))
        logger.info("IP: %s", match.group(3))
        logger.info("All groups: %s", match.groups())


def named_capturing_groups() -> None:
    """Extract named groups and make the result self-documenting."""

    log_entry: str = (
        "Ts=2023-10-27T12:00:00Z Level=ERROR User=admin Action=login_fail IP=10.0.0.5"
    )

    # Add labels to:
    # Group 1: The log level
    # Group 2: The user name
    # Group 3: The IP address

    pattern: str = r"Level=(?P<level>\w+)\s+User=(?P<user>\w+).*?\s+IP=(?P<ip>[\d\.]+)"
    match: re.Match[str] | None = re.search(pattern, log_entry)

    if match:
        logger.info("Full match: %s", match.group(0))
        logger.info("Level: %s", match.group("level"))
        logger.info("User: %s", match.group("user"))
        logger.info("IP: %s", match.group("ip"))
        logger.info("All groups: %s", match.groups())
        logger.info("Group dictionary: %s", match.groupdict())


def non_capturing_groups() -> None:
    """Use a non-capturing group for an optional file extension."""

    log_line1: str = "report.txt Status: OK"
    log_line2: str = "report Status: OK"

    # Our goal:
    # 1. Group 1: The stem of the filename, with .txt being an optional string
    # 2. Group 2: The status code

    pattern: str = r"(.+?)(?:\.txt)?\s+Status:\s+(.+)$"

    match_line1: re.Match[str] | None = re.search(pattern, log_line1)
    match_line2: re.Match[str] | None = re.search(pattern, log_line2)

    if match_line1:
        logger.info("%s", match_line1.groups())
    if match_line2:
        logger.info("%s", match_line2.groups())


def back_references() -> None:
    """Find repeated words and matching HTML tags."""

    text: str = "This this is a test test."
    pattern_numbers: str = r"(?i)\b(\w+)\s+\1\b"
    pattern_labels: str = r"(?i)\b(?P<word>\w+)\s+(?P=word)\b"

    logger.info("Doubled words: %s", re.findall(pattern_numbers, text))
    logger.info("Doubled words: %s", re.findall(pattern_labels, text))

    html: str = "<p>Paragraph</p> <b>Bold</b>"
    pattern_tags: str = r"<(\w+)>(.*?)</\1>"

    logger.info("Tags: %s", re.findall(pattern_tags, html))


def find_all_matches() -> None:
    """Compare findall and finditer, including captured groups."""

    text: str = "Errors found: 404, 500, 403, 500. User IDs: user123, admin99."
    config: str = "timeout=60 retries=3 workers=5"

    # Find all error codes:
    logger.info("Numbers found: %s", re.findall(r"\d+", text))

    # findall with groups:
    logger.info("Key-value pairs: %s", re.findall(r"(\w+)=(\w+)", config))

    # finditer
    for match in re.finditer(r"(\w+)=(\w+)", config):
        logger.info(
            "Whole match: %s; key: %s; value: %s - at %d-%d",
            match.group(0),
            match.group(1),
            match.group(2),
            match.start(),
            match.end(),
        )


def splitting_strings() -> None:
    """Split delimited text, with and without delimiter capture."""

    data: str = "item1 , item2; item3 ,item4 ;item5"

    # 1. Split on comma and semi-column
    pattern1: str = r"\s*[,;]\s*"
    logger.info("Character class split: %s", re.split(pattern1, data))

    # 2. Capturing the delimiter
    pattern2: str = r"\s*([,;])\s*"
    logger.info("Capturing group split: %s", re.split(pattern2, data))

    html: str = """
    <p class='hello'>First paragraph.</p>
    <b class='world'>Second paragraph.</b>
    End.
    """
    pattern3: str = r"<.*?class='(?:hello|world)'.*?>|</[pb]>"
    logger.info("HTML non-capturing split: %s", re.split(pattern3, html))


def substituting_text() -> None:
    """Demonstrate basic, partial, limited, and named substitutions."""

    text: str = "User IDs: user123, user456, user123457689. Contact admin789 for help."

    # Basic substitution
    redacted: str = re.sub(r"user\d+", "[REDACTED_USER]", text)
    logger.info("Result of redacting: %s", redacted)

    # Back-reference for reusing information
    redacted_partially: str = re.sub(
        r"(u)ser\d+(\d{2})",
        r"\1[REDACTED_USER]\2",
        text,
    )
    logger.info("Result of redacting: %s", redacted_partially)

    # Limited count of substitutions
    redacted_only_two: str = re.sub(
        r"(u)ser\d+(\d{2})",
        r"\1[REDACTED_USER]\2",
        text,
        count=2,
    )
    logger.info("Result of redacting: %s", redacted_only_two)

    # Named groups for substitution
    date_text: str = "Start: 2023-10-27, End: 2024-01-15"
    # Current format YYYY-MM-DD
    # Target format DD/MM/YYYY
    date_pattern_named: str = r"(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})"
    replacement_format_named: str = r"\g<day>/\g<month>/\g<year>"
    reformatted_date: str = re.sub(
        date_pattern_named,
        replacement_format_named,
        date_text,
    )

    logger.info("Result of date transformation: %s", reformatted_date)
