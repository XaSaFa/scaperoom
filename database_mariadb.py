import pymysql
from config import MARIADB_CONFIG


def get_mariadb_connection():
    return pymysql.connect(
        host=MARIADB_CONFIG['host'],
        port=MARIADB_CONFIG['port'],
        user=MARIADB_CONFIG['user'],
        password=MARIADB_CONFIG['password'],
        database=MARIADB_CONFIG['database'],
        charset=MARIADB_CONFIG['charset'],
        cursorclass=pymysql.cursors.DictCursor
    )


def _decode_row(row):
    return {
        k: (v.decode('utf-8') if isinstance(v, bytes) else v)
        for k, v in row.items()
    }


def mariadb_fetch_all(query, params=None):
    conn = get_mariadb_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            return [_decode_row(row) for row in cur.fetchall()]
    finally:
        conn.close()
