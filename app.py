"""Свой Вконтактик: небольшая социальная сеть в Neo4j."""
import argparse
import json
import os
import sys
from pathlib import Path

from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable

DATA_FILE = Path(__file__).with_name("data.json")


def load(session) -> None:
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))

    pairs = set()
    for first, second in data["friendships"]:
        if first == second:
            print(f"Пропущена дружба с самим собой: {first}")
            continue
        pairs.add(tuple(sorted((first, second))))  # А-Б и Б-А — одна пара

    session.run(
        "CREATE CONSTRAINT person_id_unique IF NOT EXISTS "
        "FOR (p:Person) REQUIRE p.id IS UNIQUE"
    ).consume()

    session.run(
        """
        UNWIND $people AS row
        MERGE (p:Person {id: row.id})
        SET p.name = row.name, p.interests = row.interests
        """,
        people=data["people"],
    ).consume()

    session.run(
        """
        UNWIND $pairs AS pair
        MATCH (a:Person {id: pair[0]})
        MATCH (b:Person {id: pair[1]})
        MERGE (a)-[:FRIEND]->(b)
        """,
        pairs=[list(p) for p in sorted(pairs)],
    ).consume()

    people = session.run("MATCH (p:Person) RETURN count(p) AS n").single()["n"]
    links = session.run("MATCH ()-[f:FRIEND]->() RETURN count(f) AS n").single()["n"]
    print(f"Пользователей: {people}")
    print(f"Связей дружбы: {links}")


def check_user(session, person_id: int) -> None:
    record = session.run(
        "MATCH (p:Person {id: $id}) RETURN p.name AS name", id=person_id
    ).single()
    if record is None:
        sys.exit(f"Пользователь с id={person_id} не найден")
    print(f"Пользователь {person_id}: {record['name']}")


def friends(session, person_id: int):
    return session.run(
        """
        MATCH (:Person {id: $id})-[:FRIEND]-(f:Person)
        RETURN DISTINCT f.id AS id, f.name AS name
        ORDER BY name, id
        """,
        id=person_id,
    ).data()


def common_friends(session, first_id: int, second_id: int):
    return session.run(
        """
        MATCH (:Person {id: $first})-[:FRIEND]-(f:Person)-[:FRIEND]-(:Person {id: $second})
        RETURN DISTINCT f.id AS id, f.name AS name
        ORDER BY name, id
        """,
        first=first_id,
        second=second_id,
    ).data()


def second_level(session, person_id: int):
    return session.run(
        """
        MATCH (me:Person {id: $id})-[:FRIEND]-(:Person)-[:FRIEND]-(other:Person)
        WHERE other <> me AND NOT (me)-[:FRIEND]-(other)
        RETURN DISTINCT other.id AS id, other.name AS name
        ORDER BY name, id
        """,
        id=person_id,
    ).data()


def recommend(session, person_id: int, limit: int | None = None):
    query = """
        MATCH (me:Person {id: $id})-[:FRIEND]-(mutual:Person)-[:FRIEND]-(c:Person)
        WHERE c <> me AND NOT (me)-[:FRIEND]-(c)
        WITH DISTINCT c, mutual
        ORDER BY mutual.name, mutual.id
        WITH c, count(mutual) AS total, collect(mutual.name) AS names
        RETURN c.id AS id, c.name AS name, total, names
        ORDER BY total DESC, name, id
    """
    if limit is not None:
        query += " LIMIT $limit"
    return session.run(query, id=person_id, limit=limit).data()


def show(rows) -> None:
    if not rows:
        print("Ничего не найдено")
    for row in rows:
        line = f"{row['id']:>3}  {row['name']}"
        if "total" in row:
            line += f" | общих друзей: {row['total']} ({', '.join(row['names'])})"
        print(line)


def positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("нужно число больше 0")
    return value


def parse_args():
    parser = argparse.ArgumentParser(description="Свой Вконтактик")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("load", help="загрузить данные")
    for name, text in (("friends", "друзья"), ("second", "через одно знакомство")):
        sub.add_parser(name, help=text).add_argument("id", type=int)
    common = sub.add_parser("common", help="общие друзья")
    common.add_argument("first", type=int)
    common.add_argument("second", type=int)
    rec = sub.add_parser("recommend", help="рекомендации")
    rec.add_argument("id", type=int)
    rec.add_argument("--limit", type=positive)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    auth = ("neo4j", os.getenv("NEO4J_PASSWORD", "password12345"))
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")

    try:
        with GraphDatabase.driver(uri, auth=auth) as driver:
            driver.verify_connectivity()
            with driver.session() as session:
                if args.command == "load":
                    load(session)
                elif args.command == "common":
                    check_user(session, args.first)
                    check_user(session, args.second)
                    show(common_friends(session, args.first, args.second))
                else:
                    check_user(session, args.id)
                    if args.command == "friends":
                        show(friends(session, args.id))
                    elif args.command == "second":
                        show(second_level(session, args.id))
                    else:
                        show(recommend(session, args.id, args.limit))
    except AuthError:
        sys.exit("Неверный пароль Neo4j (переменная NEO4J_PASSWORD)")
    except ServiceUnavailable:
        sys.exit("Neo4j недоступен: проверьте, что контейнер запущен и уже стартовал")


if __name__ == "__main__":
    main()
