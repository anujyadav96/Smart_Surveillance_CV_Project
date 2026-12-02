from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.services.security import password_is_strong


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return v.strip()

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:
        if not password_is_strong(v):
            raise ValueError("Password must be 8-72 characters and include a letter and a number")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class ProfileUpdateIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)


class ChangePasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def strong(cls, v: str) -> str:
        if not password_is_strong(v):
            raise ValueError("Password must be 8-72 characters and include a letter and a number")
        return v


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def strong(cls, v: str) -> str:
        if not password_is_strong(v):
            raise ValueError("Password must be 8-72 characters and include a letter and a number")
        return v


class AnalyzeTextIn(BaseModel):
    headline: Optional[str] = Field(default=None, max_length=300)
    text: str = Field(min_length=20, max_length=50000)
    source_type: Literal["text", "image"] = "text"

    @field_validator("text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 20:
            raise ValueError("Text must be at least 20 characters")
        return v


class AnalyzeUrlIn(BaseModel):
    url: str = Field(min_length=8, max_length=2048)


class FactCheckIn(BaseModel):
    query: str = Field(min_length=5, max_length=300)


class RoleUpdateIn(BaseModel):
    role: Literal["user", "admin"]
