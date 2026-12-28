"""Define the data model for process information."""

from pydantic import BaseModel, NonNegativeFloat


class ProcessModel(BaseModel):
    PID: str
    Process: str
    CPU: NonNegativeFloat = 0.0
    Memory: NonNegativeFloat = 0.0
