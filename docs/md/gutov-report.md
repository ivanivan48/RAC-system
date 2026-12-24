# Обновлённый отчёт по тестированию RAC-system

**Индивидуальный вклад:** Гутов Руслан, группа ДЭ 22-24\
**Проект:** RAC-system\
**Варианты использования:** UC-01 «Регистрация пользователя» и UC-03
«Восстановление пароля»\
**Тип проверки:** модульные интеграционные тесты на `unittest` с SQLite
`:memory:`\
**Внешние зависимости:** реальная база данных и Ollama не используются.

## 1. Цель работы

Цель --- расширить автоматизированную проверку учётных записей
RAC-system: сохранить проверки регистрации UC-01 и дополнить их
проверками восстановления пароля UC-03. Тесты должны проверять успешные
сценарии и отказы при некорректных входных данных, невалидном или
просроченном коде восстановления.

Проверки выполняются на временной базе данных SQLite. Это изолирует
тесты друг от друга и не изменяет рабочие данные.

## 2. Связь с вариантами использования и требованиями

  -----------------------------------------------------------------------
  Вариант                 Проверяемая             Связь с требованиями
                          функциональность        
  ----------------------- ----------------------- -----------------------
  UC-01 «Регистрация      Создание учётной        ФТ-01, ФТ-04
  пользователя»           записи, проверка        
                          обязательных полей,     
                          согласия, уникальности  
                          электронной почты и     
                          пароля                  

  UC-03 «Восстановление   Выдача кода             ФТ-01, НФТ-6.3.2
  пароля»                 восстановления,         
                          проверка кода и срока   
                          действия, установка     
                          нового пароля           
  -----------------------------------------------------------------------

UC-01 проверяется по сценарию и альтернативным потокам A1--A5 из общего
отчёта. UC-03 проверяется по основному потоку и альтернативным потокам:
пользователь не найден, неверный код, истёкший срок действия,
несовпадение паролей и повторное использование уже использованного кода.

## 3. Обновлённый набор автоматизированных тестов

Ниже приведён вариант файла `tests/test_accounts.py`. Он использует
существующие интерфейсы проекта: `connect`, `digest`, `find_user`,
`register`, `issue_code` и `reset_password`.

``` python
"""Проверка UC-01 и UC-03 без рабочей БД и внешних сервисов."""

import sys
import unittest
from pathlib import Path

modules = Path(__file__).resolve().parents[1] / "modules"
sys.path[:0] = [str(modules)]

from recovery import issue_code, reset_password
from registration import register
from storage import connect, digest, find_user


class Accounts(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

        self.email = "demo@example.org"
        self.password = "demo1234"
        self.args = (
            self.db,
            "Иван Иванов",
            self.email,
            self.password,
            self.password,
        )

    def register_user(self):
        return register(*self.args, True)

    def get_user(self):
        return find_user(self.db, self.email)

    # UC-01. Регистрация

    def test_registration_success(self):
        user_id = self.register_user()
        self.assertIsNotNone(user_id)
        self.assertEqual(self.get_user()["id"], user_id)

    def test_registration_without_consent(self):
        with self.assertRaises(ValueError):
            register(*self.args, False)
        self.assertIsNone(self.get_user())

    def test_registration_duplicate_email(self):
        self.register_user()
        with self.assertRaises(ValueError):
            register(*self.args, True)
        self.assertIsNotNone(self.get_user())

    def test_registration_passwords_do_not_match(self):
        args = (
            self.db, "Иван Иванов", self.email,
            "demo1234", "different",
        )
        with self.assertRaises(ValueError):
            register(*args, True)
        self.assertIsNone(self.get_user())

    # UC-03. Восстановление пароля

    def test_issue_recovery_code_for_registered_user(self):
        self.register_user()
        code = issue_code(self.db, self.email)
        self.assertTrue(code)

    def test_issue_recovery_code_for_unknown_email(self):
        with self.assertRaises(ValueError):
            issue_code(self.db, "unknown@example.org")

    def test_password_reset_success(self):
        self.register_user()
        code = issue_code(self.db, self.email)

        reset_password(
            self.db, self.email, code, "new12345", "new12345"
        )

        user = self.get_user()
        self.assertEqual(
            user["digest"], digest("new12345", user["salt"])
        )
        self.assertNotEqual(
            user["digest"], digest(self.password, user["salt"])
        )

    def test_old_password_is_not_valid_after_reset(self):
        self.register_user()
        code = issue_code(self.db, self.email)
        reset_password(
            self.db, self.email, code, "new12345", "new12345"
        )

        user = self.get_user()
        self.assertNotEqual(
            user["digest"], digest(self.password, user["salt"])
        )

    def test_reset_with_wrong_code(self):
        self.register_user()
        issue_code(self.db, self.email)
        user_before = self.get_user()

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, "wrong-code",
                "new12345", "new12345",
            )

        self.assertEqual(
            self.get_user()["digest"], user_before["digest"]
        )

    def test_reset_with_expired_code(self):
        self.register_user()
        code = issue_code(self.db, self.email)

        # Принудительно переводим срок действия кода в прошлое.
        self.db.execute("UPDATE recovery_codes SET expires = 0")
        self.db.commit()
        user_before = self.get_user()

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "new12345", "new12345"
            )

        self.assertEqual(
            self.get_user()["digest"], user_before["digest"]
        )

    def test_reset_passwords_do_not_match(self):
        self.register_user()
        code = issue_code(self.db, self.email)
        user_before = self.get_user()

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "new12345", "different"
            )

        self.assertEqual(
            self.get_user()["digest"], user_before["digest"]
        )

    def test_reset_password_too_short(self):
        self.register_user()
        code = issue_code(self.db, self.email)
        user_before = self.get_user()

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "short", "short"
            )

        self.assertEqual(
            self.get_user()["digest"], user_before["digest"]
        )

    def test_recovery_code_cannot_be_reused(self):
        self.register_user()
        code = issue_code(self.db, self.email)

        reset_password(
            self.db, self.email, code, "new12345", "new12345"
        )

        with self.assertRaises(ValueError):
            reset_password(
                self.db, self.email, code, "other123", "other123"
            )

        user = self.get_user()
        self.assertEqual(
            user["digest"], digest("new12345", user["salt"])
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

### Замечания по адаптации тестов

1.  Тест просроченного кода предполагает таблицу `recovery_codes` и поле
    `expires`. Если схема проекта отличается, SQL-запрос нужно привести
    к фактическому названию таблицы и поля.
2.  Проверка минимальной длины нового пароля предполагает ограничение в
    8 символов. Если в реализации UC-03 действует другое правило, тест
    нужно скорректировать.
3.  Тесты предполагают, что `issue_code` и `reset_password` сообщают об
    ошибках через `ValueError`. Если фактическая реализация использует
    другой тип исключения или возвращает код ошибки, проверки нужно
    согласовать с контрактом функций.
4.  Эти тесты проверяют логику кода в локальной БД, но не подтверждают
    фактическую доставку письма внешним почтовым сервисом.

## 4. Перечень тест-кейсов

  ---------------------------------------------------------------------------
  ID                Вариант / поток   Проверка              Ожидаемый
                                                            результат
  ----------------- ----------------- --------------------- -----------------
  TC-01-01          UC-01, основной   Регистрация с         Создана учётная
                                      корректными данными и запись, возвращён
                                      согласием             её идентификатор

  TC-01-02          UC-01, A5         Регистрация без       Регистрация
                                      согласия              отклонена,
                                                            пользователь не
                                                            создан

  TC-01-03          UC-01, A3         Повторная регистрация Дубликат не
                                      с занятым адресом     создан

  TC-01-04          UC-01, A4         Пароль и              Регистрация
                                      подтверждение         отклонена
                                      различаются           

  TC-03-01          UC-03, основной   Выдача кода           Код
                                      зарегистрированному   восстановления
                                      пользователю          выдан

  TC-03-02          UC-03, A1         Запрос восстановления Возвращена
                                      для неизвестной почты ошибка, пароль не
                                                            изменён

  TC-03-03          UC-03, основной   Сброс по действующему Новый пароль
                                      коду                  сохранён

  TC-03-04          UC-03, A3         Использование         Сброс отклонён,
                                      просроченного кода    прежний пароль
                                                            сохранён

  TC-03-05          UC-03,            Использование         Сброс отклонён,
                    альтернативный    неверного кода        прежний пароль
                                                            сохранён

  TC-03-06          UC-03, A4         Новый пароль и        Сброс отклонён,
                                      подтверждение         прежний пароль
                                      различаются           сохранён

  TC-03-07          UC-03, НФТ-6.3.2  Новый пароль короче   Сброс отклонён,
                                      допустимой длины      прежний пароль
                                                            сохранён

  TC-03-08          UC-03, защита     Повторное применение  Повторный сброс
                    кода              использованного кода  отклонён

  TC-03-09          UC-03,            Проверка старого      В хранилище
                    постусловие       пароля после сброса   находится хеш
                                                            нового пароля
  ---------------------------------------------------------------------------

## 5. Порядок запуска

Из корневой директории проекта:

``` bash
python -m unittest discover -s tests -p "test_accounts.py" -v
```

Если тестовый файл находится в другом каталоге, укажите фактический
путь. Запуск выполняется на временной базе `:memory:`.

## 6. Ожидаемые результаты и критерии прохождения

Тест считается пройденным, если фактическое поведение совпадает с
ожидаемым результатом из таблицы. Для негативных сценариев важно
проверять не только возникновение ошибки, но и неизменность сохранённого
пароля. Это подтверждает, что некорректный запрос не приводит к
частичному изменению учётной записи.

Для успешного сценария восстановления проверяется хеш нового пароля с
использованием соли пользователя. Сравнение открытых паролей с полем
`digest` не выполняется.

**Результаты фактического запуска в этот отчёт не подставлены:**
исходный код модулей проекта и схема таблицы кодов восстановления не
были приложены. После запуска набора следует внести реальные значения
Passed / Failed / Blocked / Not Run и приложить вывод `unittest`. Нельзя
указывать все тесты как Passed до фактического выполнения.

## 7. Ограничения проверки

-   Используется SQLite в памяти, поэтому не проверяется поведение
    постоянной рабочей БД.
-   Не проверяется фактическая отправка электронного письма и работа
    почтового провайдера.
-   Не проверяется веб-интерфейс формы восстановления.
-   Не проверивается интеграция с Ollama, поскольку она не относится к
    логике восстановления пароля.
-   Проверка срока действия зависит от фактической схемы хранения кода и
    поля времени истечения.

## 8. Вывод

Набор проверок расширен за счёт сценариев UC-03 «Восстановление пароля».
Помимо успешной смены пароля проверяются неизвестный пользователь,
неверный и просроченный код, несовпадение паролей, недостаточная длина
нового пароля и повторное использование кода. Для негативных сценариев
дополнительно контролируется, что пароль в базе данных остаётся
неизменным.

Таким образом, отчёт связывает требования UC-01 и UC-03 с проверяемыми
тест-кейсами. Итоговое количество успешно пройденных тестов должно быть
указано после запуска на актуальной версии RAC-system.
