
from pydantic import BaseModel, EmailStr, Field


# Data received during user registration
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


# Data received during user login
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# User information returned by the API
class UserResponse(BaseModel):
    id: int
    email: EmailStr
    is_active: bool

    model_config = {"from_attributes": True}


# JWT token response
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
