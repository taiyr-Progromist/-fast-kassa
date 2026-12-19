
import os
import sqlite3
from pathlib import Path

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if DATABASE_URL:
    import psycopg2
    from psycopg2.extras import RealDictCursor

    class PostgresConnection:
        def __init__(self, url):
            self.raw = psycopg2.connect(
                url,
                sslmode="require",
                cursor_factory=RealDictCursor
            )

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            try:
                if exc_type is None:
                    self.raw.commit()
                else:
                    self.raw.rollback()
            finally:
                self.raw.close()
            return False

        def execute(self, sql, params=()):
            cur = self.raw.cursor()
            cur.execute(sql.replace("?", "%s"), params)
            return cur

        def executescript(self, sql):
            cur = self.raw.cursor()
            cur.execute(sql)
            cur.close()

    def connect():
        return PostgresConnection(DATABASE_URL)

    def init_db():
        schema = """
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY CHECK(id=1),
            login TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            pin_hash TEXT NOT NULL,
            must_change INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS businesses (
            id BIGSERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            login TEXT NOT NULL UNIQUE,
            pin_hash TEXT NOT NULL,
            phone TEXT,
            city TEXT,
            blocked INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            lang TEXT DEFAULT 'ru'
        );

        CREATE TABLE IF NOT EXISTS products (
            id BIGSERIAL PRIMARY KEY,
            business_id BIGINT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
            article TEXT NOT NULL,
            name TEXT NOT NULL,
            color TEXT DEFAULT '',
            price DOUBLE PRECISION NOT NULL DEFAULT 0,
            archived INTEGER NOT NULL DEFAULT 0,
            UNIQUE(business_id, article)
        );

        CREATE TABLE IF NOT EXISTS sizes (
            id BIGSERIAL PRIMARY KEY,
            product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            size TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            UNIQUE(product_id, size)
        );

        CREATE TABLE IF NOT EXISTS sales (
            id BIGSERIAL PRIMARY KEY,
            business_id BIGINT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
            product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            size TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price DOUBLE PRECISION NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS returns (
            id BIGSERIAL PRIMARY KEY,
            business_id BIGINT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
            sale_id BIGINT REFERENCES sales(id) ON DELETE SET NULL,
            product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            size TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            reason TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS support (
            id BIGSERIAL PRIMARY KEY,
            business_id BIGINT NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
            kind TEXT NOT NULL DEFAULT 'support',
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'waiting',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS maintenance (
            id BIGSERIAL PRIMARY KEY,
            starts_at TEXT NOT NULL,
            ends_at TEXT NOT NULL,
            notice TEXT NOT NULL,
            active INTEGER DEFAULT 1
        );
        """

        with connect() as c:
            c.executescript(schema)

else:
    DB_PATH = os.getenv(
        "DATABASE_PATH",
        "/tmp/fastkassa.sqlite3"
    )

    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

    def connect():
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        return con

    def init_db():
        with connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS admin(
                id INTEGER PRIMARY KEY CHECK(id=1),
                login TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                pin_hash TEXT NOT NULL,
                must_change INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS businesses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                login TEXT NOT NULL UNIQUE,
                pin_hash TEXT NOT NULL,
                phone TEXT,
                city TEXT,
                blocked INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                lang TEXT DEFAULT 'ru'
            );

            CREATE TABLE IF NOT EXISTS products(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
                article TEXT NOT NULL,
                name TEXT NOT NULL,
                color TEXT DEFAULT '',
                price REAL NOT NULL DEFAULT 0,
                archived INTEGER NOT NULL DEFAULT 0,
                UNIQUE(business_id, article)
            );

            CREATE TABLE IF NOT EXISTS sizes(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                size TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0,
                UNIQUE(product_id, size)
            );

            CREATE TABLE IF NOT EXISTS sales(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                size TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS returns(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
                sale_id INTEGER REFERENCES sales(id) ON DELETE SET NULL,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                size TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                reason TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS support(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                business_id INTEGER NOT NULL REFERENCES businesses(id) ON DELETE CASCADE,
                kind TEXT NOT NULL DEFAULT 'support',
                message TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'waiting',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS maintenance(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                starts_at TEXT NOT NULL,
                ends_at TEXT NOT NULL,
                notice TEXT NOT NULL,
                active INTEGER DEFAULT 1
            );
            """)
