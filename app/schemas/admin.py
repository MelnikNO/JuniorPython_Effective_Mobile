from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ========== РОЛИ ==========

class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class RoleResponse(RoleBase):
    id: int
    user_count: Optional[int] = 0

    class Config:
        from_attributes = True


# ========== РАЗРЕШЕНИЯ ==========

class PermissionBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None


class PermissionCreate(PermissionBase):
    pass


class PermissionResponse(PermissionBase):
    id: int

    class Config:
        from_attributes = True


# ========== РЕСУРСЫ ==========

class ResourceBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None


class ResourceResponse(ResourceBase):
    id: int

    class Config:
        from_attributes = True


# ========== ПРАВИЛА ДОСТУПА ==========

class AccessRuleBase(BaseModel):
    role_id: int
    resource_id: int
    permission_id: int


class AccessRuleCreate(AccessRuleBase):
    pass


class AccessRuleResponse(AccessRuleBase):
    id: int
    role_name: Optional[str] = None
    resource_name: Optional[str] = None
    permission_name: Optional[str] = None

    class Config:
        from_attributes = True


# ========== УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ ==========

class UserRoleAssignment(BaseModel):
    user_id: int
    role_id: int


class UserRoleResponse(BaseModel):
    user_id: int
    user_email: str
    role_id: int
    role_name: str

    class Config:
        from_attributes = True


class UserPermissionsResponse(BaseModel):
    user_id: int
    email: str
    roles: List[str]
    permissions: List[str]
    is_superuser: bool