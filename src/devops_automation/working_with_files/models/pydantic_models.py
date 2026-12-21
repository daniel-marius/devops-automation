from enum import Enum
from ipaddress import IPv4Address

from pydantic import BaseModel, Field


class FileExtensionEnum(str, Enum):
    CSV = ".csv"
    JSON = ".json"
    YAML = ".yaml"


class StatusEnum(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class Server(BaseModel):
    hostname: str
    ip_address: IPv4Address
    tags: dict[str, str] = Field(default_factory=dict)
    role: str
    status: StatusEnum = StatusEnum.INACTIVE
