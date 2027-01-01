"""What the API accepts and returns."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field

Role = Literal["graduate", "employer", "admin"]

# Addresses are compared in lower case, so Asha@example.com and asha@example.com are one.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, Field(min_length=10, max_length=128)]
Token = Annotated[str, Field(min_length=1, max_length=200)]


class Registration(BaseModel):
    role: Literal["graduate", "employer"]  # Nobody can register as an admin.
    email: Email
    password: NewPassword


class SignIn(BaseModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class LinkToken(BaseModel):
    token: Token


class ForgotPassword(BaseModel):
    email: Email


class ResetPassword(BaseModel):
    token: Token
    password: NewPassword


class User(BaseModel):
    email: str
    role: Role


class Session(BaseModel):
    token: str
    expires_at: int
    user: User


class Message(BaseModel):
    message: str
