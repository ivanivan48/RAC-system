"""UC-05. Фильтрация каталога и просмотр карточки техники."""
from equipment_data import CATALOG, CATEGORIES


def filter_catalog(category=""):
    category = category.strip().casefold()
    if category and category not in CATEGORIES:
        raise ValueError("Такой категории нет.")
    return [item for item in CATALOG if not category or item["category"] == category]


def show_catalog(items):
    if not items:
        print("Подходящей техники нет.")
        return
    for item in items:
        price = f'{item["price_rub"]:,}'.replace(",", " ")
        print(f'[{item["equipment_id"]}] {item["name"]} — {price} руб.')
        if "reason" in item:
            print("   ", item["reason"])
    key = input("ID для просмотра карточки или Enter для возврата > ").strip()
    if not key:
        return
    for item in items:
        if str(item["equipment_id"]) == key:
            print(f'\n{item["name"]} | {item["category"]}')
            print(item["specifications"])
            print(f'Площадь от {item["min_area_ha"]} до {item["max_area_ha"]} га')
            print(f'Цена {item["price_rub"]:,} руб.'.replace(",", " "))
            return
    raise ValueError("Выберите ID из показанного списка.")
