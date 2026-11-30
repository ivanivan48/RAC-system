import re
from collections.abc import Iterable


#  словоформы
CATEGORY_WORDS = {
    "трактор": ("трактор", "трактора", "трактору", "трактором", "тракторе",
                "тракторы", "тракторов"),
    "комбайн": ("комбайн", "комбайна", "комбайну", "комбайном", "комбайне",
                "комбайны", "комбайнов"),
    "сеялка": ("сеялка", "сеялку", "сеялки", "сеялке", "сеялкой", "сеялок",
               "высевная машина", "посевная машина", "посевную машину"),
    "плуг": ("плуг", "плуга", "плугу", "плугом", "плуге", "плуги", "плугов"),
    "культиватор": ("культиватор", "культиватора", "культиватору", "культиватором",
                    "культиваторе", "культиваторы", "культиваторов"),
    "опрыскиватель": ("опрыскиватель", "опрыскивателя", "опрыскивателю",
                      "опрыскивателем", "опрыскиватели", "опрыскивателей"),
}

# Явно указанные виды или подвиды, для которых в каталоге нет позиций.
UNSUPPORTED_WORDS = (
    "погрузчик", "погрузчики", "погрузчика", "погрузчиком",
    "косилка", "косилки", "косилку", "косилкой",
    "мотоблок", "мотоблоки", "мотоблока", "мотоблоком",
    "минитрактор", "минитрактора", "мини трактор", "мини трактора",
    "гусеничный", "гусеничного", "картофелеуборочный", "картофелеуборочного",
    "свеклоуборочный", "свеклоуборочного", "кормоуборочный", "кормоуборочного",
    "дрон", "дрона", "дроном", "агродрон", "агродрона", "агродроном",
    "борона", "борону", "бороны", "бороной", "точного высева",
)

WORD_TO_CATEGORY = {
    word: category for category, words in CATEGORY_WORDS.items() for word in words
}


def word_pattern(words: Iterable[str]) -> re.Pattern[str]:
    return re.compile(r"\b(?:" + "|".join(map(re.escape, words)) + r")\b")


CATEGORY_PATTERN = word_pattern(WORD_TO_CATEGORY)
UNSUPPORTED_PATTERN = word_pattern(UNSUPPORTED_WORDS)
NEGATION_PATTERN = re.compile(
    r"\b(?:не(?:\s+(?:нужен|нужна|нужны|хочу|ищу|подойдет))?|без|кроме|вместо)"
    r"(?:\s+(?:колесный|колесного|зерноуборочный|зерноуборочного|обычный|обычную))?\s*$"
)


def category_from_words(description: str) -> str | None:
    """Ищет явно названную категорию и просит уточнения при конфликте."""
    normalized = " ".join(re.findall(r"[а-яa-z0-9]+", description.casefold().replace("ё", "е")))
    if UNSUPPORTED_PATTERN.search(normalized):
        raise ValueError("Запрошенного вида или подвида техники нет в каталоге.")

    matches = list(CATEGORY_PATTERN.finditer(normalized))
    categories = {WORD_TO_CATEGORY[match.group()] for match in matches}
    if len(categories) > 1 or any(
        NEGATION_PATTERN.search(normalized[:match.start()]) for match in matches
    ):
        raise ValueError("Неоднозначный запрос. Укажите один нужный вид техники.")
    return next(iter(categories), None)
