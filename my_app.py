import sys
import json
import argparse
import datetime
from database.services import create_table
from employees.services import (
    add_employee,
    show_list_employees,
    mode_generate,
    mode_query_for_f_man,
    mode_optimize
)


def parse_date(s: str) -> datetime.date:
    "Функция для парсинга даты"

    try:
        return datetime.datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError("Date must be in YYYY-MM-DD format")


def parse_employee_list(s: str) -> list:
    "Функция для парсинга JSON данных о сотрудниках"

    try:
        data = json.loads(s)
        if not isinstance(data, list):
            raise ValueError("Error, expected data as a list")
        if not all(isinstance(item, dict) for item in data):
            raise ValueError("Error, expected list of dictionaries")
        return data
    except Exception as e:
        raise argparse.ArgumentTypeError(f"Invalid JSON: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Employee directory management CLI",
        epilog="Use --help for more information",
    )

    sub = parser.add_subparsers(dest="command")

    parser1 = sub.add_parser("1", help="Create database table")
    parser1.set_defaults(func=create_table)

    parser2 = sub.add_parser("2", help="Add one or more employees")

    parser2.add_argument(
        "--employees",
        type=parse_employee_list,
        help="Accepts a list of employees in JSON format",
    )
    parser2.add_argument(
        "--single",
        action="store_true",
        help="Accepts data of one employee"
    )

    parser2.add_argument(
        "-f",
        "--fio",
        dest="fio",
        required="--single" in sys.argv,
        help="Employee full name",
    )
    parser2.add_argument(
        "-b",
        "--birthdate",
        type=parse_date,
        dest="birthdate",
        required="--single" in sys.argv,
        help="Employee birthdate",
    )
    parser2.add_argument(
        "-g",
        "--gender",
        dest="gender",
        choices=["Male", "Female"],
        required="--single" in sys.argv,
        help="Employee gender",
    )
    parser2.set_defaults(func=add_employee)

    parser3 = sub.add_parser("3", help="Show all employees")
    parser3.set_defaults(func=show_list_employees)

    parser4 = sub.add_parser("4", help="Generate N employees")
    parser4.add_argument("-c", "--count", type=int, default=1_000_000)
    parser4.set_defaults(func=mode_generate)

    parser5 = sub.add_parser(
        "5",
        help="Query male employees with surname starting with F"
    )
    parser5.set_defaults(func=mode_query_for_f_man)

    parser6 = sub.add_parser(
        "6",
        help="Create indexes and rerun optimized query"
    )
    parser6.set_defaults(func=mode_optimize)

    args = parser.parse_args()
    if hasattr(args, "func"):
        if args.command in ["1", "3", "5", "6"]:
            args.func()
        else:
            args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
