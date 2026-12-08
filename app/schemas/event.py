from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class EventInput(BaseModel):
    event_id: str
    store_id: str
    terminal_id: str

    event_type: Literal[
        "sale", "return", "void",
        "giftcard_redeem", "loyalty_earn", "loyalty_burn"
    ]

    occurred_at: datetime
    reference_event_id: str | None = None
    amount_minor: int | None = None
    payload: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_event(self):
        if self.event_type in ("sale", "return") and self.amount_minor is None:
            raise ValueError("Sale and return events require amount_minor")

        if self.event_type in ("return", "void") and not self.reference_event_id:
            raise ValueError("Return and void events require reference_event_id")

        if self.amount_minor is not None and self.amount_minor < 0:
            raise ValueError("amount_minor must be non-negative")

        return self


class BatchEventRequest(BaseModel):
    events: list[EventInput] = Field(min_length=1, max_length=1000)