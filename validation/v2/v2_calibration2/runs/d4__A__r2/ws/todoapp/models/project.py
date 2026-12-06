"""The Project model and name validation."""
from dataclasses import dataclass


@dataclass
class Project:
    name: str
    description: str = ""

    def __post_init__(self) -> None:
        self.name = self.name.strip().lower()
        if not self.name:
            raise ValueError("project name must not be empty")
