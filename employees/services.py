import io
import random
import time
import timeit
from contextlib import contextmanager
from functools import lru_cache
from multiprocessing import Pool
from database.models import Employee
from database.services import with_session
from mimesis import Person
from mimesis.enums import Gender
from typing import List
from argparse import Namespace
from sqlalchemy import func
from sqlalchemy.orm import Session, context
from sqlalchemy.exc import ProgrammingError
from psycopg2.errors import UndefinedTable



@contextmanager
def timer(label:str):
    start = timeit.default_timer()
    yield
    end = timeit.default_timer()
    print(f"{label}: {end - start:.2f} seconds")


class EmployeeGenerator:
    "Класс для генерации данных о сотрудниках и отправки их в БД."

    def __init__(self, num_employees: int, num_men_with_F_surname: int = 100):
        self.num_employees = num_employees
        self.num_men_with_F_surname = num_men_with_F_surname
        self.person = Person()

    def generate_employee(self, gender: Gender = None) -> dict:
        "Генерирует одного сотрудника с учетом пола."

        fio = self.person.full_name(gender=gender)
        birthdate = self.person.birthdate(min_year=1960, max_year=2005)

        return {
            "fio": fio,
            "birthdate": birthdate,
            "gender": gender.name.capitalize()
        }

    def generate_employees_batch(self, num_employees: int) -> List[dict]:
        "Генерирует пакет сотрудников в одном процессе."

        person = Person()
        employees = []

        for _ in range(num_employees):
            gender = random.choice([Gender.MALE, Gender.FEMALE])
            fio = person.full_name(gender=gender)
            birthdate = person.birthdate(min_year=1960, max_year=2005)
            employees.append({
                "fio": fio,
                "birthdate": birthdate,
                "gender": gender.name.capitalize()
            })

        return employees

    def generate_employees(self) -> List[dict]:
        "Генерирует список сотрудников с использованием мультипроцессинга."

        num_processes = 5
        employees_per_process = (
            self.num_employees - self.num_men_with_F_surname
        ) // num_processes

        with Pool(processes=num_processes) as pool:
            result = pool.map(
                self.generate_employees_batch,
                [employees_per_process] * num_processes
            )

        employees = [employee for sublist in result for employee in sublist]

        for _ in range(self.num_men_with_F_surname):
            male_employee = self.generate_employee(gender=Gender.MALE)
            male_employee["fio"] = f"F{male_employee['fio'][1:]}"
            employees.append(male_employee)

        return employees

    def send_to_db(self, employees: List[dict]) -> None:
        "Метод для отправки данных в БД."

        add_multiple_employees_copy(employees)

    def run(self) -> None:
        "Главный метод запуска генерации данных и отправки в БД."

        employees = self.generate_employees()
        self.send_to_db(employees)


def employees_to_csv(employees: List[dict]) -> str:
    "Функция для конвертации списка сотрудников в CSV формат."

    columns = list(get_employee_fields())
    output = io.StringIO()

    for e in employees:
        row = [str(e[col]) for col in columns]
        output.write(",".join(row) + "\n")

    output.seek(0)
    return output


@with_session
def add_multiple_employees_copy(employees: List[dict], session: Session):
    """
    Функция для втавски большого количетсва строк в БД,
    с использованием COPY (PostgreSQL).
    """

    validated = [validate_employee_dict(e) for e in employees]

    csv_file = employees_to_csv(validated)
    columns = ",".join(get_employee_fields())

    raw_conn = session.connection().connection
    cursor = raw_conn.cursor()

    try:
        cursor.copy_expert(
            f"COPY employees ({columns}) FROM STDIN WITH (FORMAT csv)",
            csv_file
        )
    except UndefinedTable:
        print("The Employees table does not exist.")

    cursor.close()


@lru_cache
def get_employee_fields() -> set[str]:
    "Функция для получения списка полей в модели сотрудника."

    fields = {col.key for col in Employee.__table__.columns}
    fields.discard("id")
    return fields


def validate_employee_dict(data: dict) -> dict:
    "Функция для валидации данных сотрудника."

    employee_fileds = get_employee_fields()

    unexpected = set(data.keys()) - employee_fileds
    if unexpected:
        raise ValueError(f"Unexpected fields in employee: {unexpected}")

    missing = employee_fileds - set(data.keys())
    if missing:
        raise ValueError(f"Missing fields in employee: {missing}")

    return data


@with_session
def add_multiple_employees(employees: List[dict], session: Session) -> None:
    "Функция для добавления нескольких сотрудников в БД."

    validated = [validate_employee_dict(e) for e in employees]
    session.bulk_insert_mappings(Employee, validated)


def add_employee(args: Namespace) -> None:
    "Обработчик добавления сотрудника(ов) в БД."

    employee_fields = get_employee_fields()

    provided_fields = {
        k: v for k, v in vars(args).items()
        if k in employee_fields and v is not None
    }

    if getattr(args, "employees", None):
        return add_multiple_employees(args.employees)

    if getattr(args, "single", False):
        try:
            validated = validate_employee_dict(provided_fields)
            obj = Employee(**validated)
            obj.save_db()
            print(f"Employee {validated['fio']} added to database")
        except ProgrammingError:
            print("The Employees table does not exist.")
        except Exception as e:
            print(
                f"Error adding employee "
                f"{provided_fields.get('fio', '<unknown>')}: {e}"
            )


@with_session
def show_list_employees(session: Session) -> None:
    """
    Функция вывода всех сотрудников, уникальных по ФИО + дате рождения,
    отсортированных по ФИО.
    """

    subq = (
        session.query(
            Employee.fio,
            Employee.birthdate,
            func.min(Employee.id).label("min_id")
        )
        .group_by(Employee.fio, Employee.birthdate)
        .subquery()
    )

    query = (
        session.query(Employee)
        .join(subq, Employee.id == subq.c.min_id)
        .order_by(Employee.fio)
    )

    employees = query.all()

    for employee in employees:
        print(f"FIO: {employee.fio}, Birthdate: {employee.birthdate}, "
              f"Gender: {employee.gender}, Age: {employee.get_age()}")


def mode_generate(args: Namespace) -> None:
    "Функция запуска генерации N количества фейковых сотруников."

    EmployeeGenerator(num_employees=args.count).run()


@with_session
def mode_query_for_f_man(session: Session) -> None:
    "Функция запуска выгрузки данных из БД, мужчин с фамилией на букву F."

    try:
        with timer("ORM Query time all fields"):
            (
                session.query(Employee)
                .filter(Employee.gender == "Male", Employee.fio.like("F%"))
                .all()
            )

        with timer("ORM Query time across specific fields"):
            (
            session.query(Employee.fio, Employee.gender)
            .filter(Employee.gender == "Male", Employee.fio.like("F%"))
            .all()
        )
    except ProgrammingError:
        print("The Employees table does not exist.")


@with_session
def mode_optimize(session: Session) -> None:
    "Создание partial index для ускорения выборки мужчин с fio на F"

    raw_conn = session.connection().connection
    with raw_conn.cursor() as cursor:
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_male_fio_partial
            ON employees (fio)
            WHERE gender = 'Male';
        """)
        with timer("CORE Query time for partial index across all fields"):
            cursor.execute("""
                SELECT *
                FROM employees
                WHERE gender='Male' AND fio LIKE 'F%'
            """)
        cursor.fetchall()
        with timer("CORE Query time for partial index across specific fields"):
            cursor.execute("""
                SELECT fio, gender
                FROM employees
                WHERE gender='Male' AND fio LIKE 'F%'
            """)
        cursor.fetchall()
