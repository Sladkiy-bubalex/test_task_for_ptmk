from contextlib import contextmanager
from database.database import Session, engine, Base
from functools import wraps


@contextmanager
def get_session():
    "Генератор для получения сессии с базой данных"

    session = Session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def with_session(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "session" in kwargs and kwargs["session"] is not None:
            return func(*args, **kwargs)
        with get_session() as session:
            return func(*args, session=session, **kwargs)
    return wrapper


def create_table() -> None:
    "Функция для создания таблиц в базе данных"

    Base.metadata.create_all(engine)
    print("Tables created successfully")
