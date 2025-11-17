import os
import dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import (
    Mapped,
    sessionmaker,
    declarative_base,
    mapped_column
)


dotenv.load_dotenv()

DSN = (
    f"postgresql://{os.getenv("POSTGRES_USER")}:"
    f"{os.getenv("POSTGRES_PASSWORD")}@"
    f"{os.getenv("POSTGRES_HOST")}:{os.getenv("POSTGRES_PORT")}/"
    f"{os.getenv("POSTGRES_DB")}"
)

engine = create_engine(DSN)
Session = sessionmaker(bind=engine, expire_on_commit=False)


Base = declarative_base()


class BaseModel(Base):
    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
