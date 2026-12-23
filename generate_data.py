"""Создаёт data.json со случайными пользователями и дружбами."""
import json
import random
from itertools import combinations
from pathlib import Path

FIRST = ["Алексей", "Иван", "Пётр", "Дмитрий", "Сергей", "Андрей", "Максим", "Никита"]
LAST = ["Смирнов", "Кузнецов", "Попов", "Соколов", "Лебедев", "Новиков", "Морозов", "Волков"]
INTERESTS = ["музыка", "кино", "спорт", "игры", "книги", "путешествия", "программирование", "фото"]


def main() -> None:
    rng = random.Random(42)  # фиксированное зерно: данные воспроизводимы
    people = [
        {
            "id": i,
            "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            "interests": rng.sample(INTERESTS, rng.randint(1, 3)),
        }
        for i in range(1, 31)
    ]
    # combinations даёт только пары (a, b) с a < b: без петель и повторов
    pairs = list(combinations(range(1, 31), 2))
    data = {"people": people, "friendships": sorted(rng.sample(pairs, 60))}
    path = Path(__file__).with_name("data.json")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Записано: {path}")


if __name__ == "__main__":
    main()
