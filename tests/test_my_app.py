import json
import pytest
from unittest.mock import patch
from argparse import ArgumentTypeError
from my_app import parse_date, parse_employee_list, main


def test_parse_date_valid():
    assert str(parse_date("2020-01-01")) == "2020-01-01"


def test_parse_date_invalid():
    with pytest.raises(ArgumentTypeError):
        parse_date("20200101")


def test_parse_employee_list_valid():
    data = '[{"fio": "A", "birthdate": "2000-01-01", "gender": "Male"}]'
    result = parse_employee_list(data)
    assert isinstance(result, list)
    assert isinstance(result[0], dict)


def test_parse_employee_list_invalid_json():
    with pytest.raises(ArgumentTypeError):
        parse_employee_list("{bad json}")


def test_parse_employee_list_not_list():
    with pytest.raises(ArgumentTypeError):
        parse_employee_list('{"fio": "A"}')


def run_cli(capsys, args):
    """Helper: run main() with patched sys.argv"""
    with patch("sys.argv", ["prog"] + args):
        main()
    return capsys.readouterr()


def test_cli_command_1(mocker, capsys):
    mock = mocker.patch("my_app.create_table")
    run_cli(capsys, ["1"])
    mock.assert_called_once()


def test_cli_add_single_employee(mocker, capsys):
    mock_add = mocker.patch("my_app.add_employee")

    args = [
        "2",
        "--single",
        "-f", "John Doe",
        "-b", "1990-01-01",
        "-g", "Male"
    ]

    run_cli(capsys, args)
    mock_add.assert_called_once()

    # args should be passed as a namespace argument
    passed_args = mock_add.call_args[0][0]
    assert passed_args.fio == "John Doe"
    assert str(passed_args.birthdate) == "1990-01-01"
    assert passed_args.gender == "Male"


def test_cli_add_multiple_employees(mocker, capsys):
    mock_add = mocker.patch("my_app.add_employee")

    employees_json = json.dumps([
        {"fio": "A", "birthdate": "2000-01-01", "gender": "Male"}
    ])

    args = ["2", "--employees", employees_json]

    run_cli(capsys, args)
    mock_add.assert_called_once()

    parsed = mock_add.call_args[0][0]
    assert parsed.employees[0]["fio"] == "A"


def test_cli_show_list_employees(mocker, capsys):
    mock = mocker.patch("my_app.show_list_employees")
    run_cli(capsys, ["3"])
    mock.assert_called_once()


def test_cli_generate(mocker, capsys):
    mock = mocker.patch("my_app.mode_generate")
    run_cli(capsys, ["4", "-c", "123"])
    mock.assert_called_once()
    assert mock.call_args[0][0].count == 123


def test_cli_query_f_man(mocker, capsys):
    mock = mocker.patch("my_app.mode_query_for_f_man")
    run_cli(capsys, ["5"])
    mock.assert_called_once()


def test_cli_optimize(mocker, capsys):
    mock = mocker.patch("my_app.mode_optimize")
    run_cli(capsys, ["6"])
    mock.assert_called_once()


def test_cli_no_command(capsys):
    with patch("sys.argv", ["prog"]):
        main()

    output = capsys.readouterr().out
    assert "usage" in output.lower()
    assert "employee" in output.lower()
