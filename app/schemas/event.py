# from datetime import datetime
# from typing import Literal
# from pydantic import BaseModel, Field, model_validator


# class EventInput(BaseModel):
#     event_id: str
#     store_id: str
#     terminal_id: str

#     event_type: Literal[
#         "sale", "return", "void",
#         "giftcard_redeem", "loyalty_earn", "loyalty_burn"
#     ]

#     occurred_at: datetime
#     reference_event_id: str | None = None
#     amount_minor: int | None = None
#     payload: dict = Field(default_factory=dict)

#     @model_validator(mode="after")
#     def validate_event(self):
#         if self.event_type in ("sale", "return") and self.amount_minor is None:
#             raise ValueError("Sale and return events require amount_minor")

#         if self.event_type in ("return", "void") and not self.reference_event_id:
#             raise ValueError("Return and void events require reference_event_id")

#         if self.amount_minor is not None and self.amount_minor < 0:
#             raise ValueError("amount_minor must be non-negative")
        
        

#         return self


# class BatchEventRequest(BaseModel):
#     events: list[EventInput] = Field(min_length=1, max_length=1000)


from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class EventInput(BaseModel):
    event_id: str
    store_id: str
    terminal_id: str

    event_type: Literal[
        "sale",
        "return",
        "void",
        "giftcard_redeem",
        "loyalty_earn",
        "loyalty_burn",
    ]

    occurred_at: datetime
    reference_event_id: str | None = None
    amount_minor: int | None = None
    payload: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_event(self):

        if not self.event_id.strip():
            raise ValueError("event_id cannot be empty")

        if not self.store_id.strip():
            raise ValueError("store_id cannot be empty")

        if not self.terminal_id.strip():
            raise ValueError("terminal_id cannot be empty")

        if (
            self.occurred_at.tzinfo is None
            or self.occurred_at.utcoffset() is None
        ):
            raise ValueError(
                "occurred_at must contain timezone information"
            )

        if self.event_type in ("sale", "return"):
            if self.amount_minor is None:
                raise ValueError(
                    "Sale and return events require amount_minor"
                )

            if self.amount_minor <= 0:
                raise ValueError(
                    "Sale and return amounts must be greater than zero"
                )

        if self.event_type in ("return", "void"):
            if not self.reference_event_id:
                raise ValueError(
                    "Return and void events require reference_event_id"
                )

        if self.amount_minor is not None and self.amount_minor < 0:
            raise ValueError(
                "amount_minor must be non-negative"
            )

        return self


class BatchEventRequest(BaseModel):
    events: list[EventInput] = Field(
        min_length=1,
        max_length=1000,
    )
