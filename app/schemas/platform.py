from pydantic import BaseModel, Field


class PlatformBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=100)
    description: str = Field(default=None, max_length=500)


class PlatformCreate(PlatformBase):
    pass


class PlatformRead(PlatformBase):
    id: int
    
    class Config:
        from_attributes = True


class PlatformUpdate(BaseModel):
    name: str = Field(default=None, max_length=100)
    slug: str = Field(default=None, max_length=100)
    description: str = Field(default=None, max_length=500)