from typing import Any, Literal
from pydantic import BaseModel, Field

Severity = Literal["low","medium","high","critical"]
class Finding(BaseModel):
    finding_id:str
    rule_id:str
    issue_type: str

    table: str
    row_id: str
    column: str | None = None

    severity: Severity
    message: str

    evidence: dict[str, Any] = Field(default_factory=dict)
    suggested_action: str | None = None