from pydantic import BaseModel, ConfigDict


class HttpResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    status_code: int
    reason: str
    headers: dict[str, str]
