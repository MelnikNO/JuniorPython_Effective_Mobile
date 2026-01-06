from sqlalchemy import Column, Integer, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base


class AccessRule(Base):

    __tablename__ = "access_rules"

    id = Column(Integer, primary_key=True, index=True)


    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    resource_id = Column(Integer, ForeignKey("resources.id"), nullable=False)
    permission_id = Column(Integer, ForeignKey("permissions.id"), nullable=False)

    # Связи
    role = relationship("Role", back_populates="access_rules")
    resource = relationship("Resource", back_populates="access_rules")
    permission = relationship("Permission", back_populates="access_rules")

    def __repr__(self):
        return f"<AccessRule(role_id={self.role_id}, resource_id={self.resource_id}, permission_id={self.permission_id})>"