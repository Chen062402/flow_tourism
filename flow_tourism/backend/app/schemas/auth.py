from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin_name: str
    role: str = "admin"


class VisitorLoginRequest(BaseModel):
    name: str
    device_id: str


class VisitorTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    visitor_name: str
    role: str = "visitor"
