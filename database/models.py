from database.database import BaseModel
from database.services import with_session
from sqlalchemy.orm import Mapped, Session
from datetime import date


class Employee(BaseModel):
    __tablename__ = "employees"

    fio: Mapped[str]
    birthdate: Mapped[date]
    gender: Mapped[str]

    def get_age(self):
        birthdate = self.birthdate
        today = date.today()
        return (
            today.year - birthdate.year -
            ((today.month, today.day) < (birthdate.month, birthdate.day))
        )

    @with_session
    def save_db(self, session: Session) -> None:
        session.add(self)

    def __repr__(self):
        return (f"Employee(id={self.id}, fio={self.fio}, "
                f"birthdate={self.birthdate}, gender={self.gender})")
