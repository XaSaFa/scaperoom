-- Schema SQLite per al projecte Aventura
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
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nom             TEXT NOT NULL,
    descripcio      TEXT,
    imatge          TEXT,
    localitzacio_id INTEGER,
    pos_x           REAL NOT NULL DEFAULT 50,
    pos_y           REAL NOT NULL DEFAULT 50,
    agafable        INTEGER NOT NULL DEFAULT 1,
    usos            INTEGER NOT NULL DEFAULT -1,
    mida            REAL NOT NULL DEFAULT 100,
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
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    objecte_id        INTEGER NOT NULL,
    target_tipus      TEXT NOT NULL CHECK(target_tipus IN ('objecte','cami')),
    target_id         INTEGER NOT NULL,
    resultat_tipus    TEXT NOT NULL CHECK(resultat_tipus IN ('obrir_cami','crear_objecte','missatge')),
    resultat_id       INTEGER,
    resultat_missatge TEXT,
    consumeix         INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (objecte_id) REFERENCES objectes(id) ON DELETE CASCADE
);
