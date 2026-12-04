from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr


class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    answer: StrictStr = Field(min_length=1)
    sources: list[StrictStr]
    escalate: StrictBool
