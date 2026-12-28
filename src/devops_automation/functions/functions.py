"""Function to demonstrate automated testing in python."""

import os
import re
import subprocess
from typing import Any, TypedDict

import requests

URL_STATUS = {
    "https://google.com": (200, "OK"),
    "https://fakesite123.org/notfound": (404, "HTTP_ERROR (404)"),
    "http://httpbin.org/status/503": (503, "HTTP_ERROR (503)"),
    "http://localhost:1": ("CONNECTION_ERROR", "CONNECTION_ERROR"),
}


class TextAttributes(TypedDict):
    """Typed dictionary for text attributes."""

    word_count: int
    unique_words: set[str]
    average_word_length: float
    longest_word: str


def calculate_text_attributes(input_text: str) -> TextAttributes:
    """Return basic word statistics for *input_text*."""

    split_text = re.findall(r"\w+", input_text)
    word_length_sum = sum(len(word) for word in split_text)
    average_word_length = word_length_sum / len(split_text) if split_text else 0.0

    return {
        "word_count": len(split_text),
        "unique_words": {text.lower() for text in split_text},
        "average_word_length": average_word_length,
        "longest_word": (max(split_text, key=len) if split_text else ""),
    }


def check_url_status(url: str) -> tuple[int | str, str]:
    """Return a known status for an example URL or an UNKNOWN result."""

    return URL_STATUS.get(url, ("UNKNOWN", "UNKNOWN"))


def is_valid_hostname_char(char: str) -> bool:
    """Return whether *char* is valid in a basic hostname."""

    return len(char) == 1 and ("a" <= char <= "z" or "0" <= char <= "9" or char in "-.")


def check_file_exists(filepath: str | os.PathLike[str]) -> bool:
    """Return whether a file or directory exists at *filepath*."""

    return os.path.exists(filepath)


def fetch_both_endpoints() -> tuple[dict[str, Any], dict[str, Any]]:
    """Fetch and return the first and second endpoint JSON responses."""

    response1 = requests.get("https://api.example.com/first")
    response1.raise_for_status()
    data1 = response1.json()

    response2 = requests.get("https://api.example.com/second")
    response2.raise_for_status()
    data2 = response2.json()
    return data1, data2


def get_current_user() -> str | None:
    """Return the current OS username, or None if it cannot be determined."""

    try:
        result = subprocess.run(
            ["whoami"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return result.stdout.strip()
    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        FileNotFoundError,
    ):
        return None


def get_external_ip() -> Any | None:
    """Fetches the current external IP from an external service."""

    try:
        response = requests.get("https://api.ipify.org?format=json", timeout=5)
        response.raise_for_status()
        return response.json().get("ip")
    except requests.exceptions.RequestException:
        return None


def get_user_data(user_id: str | int) -> dict[str, str | int]:
    """Fetch user data for *user_id* from the example API."""

    response = requests.get(f"https://api.example.com/users/{user_id}")
    print(f"Status code: {response.status_code}")
    response.raise_for_status()
    return response.json()
