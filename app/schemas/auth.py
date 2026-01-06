from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    message: str

class LogoutResponse(BaseModel):
    message: str

class RegisterResponse(BaseModel):
    message: str
    user_id: int

class DeleteAccountRequest(BaseModel):
    password: str
    confirm: bool = Field(..., description="Подтверждение удаления аккаунта")