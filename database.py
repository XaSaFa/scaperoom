import sqlite3
from config import DB_PATH

_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS localitzacions (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nom       TEXT NOT NULL,
    descripcio TEXT,
    imatge    TEXT,
    inici     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS camins (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nom1          TEXT NOT NULL,
    nom2          TEXT NOT NULL,
    localitzacio1 INTEGER NOT NULL,
    localitzacio2 INTEGER NOT NULL,
    tancat        INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (localitzacio1) REFERENCES localitzacions(id),
    FOREIGN KEY (localitzacio2) REFERENCES localitzacions(id)
);

CREATE TABLE IF NOT EXISTS objectes (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    nom            TEXT NOT NULL,
    descripcio     TEXT,
    imatge         TEXT,
    localitzacio_id INTEGER,
    pos_x          REAL NOT NULL DEFAULT 50,
    pos_y          REAL NOT NULL DEFAULT 50,
    agafable       INTEGER NOT NULL DEFAULT 1,
    usos           INTEGER NOT NULL DEFAULT -1,
    mida           REAL NOT NULL DEFAULT 100,
    FOREIGN KEY (localitzacio_id) REFERENCES localitzacions(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS combinacions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    objecte_a   INTEGER NOT NULL,
    objecte_b   INTEGER NOT NULL,
    resultat_id INTEGER NOT NULL,
    FOREIGN KEY (objecte_a)   REFERENCES objectes(id) ON DELETE CASCADE,
    FOREIGN KEY (objecte_b)   REFERENCES objectes(id) ON DELETE CASCADE,
    FOREIGN KEY (resultat_id) REFERENCES objectes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS interaccions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    objecte_id       INTEGER NOT NULL,
    target_tipus     TEXT NOT NULL CHECK(target_tipus IN ('objecte','cami')),
    target_id        INTEGER NOT NULL,
    resultat_tipus   TEXT NOT NULL CHECK(resultat_tipus IN ('obrir_cami','crear_objecte','missatge')),
    resultat_id      INTEGER,
    resultat_missatge TEXT,
    consumeix        INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (objecte_id) REFERENCES objectes(id) ON DELETE CASCADE
);
"""


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(_SCHEMA)
    conn.commit()
    conn.close()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def execute_query(query, params=None, fetch=True):
    conn = get_db_connection()
    try:
        cur = conn.execute(query, params or ())
        if fetch:
            return [dict(row) for row in cur.fetchall()]
        else:
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()


def execute_single(query, params=None):
    conn = get_db_connection()
    try:
        cur = conn.execute(query, params or ())
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
