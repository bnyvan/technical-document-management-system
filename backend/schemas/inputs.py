from pydantic import BaseModel, Field

class DocumentInput(BaseModel):
    number: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=200)


class FileInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=14000000)
    encoding: str = "text"


class ReplicaInput(BaseModel):
    fidelity: str = 'clone'
    purpose: str = ''
    content: str | None = Field(default=None,max_length=14000000)
    name: str = Field(default='replica',min_length=1,max_length=200)
    assessment: str = Field(default='',max_length=4000)
