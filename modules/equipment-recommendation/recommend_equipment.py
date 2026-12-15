import argparse
from collections.abc import Callable
from math import isfinite
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from equipment_data import CATALOG, CATEGORIES, CatalogEntry
from equipment_vocabulary import category_from_words
from local_model import ModelUnavailableError, classify_equipment


class Recommendation(CatalogEntry):
    distance_to_optimal_ha: float
    reason: str


def validate_input(equipment_type: str, area_ha: str | float) -> tuple[str, float]:
    request = equipment_type.strip()
    area_text = str(area_ha).strip()
    if not request or not area_text:
        raise ValueError("Укажите вид техники и площадь земли.")
    if len(request) > 500:
        raise ValueError("Опишите технику не более чем в 500 символах.")

    try:
        area = float(area_text.replace(",", "."))
    except ValueError:
        raise ValueError("Площадь должна быть числом.") from None
    if not isfinite(area) or area <= 0:
        raise ValueError("Площадь должна быть конечным числом больше нуля.")
    return request, area


def resolve_category(
    request: str, classifier: Callable[[str], str | None] | None,
) -> tuple[str, str]:
    category = category_from_words(request)
    source = "словарь"
    if category is None and classifier is not None:
        category = classifier(request)
        source = "локальная модель"
    if category not in CATEGORIES:
        available = ", ".join(CATEGORIES)
        raise ValueError(f"Вид техники не распознан. Уточните запрос: {available}.")
    return category, source


def find_recommendations(category: str, area: float) -> list[Recommendation]:
    recommendations: list[Recommendation] = []
    for item in CATALOG:
        minimum = item["min_area_ha"]
        maximum = item["max_area_ha"]
        if item["category"] != category or not minimum <= area <= maximum:
            continue
        optimum = item["optimal_area_ha"]
        recommendations.append({
            **item,
            "distance_to_optimal_ha": abs(area - optimum),
            "reason": (
                f"Площадь {area:g} га входит в рабочий диапазон "
                f"{minimum:g}–{maximum:g} га. Ориентир модели — {optimum:g} га."
            ),
        })

    return sorted(
        recommendations,
        key=lambda item: (item["distance_to_optimal_ha"], item["price_rub"], item["equipment_id"]),
    )


def recommend_equipment(
    equipment_type: str, area_ha: str | float,
    *, classifier: Callable[[str], str | None] | None = None,
) -> list[Recommendation]:
    """Возвращает позиции по виду техники и площади в гектарах."""
    request, area = validate_input(equipment_type, area_ha)
    category, _ = resolve_category(request, classifier)
    return find_recommendations(category, area)


def main() -> None:
    parser = argparse.ArgumentParser(description="Подбор сельскохозяйственной техники")
    parser.add_argument("--llm", action="store_true", help="Использовать Ollama для описаний без названия техники")
    args = parser.parse_args()

    print("Подбор сельскохозяйственной техники")
    print("Виды техники:", ", ".join(CATEGORIES))
    prompt = "Опишите назначение техники: " if args.llm else "Введите вид техники: "
    try:
        equipment_type = input(prompt)
        area_ha = input("Введите площадь земли в гектарах: ")
        request, area = validate_input(equipment_type, area_ha)
        classifier = (lambda value: classify_equipment(value, CATEGORIES)) if args.llm else None
        category, source = resolve_category(request, classifier)
    except EOFError:
        print("\nВвод завершён до заполнения запроса.")
        return
    except ValueError as error:
        print(error)
        return
    except ModelUnavailableError as error:
        print(f"Сервис подбора временно недоступен. {error}")
        print("Для демонстрационного каталога повторите запуск без --llm и введите вид техники.")
        return

    print(f"Распознано: {category}. Источник: {source}.")
    recommendations = find_recommendations(category, area)
    if not recommendations:
        print("Подходящих позиций нет. Попробуйте изменить параметры запроса.")
        print("Диапазоны техники этой категории в демонстрационном каталоге:")
        for item in CATALOG:
            if item["category"] == category:
                print(f'  {item["name"]}: {item["min_area_ha"]:g}–{item["max_area_ha"]:g} га')
        return

    print("Подходящие позиции (демонстрационные данные):")
    for position, item in enumerate(recommendations, start=1):
        price = f'{item["price_rub"]:,}'.replace(",", " ")
        print(f'{position}. {item["name"]} — {item["specifications"]} — {price} руб.')
        print(f'   {item["reason"]}')


if __name__ == "__main__":
    main()
