"""ЛР № 2. Создание SQL-скрипта из файлов с данными о фильмах."""
import csv
import math
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = """
BEGIN TRANSACTION;
DROP TABLE IF EXISTS ratings;
DROP TABLE IF EXISTS tags;
DROP TABLE IF EXISTS movies;
DROP TABLE IF EXISTS users;

CREATE TABLE movies (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    year INTEGER,
    genres TEXT NOT NULL
);
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    gender TEXT NOT NULL,
    register_date TEXT NOT NULL,
    occupation TEXT NOT NULL
);
CREATE TABLE ratings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    movie_id INTEGER NOT NULL,
    rating REAL NOT NULL,
    timestamp INTEGER NOT NULL
);
CREATE TABLE tags (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    movie_id INTEGER NOT NULL,
    tag TEXT NOT NULL,
    timestamp INTEGER NOT NULL
);
"""


def movie(row):
    # Извлекаем только год в конце, сохраняя другие скобки в названии.
    movie_id, title, genres = row
    title = title.strip()
    match = re.search(r"\((\d{4})\)$", title)
    year = None
    if match:
        year = int(match.group(1))
        title = title[:match.start()].rstrip()
    return int(movie_id), title, year, genres


def user(row):
    user_id, name, email, gender, date, occupation = row
    return int(user_id), name, email, gender, date, occupation


def rating(row):
    user_id, movie_id, score, stamp = row
    value = float(score)
    if not math.isfinite(value):
        raise ValueError("Некорректная оценка")
    return int(user_id), int(movie_id), value, int(stamp)


def tag(row):
    user_id, movie_id, text, stamp = row
    return int(user_id), int(movie_id), text, int(stamp)


# Для оценок и меток SQLite создаёт id автоматически.
SOURCES = [
    ("movies", "movies.csv", "id,title,year,genres", movie),
    ("users", "users.txt", "id,name,email,gender,register_date,occupation", user),
    ("ratings", "ratings.csv", "user_id,movie_id,rating,timestamp", rating),
    ("tags", "tags.csv", "user_id,movie_id,tag,timestamp", tag),
]


def literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, str):
        # В SQL апостроф внутри строки записывается дважды.
        return "'" + value.replace("'", "''") + "'"
    return str(value)


def read_rows(filename, convert):
    # CSV содержит заголовок, а users.txt начинается сразу с данных.
    with (ROOT / filename).open(encoding="utf-8-sig", newline="") as stream:
        if filename.endswith(".csv"):
            rows = csv.reader(stream, strict=True)
            next(rows)
        else:
            rows = csv.reader(stream, delimiter="|", quoting=csv.QUOTE_NONE)
        for row in rows:
            if not row:
                continue
            try:
                yield convert(row)
            except ValueError as error:
                raise ValueError(f"{filename}, строка {rows.line_num}: {error}") from error


def main():
    statements = [SCHEMA]
    counts = {}
    for table, filename, columns, convert in SOURCES:
        count = 0
        for row in read_rows(filename, convert):
            values = ", ".join(map(literal, row))
            statements.append(f"INSERT INTO {table} ({columns}) VALUES ({values});")
            count += 1
        if not count:
            raise ValueError(f"Нет данных в {filename}")
        counts[table] = count
    statements.append("COMMIT;")
    sql = "\n".join(statements) + "\n"

    # Пробный запуск в памяти до изменения рабочей базы.
    test = sqlite3.connect(":memory:")
    try:
        test.executescript(sql)
    finally:
        test.close()
    with (ROOT / "db_init.sql").open("w", encoding="utf-8", newline="\n") as out:
        out.write(sql)
    for table, count in counts.items():
        print(f"{table}: {count}")


if __name__ == "__main__":
    main()
