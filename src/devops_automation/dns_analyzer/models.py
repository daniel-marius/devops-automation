"""DNS analyzer models for domains and DNS resolver responses."""

import re

from pydantic import (
    BaseModel,
    ConfigDict,
    NonNegativeFloat,
    computed_field,
    field_validator,
)

"""Regular expressions and Pydantic models for DNS domains and resolver responses."""
DNS_LABEL_PATTERN = (
    # Matches one DNS label. It starts and ends with a letter or digit,
    # permits internal hyphens, and allows at most 63 characters.
    # Examples: "a", "example", "api-1"
    # Rejected: "-api", "api-", "_api"
    r"[a-zA-Z0-9]"
    r"(?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
)

"""Regular expressions for DNS labels and domains."""
DNS_DOMAIN_PATTERN = (
    # Matches a domain made from one or more dot-separated labels.
    # Examples: "example.com", "api.example.com", "example.com."
    # Rejected: "bad_domain.com", "-api.example", "example..com",
    # "example.com.." (only one trailing dot is allowed).
    rf"^(?:{DNS_LABEL_PATTERN}\.)*"
    rf"{DNS_LABEL_PATTERN}\.?$"
)

"""Compiled regular expression for DNS domain validation."""
DNS_DOMAIN_REGEX = re.compile(DNS_DOMAIN_PATTERN)


class Domain(BaseModel):
    """Pydantic model representing a DNS domain with validation and computed properties."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        frozen=True,
    )

    name: str

    @field_validator("name")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        """Validate and normalize the domain name."""

        new_value: str = value.lower()

        # Remove trailing DNS root dot for normalization.
        normalized: str = new_value.removesuffix(".")

        # Validate total length.
        if not normalized or len(normalized) > 253:
            raise ValueError("Invalid DNS domain length")

        # Validate DNS label syntax.
        if not DNS_DOMAIN_REGEX.fullmatch(new_value):
            raise ValueError("Invalid DNS domain syntax")

        return normalized

    @computed_field
    @property
    def labels(self) -> list[str]:
        """Return the list of DNS labels for the domain."""
        return self.name.rstrip(".").split(".")

    @computed_field
    @property
    def tld(self) -> str:
        """Return the top-level domain (TLD) of the domain."""
        return self.labels[-1]

    @computed_field
    @property
    def is_fqdn(self) -> bool:
        """Return True if the domain is a fully qualified domain name (FQDN)."""
        return len(self.labels) >= 2


class DnsResolverResponse(BaseModel):
    """Pydantic model representing a DNS resolver response."""

    domain_name: str
    status: str
    time_ms: NonNegativeFloat = 0.0
    ipv4_addresses: str = ""
