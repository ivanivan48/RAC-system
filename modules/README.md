# Программные модули

Единая команда запуска из корня — `python projects/src/app.py`. Интерфейс расположен в [app.py](../projects/src/app.py). Каждая функция получает соединение SQLite или обычные значения Python. Передача файлов между командами не требуется.

| Сценарий | Код | Документация |
|---|---|---|
| UC-01 | [registration.py](registration.py) | [Регистрация](registration/README.md) |
| UC-02 | [authentication.py](authentication.py) | [Авторизация](authentication/README.md) |
| UC-03 | [recovery.py](recovery.py) | [Восстановление пароля](recovery/README.md) |
| UC-04 | [recommend_equipment.py](equipment-recommendation/recommend_equipment.py) | [Подбор техники](equipment-recommendation/README.md) |
| UC-05 | [catalog.py](catalog.py) | [Каталог](catalog/README.md) |

[storage.py](storage.py) создаёт таблицу users, нормализует почту при поиске и вычисляет хеш пароля с солью. Регистрация возвращает целочисленный ID. Авторизация и восстановление используют ту же запись, найденную по почте.

[equipment_data.py](equipment_data.py) содержит единый набор CATALOG. Подбор передаёт в show_catalog список словарей с целочисленным equipment_id и дополнительным полем reason. Цена указана в рублях, площадь — в гектарах. При ошибке ввода меню перехватывает ValueError.
