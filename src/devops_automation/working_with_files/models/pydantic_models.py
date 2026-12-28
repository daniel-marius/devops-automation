"""Pydantic models for server records and file extensions."""

from enum import Enum
from ipaddress import IPv4Address

from pydantic import BaseModel, Field


class FileExtensionEnum(str, Enum):
    """Supported file suffixes for the file-processing examples."""

    CSV = ".csv"
    JSON = ".json"
    YAML = ".yaml"


class StatusEnum(str, Enum):
    """Allowed lifecycle states for a server."""

    ACTIVE = "active"
    INACTIVE = "inactive"


class Server(BaseModel):
    """Validated server record shared by the file format implementations."""

    hostname: str
    ip_address: IPv4Address
    tags: dict[str, str] = Field(default_factory=dict)
    role: str
    status: StatusEnum = StatusEnum.INACTIVE
