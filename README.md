# Свой Вконтактик: описание

Практическая работа: модель небольшой социальной сети на Python и Neo4j.

Возможности:
- загрузка пользователей и дружб без дублей при повторном запуске;
- список друзей пользователя;
- общие друзья двух пользователей;
- пользователи на расстоянии двух связей;
- рекомендации друзей по числу общих знакомых.

Модель: узлы `Person {id, name, interests}`, связи `FRIEND`.

## 1. Установка
    sudo dnf install -y podman python3 python3-pip

## 2. Запуск Neo4j
    podman run -d --name neo4j -p 7474:7474 -p 7687:7687 \
      -e NEO4J_AUTH=neo4j/password12345 \
      -v neo4j_data:/data docker.io/library/neo4j:5

Подождите 20-30 секунд. Проверка: `podman logs neo4j` (должна быть строка "Started.").

## 3. Python (из папки проекта)
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## 4. Работа
    python app.py load                  # повторный запуск не меняет количества
    python app.py friends 1
    python app.py common 1 2
    python app.py second 1
    python app.py recommend 1 --limit 5

Новые данные: `python generate_data.py` (data.json уже есть в проекте).
После изменения данных очистите базу, иначе старые связи останутся:

    podman exec neo4j cypher-shell -u neo4j -p password12345 "MATCH (n) DETACH DELETE n"

Веб-интерфейс: http://localhost:7474, запрос для просмотра графа:

    MATCH (a:Person)-[r:FRIEND]->(b:Person) RETURN a, r, b

Остановить и снова запустить: `podman stop neo4j`, `podman start neo4j`.
