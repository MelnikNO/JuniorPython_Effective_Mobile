from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


class Permission(Base):

    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    code = Column(String(50), unique=True, index=True, nullable=False)  
    description = Column(String(255))

    # Связи
    access_rules = relationship("AccessRule", back_populates="permission")

    def __repr__(self):
        return f"<Permission(id={self.id}, code={self.code})>"