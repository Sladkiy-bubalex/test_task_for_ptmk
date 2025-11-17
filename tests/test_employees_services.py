import pytest
from mimesis.enums import Gender
from pytest_mock.plugin import MockerFixture
from unittest.mock import patch, MagicMock
from employees.services import (
    EmployeeGenerator,
    validate_employee_dict,
    employees_to_csv,
    add_multiple_employees,
    add_multiple_employees_copy,
    mode_generate,
    mode_query_for_f_man,
    mode_optimize,
)


@pytest.fixture
def mock_session(mocker: MockerFixture):
    """Мок сессии SQLAlchemy."""
    return mocker.Mock()


@pytest.fixture
def sample_employee_dict():
    return {
        "fio": "John Doe",
        "birthdate": "1990-01-01",
        "gender": "Male"
    }


@pytest.fixture
def sample_employees_list(sample_employee_dict):
    return [sample_employee_dict.copy() for _ in range(5)]


def fake_generate_employees_batch(n):
    return [{
        "fio": "F" + str(i),
        "birthdate": "1990-01-01",
        "gender": "Male"
    } for i in range(n)]


def test_generate_employee():
    gen = EmployeeGenerator(1)
    emp = gen.generate_employee(gender=Gender.MALE)
    assert "fio" in emp and "birthdate" in emp and "gender" in emp


def test_generate_employees_batch():
    gen = EmployeeGenerator(5)
    batch = gen.generate_employees_batch(3)
    assert len(batch) == 3
    assert all(
        "fio" in e and "birthdate" in e and "gender" in e for e in batch
    )


def test_generate_employees_no_pool(monkeypatch):
    gen = EmployeeGenerator(5, num_men_with_F_surname=2)
    monkeypatch.setattr(
        gen,
        "generate_employees_batch",
        fake_generate_employees_batch
    )
    employees = gen.generate_employees()
    assert len(employees) >= 2
    assert any(e["fio"].startswith("F") for e in employees)


def test_validate_employee_dict(sample_employee_dict):
    validated = validate_employee_dict(sample_employee_dict)
    assert validated == sample_employee_dict


def test_validate_employee_dict_missing_field(sample_employee_dict):
    invalid = sample_employee_dict.copy()
    invalid.pop("fio")
    with pytest.raises(ValueError):
        validate_employee_dict(invalid)


def test_validate_employee_dict_unexpected_field(sample_employee_dict):
    invalid = sample_employee_dict.copy()
    invalid["unexpected"] = "X"
    with pytest.raises(ValueError):
        validate_employee_dict(invalid)


def test_employees_to_csv(sample_employees_list):
    csv_file = employees_to_csv(sample_employees_list)
    content = csv_file.read()
    for emp in sample_employees_list:
        assert emp["fio"] in content


@patch("employees.services.with_session", lambda f: f)
def test_add_multiple_employees_copy(mocker: MockerFixture):
    session = mocker.Mock()
    raw_conn = mocker.Mock()
    cursor = mocker.Mock()

    session.connection.return_value.connection = raw_conn
    raw_conn.cursor.return_value = cursor

    mocker.patch(
        "employees.services.get_employee_fields",
        return_value={"fio", "birthdate", "gender"}
    )
    mocker.patch(
        "employees.services.validate_employee_dict",
        side_effect=lambda x: x
    )

    employees = [{"fio": "A", "birthdate": "2000-01-01", "gender": "Male"}]

    add_multiple_employees_copy(employees, session=session)

    cursor.copy_expert.assert_called_once()
    cursor.close.assert_called_once()


@patch("employees.services.with_session", lambda f: f)
def test_add_multiple_employees(mock_session, sample_employees_list):
    mock_sess = mock_session.return_value
    add_multiple_employees(sample_employees_list, session=mock_sess)
    mock_sess.bulk_insert_mappings.assert_called()


@patch.object(EmployeeGenerator, "run")
def test_mode_generate(mock_run):
    class Args:
        count = 5
    mode_generate(Args())
    mock_run.assert_called_once()


@patch("employees.services.with_session", lambda f: f)
def test_mode_query_for_f_man(mocker: MockerFixture):
    session = mocker.Mock()
    session.query.return_value.filter.return_value.all.return_value = []
    mode_query_for_f_man(session=session)
    session.query.assert_called()


@patch("employees.services.with_session", lambda f: f)
def test_mode_optimize(mocker: MockerFixture):
    session = mocker.Mock()
    raw_conn = MagicMock()
    cursor = MagicMock()

    session.connection.return_value.connection = raw_conn
    raw_conn.cursor.return_value.__enter__.return_value = cursor

    mode_optimize(session=session)

    cursor.execute.assert_called()
