from typing import TypedDict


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
