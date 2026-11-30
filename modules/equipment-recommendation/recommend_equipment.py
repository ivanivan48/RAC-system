import argparse
from collections.abc import Callable
from math import isfinite
from typing import TypedDict

from equipment_vocabulary import category_from_words
from local_model import ModelUnavailableError, classify_equipment


class Equipment(TypedDict):
    equipment_id: int
    name: str
    category: str
    specifications: str
    price_rub: int


class CatalogEntry(Equipment):
    min_area_ha: float
    max_area_ha: float
    optimal_area_ha: float


class Recommendation(CatalogEntry):
    distance_to_optimal_ha: float
    reason: str


# Названия, рабочие диапазоны и цены условные и служат для проверки модуля.
CATALOG: tuple[CatalogEntry, ...] = (
    {
        "equipment_id": 1,
        "name": "Трактор Т-80",
        "category": "трактор",
        "specifications": "Колёсный, мощность 80 л. с.",
        "price_rub": 2_500_000,
        "min_area_ha": 1,
        "max_area_ha": 75,
        "optimal_area_ha": 25,
    },
    {
        "equipment_id": 2,
        "name": "Трактор Т-150",
        "category": "трактор",
        "specifications": "Колёсный, мощность 150 л. с.",
        "price_rub": 5_100_000,
        "min_area_ha": 40,
        "max_area_ha": 200,
        "optimal_area_ha": 80,
    },
    {
        "equipment_id": 3,
        "name": "Комбайн К-180",
        "category": "комбайн",
        "specifications": "Зерноуборочный, ширина жатки 5 м",
        "price_rub": 9_800_000,
        "min_area_ha": 30,
        "max_area_ha": 500,
        "optimal_area_ha": 200,
    },
    {
        "equipment_id": 4,
        "name": "Сеялка С-4",
        "category": "сеялка",
        "specifications": "Зерновая, ширина захвата 4 м",
        "price_rub": 1_250_000,
        "min_area_ha": 5,
        "max_area_ha": 120,
        "optimal_area_ha": 45,
    },
    {
        "equipment_id": 5,
        "name": "Плуг П-4",
        "category": "плуг",
        "specifications": "Навесной, четыре корпуса",
        "price_rub": 430_000,
        "min_area_ha": 5,
        "max_area_ha": 110,
        "optimal_area_ha": 55,
    },
    {
        "equipment_id": 6,
        "name": "Культиватор КУ-6",
        "category": "культиватор",
        "specifications": "Предпосевной, ширина захвата 6 м",
        "price_rub": 860_000,
        "min_area_ha": 15,
        "max_area_ha": 180,
        "optimal_area_ha": 90,
    },
    {
        "equipment_id": 7,
        "name": "Опрыскиватель ОП-18",
        "category": "опрыскиватель",
        "specifications": "Прицепной, бак 2000 л, штанга 18 м",
        "price_rub": 1_550_000,
        "min_area_ha": 20,
        "max_area_ha": 250,
        "optimal_area_ha": 110,
    },
)
CATEGORIES = tuple(dict.fromkeys(item["category"] for item in CATALOG))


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
