"""Консольное приложение RAC-system. Запуск из корня проекта."""
import argparse
import sqlite3
import sys
from contextlib import closing
from getpass import getpass
from pathlib import Path

modules = Path(__file__).resolve().parents[2] / "modules"
sys.path[:0] = [str(modules), str(modules / "equipment-recommendation")]

from authentication import login
from catalog import filter_catalog, show_catalog
from equipment_data import CATEGORIES
from local_model import ModelUnavailableError, classify_equipment
from recommend_equipment import recommend_equipment
from recovery import issue_code, reset_password
from registration import register
from storage import connect

TITLE = "RAC-system | Личный кабинет и подбор сельскохозяйственной техники"


def password(prompt):
    return getpass(prompt) if sys.stdin.isatty() else input(prompt)


def registration_help():
    print("Введите фамилию и имя, уникальную почту и пароль от 8 символов.")
    print("Подтвердите пароль и согласие на обработку данных.")


def signup(db):
    name = input("Фамилия и имя > ")
    email = input("Электронная почта > ")
    first = password("Пароль от 8 символов > ")
    repeat = password("Повторите пароль > ")
    consent = input("Согласие на обработку данных (да/нет) > ").strip().lower()
    uid = register(db, name, email, first, repeat, consent in ("да", "д"))
    print(f"Создан личный кабинет №{uid}. Войдите в систему.")


def session_info(session):
    import time
    minutes = max(0, int((session.expires - time.monotonic()) / 60))
    print(f"{session.email} | Осталось полных минут: {minutes}")


def signin(db):
    return login(db, input("Почта > "), password("Пароль > "))


def enter_code(db):
    email = input("Почта > ")
    code = input("Код восстановления > ")
    first = password("Новый пароль > ")
    reset_password(db, email, code, first, password("Повторите пароль > "))
    print("Пароль изменён.")


def recover(db):
    email = input("Почта > ")
    print("Учебный код на 3 часа", issue_code(db, email))
    code = input("Введите код > ")
    first = password("Новый пароль > ")
    reset_password(db, email, code, first, password("Повторите пароль > "))
    print("Пароль изменён.")


def ranges():
    for item in filter_catalog():
        print(f'{item["name"]} | {item["min_area_ha"]}–{item["max_area_ha"]} га')


def selection(use_llm):
    def classify(text):
        print("Запрос к локальной модели Ollama…")
        return classify_equipment(text, CATEGORIES)

    print("Виды техники:", ", ".join(CATEGORIES))
    request = input("Вид техники или описание работы > ")
    area = input("Площадь в га > ")
    items = recommend_equipment(request, area, classifier=classify if use_llm else None)
    show_catalog(items)


def by_price():
    show_catalog(sorted(filter_catalog(), key=lambda item: item["price_rub"]))


def browse():
    print("Категории:", ", ".join(CATEGORIES))
    show_catalog(filter_catalog(input("Категория или Enter для всех > ")))


def guest_commands(db):
    return {
        "7": ("Правила регистрации", registration_help),
        "1": ("Регистрация", lambda: signup(db)),
        "2": ("Вход", lambda: signin(db)),
        "3": ("Восстановление пароля", lambda: recover(db)),
        "9": ("Использовать полученный код", lambda: enter_code(db)),
    }


def account_commands(session, use_llm):
    return {
        "10": ("Диапазоны площадей", ranges),
        "4": ("Подбор техники", lambda: selection(use_llm)),
        "11": ("Каталог по возрастанию цены", by_price),
        "5": ("Каталог", browse),
        "6": ("Выйти из аккаунта", None),
        "8": ("Сведения о сеансе", lambda: session_info(session)),
    }


def run(db, use_llm=False):
    print(TITLE)
    print("Учебный режим. Используйте вымышленные данные. Код восстановления виден на экране.")
    session = None
    while True:
        if session and not session.active():
            print("Время сеанса истекло. Войдите снова.")
            session = None
        if session:
            print(f"\nКабинет №{session.user_id} | {session.name} | {session.role}")
        else:
            print("\nГостевой доступ")

        actions = account_commands(session, use_llm) if session else guest_commands(db)
        for key in sorted(actions, key=int):
            print(f"{key}. {actions[key][0]}")
        choice = input("0. Завершить программу\n> ").strip()
        if choice == "0":
            return
        if session and not session.active():
            continue
        if choice not in actions:
            print("Выберите пункт текущего меню.")
            continue
        if choice == "6":
            session = None
            continue
        try:
            result = actions[choice][1]()
            if choice == "2":
                session = result
        except ValueError as error:
            print(error)
        except ModelUnavailableError as error:
            print(error, "Повторите подбор с названием из каталога.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--llm", action="store_true", help="Использовать Ollama для сложных запросов")
    args = parser.parse_args()
    try:
        with closing(connect()) as db:
            run(db, args.llm)
    except (KeyboardInterrupt, EOFError):
        print("\nРабота завершена.")
    except sqlite3.Error as error:
        sys.exit(f"Проверьте доступ к SQLite. {error}")
