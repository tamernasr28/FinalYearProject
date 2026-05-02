import mysql.connector
from mysql.connector import errorcode

# ── Connection config ──────────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "taml7677",
}
DB_NAME = "SportsFinalyearproject"

# ── Table definitions (order matters for FK constraints) ──────────────────────
TABLES = {}

TABLES["sports_categories"] = """
CREATE TABLE IF NOT EXISTS sports_categories (
    id          INT           AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL UNIQUE,
    description TEXT,
    icon        VARCHAR(100),
    created_at  DATETIME      DEFAULT CURRENT_TIMESTAMP
)"""

TABLES["venues"] = """
CREATE TABLE IF NOT EXISTS venues (
    id          INT           AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(150)  NOT NULL,
    address     VARCHAR(255),
    city        VARCHAR(100)  DEFAULT 'Beirut',
    latitude    DECIMAL(10,7),
    longitude   DECIMAL(10,7),
    capacity    INT,
    created_at  DATETIME      DEFAULT CURRENT_TIMESTAMP
)"""

TABLES["users"] = """
CREATE TABLE IF NOT EXISTS users (
    id              INT           AUTO_INCREMENT PRIMARY KEY,
    full_name       VARCHAR(150)  NOT NULL,
    email           VARCHAR(255)  NOT NULL UNIQUE,
    password_hash   VARCHAR(255)  NOT NULL,
    phone           VARCHAR(30),
    sport_interest  VARCHAR(100),
    status          ENUM('pending','approved','rejected') DEFAULT 'pending',
    created_at      DATETIME      DEFAULT CURRENT_TIMESTAMP
)"""

TABLES["admins"] = """
CREATE TABLE IF NOT EXISTS admins (
    id            INT           AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(150)  NOT NULL,
    email         VARCHAR(255)  NOT NULL UNIQUE,
    password_hash VARCHAR(255)  NOT NULL,
    created_at    DATETIME      DEFAULT CURRENT_TIMESTAMP
)"""

TABLES["events"] = """
CREATE TABLE IF NOT EXISTS events (
    id               INT           AUTO_INCREMENT PRIMARY KEY,
    title            VARCHAR(200)  NOT NULL,
    description      TEXT,
    sport_category   VARCHAR(100),
    venue_id         INT,
    event_date       DATE          NOT NULL,
    event_time       TIME,
    max_participants INT           DEFAULT 50,
    status           ENUM('upcoming','ongoing','completed','cancelled') DEFAULT 'upcoming',
    image_url        VARCHAR(500),
    created_by       INT,
    created_at       DATETIME      DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (venue_id)   REFERENCES venues(id)  ON DELETE SET NULL,
    FOREIGN KEY (created_by) REFERENCES admins(id)  ON DELETE SET NULL
)"""

TABLES["event_registrations"] = """
CREATE TABLE IF NOT EXISTS event_registrations (
    id              INT           AUTO_INCREMENT PRIMARY KEY,
    event_id        INT,
    event_ref       VARCHAR(50),
    event_title     VARCHAR(200),
    user_id         INT,
    guest_name      VARCHAR(150),
    guest_email     VARCHAR(255),
    guest_phone     VARCHAR(30),
    status          ENUM('pending','approved','rejected') DEFAULT 'pending',
    registered_at   DATETIME      DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE SET NULL
)"""

TABLES["activity_log"] = """
CREATE TABLE IF NOT EXISTS activity_log (
    id          INT           AUTO_INCREMENT PRIMARY KEY,
    admin_id    INT,
    action      VARCHAR(255)  NOT NULL,
    target_type VARCHAR(50),
    target_id   INT,
    created_at  DATETIME      DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES admins(id) ON DELETE SET NULL
)"""

# ── Seed data ──────────────────────────────────────────────────────────────────
SEED_SPORTS = [
    ("Football",    "Outdoor team sport",        "fa-futbol"),
    ("Basketball",  "Indoor/outdoor team sport",  "fa-basketball"),
    ("Tennis",      "Racket sport",               "fa-table-tennis-paddle-ball"),
    ("Swimming",    "Aquatic sport",              "fa-person-swimming"),
    ("Running",     "Track and road racing",      "fa-person-running"),
    ("Volleyball",  "Net team sport",             "fa-volleyball"),
    ("Cycling",     "Road and mountain cycling",  "fa-bicycle"),
    ("Boxing",      "Combat sport",               "fa-hand-fist"),
]

SEED_VENUES = [
    ("Beirut Sports Complex",   "Corniche Mazraa, Beirut",       "Beirut",  33.8869,  35.5131, 500),
    ("Sports City Stadium",     "Sports City, Beirut",           "Beirut",  33.8833,  35.4942, 2000),
    ("Hamra Community Court",   "Hamra St, Beirut",              "Beirut",  33.8938,  35.4865, 100),
    ("Jounieh Beach Arena",     "Marina Jounieh",                "Jounieh", 33.9810,  35.6178, 300),
    ("Tripoli Sports Hall",     "Al-Mina Rd, Tripoli",           "Tripoli", 34.4368,  35.8498, 400),
    ("Saida Municipal Stadium", "Sidon city center",             "Saida",   33.5571,  35.3729, 1500),
]

# Admin: password is TAML7677 — stored as bcrypt hash below (generated externally).
# For setup we store a placeholder; App.py uses werkzeug to check at runtime.
SEED_ADMIN = ("Tamer Nasr", "tamernasr1717@gmail.com",
              "$2b$12$placeholder_run_set_admin_password_script")


def create_database(cursor):
    try:
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        print(f"  Database '{DB_NAME}' ready.")
    except mysql.connector.Error as err:
        print(f"  ERROR creating database: {err}")
        raise


def create_tables(cursor):
    for name, ddl in TABLES.items():
        try:
            cursor.execute(ddl)
            print(f"  Table '{name}' created / already exists.")
        except mysql.connector.Error as err:
            print(f"  ERROR on table '{name}': {err}")
            raise


def migrate_tables(cursor):
    """Safely add new columns to existing tables without losing data."""
    checks = [
        ("event_registrations", "event_ref",
         "ALTER TABLE event_registrations ADD COLUMN event_ref VARCHAR(50) AFTER event_id"),
        ("event_registrations", "event_title",
         "ALTER TABLE event_registrations ADD COLUMN event_title VARCHAR(200) AFTER event_ref"),
    ]
    for table, col, sql in checks:
        cursor.execute(
            "SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND COLUMN_NAME=%s",
            (table, col),
        )
        if cursor.fetchone()[0] == 0:
            cursor.execute(sql)
            print(f"  Added column '{col}' to '{table}'.")

    # Make event_id nullable so frontend events (no DB row) can register
    cursor.execute(
        "SELECT IS_NULLABLE FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='event_registrations' AND COLUMN_NAME='event_id'"
    )
    row = cursor.fetchone()
    if row and row[0] == "NO":
        cursor.execute(
            "ALTER TABLE event_registrations MODIFY COLUMN event_id INT NULL"
        )
        print("  Made event_id nullable in event_registrations.")


def seed(cursor):
    # Sports categories
    cursor.executemany(
        "INSERT IGNORE INTO sports_categories (name, description, icon) VALUES (%s,%s,%s)",
        SEED_SPORTS,
    )
    # Venues
    cursor.executemany(
        "INSERT IGNORE INTO venues (name, address, city, latitude, longitude, capacity) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        SEED_VENUES,
    )
    # Admin (skip if already exists)
    cursor.execute("SELECT id FROM admins WHERE email=%s", (SEED_ADMIN[1],))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO admins (full_name, email, password_hash) VALUES (%s,%s,%s)",
            SEED_ADMIN,
        )
        print("  Admin account created — run set_admin_password() in App.py to set the real hash.")
    else:
        print("  Admin account already exists, skipping.")
    print("  Seed data inserted.")


def main():
    print("Lebanon Sports Hub — Database Setup")
    print("=" * 45)

    # Connect without specifying DB first
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("ERROR: Wrong MySQL username or password.")
        else:
            print(f"ERROR: {err}")
        return

    cursor = conn.cursor()

    print("\n[1] Creating database...")
    create_database(cursor)
    conn.database = DB_NAME

    print("\n[2] Creating tables...")
    create_tables(cursor)

    print("\n[2b] Migrating tables (adding new columns if needed)...")
    migrate_tables(cursor)

    print("\n[3] Inserting seed data...")
    seed(cursor)

    conn.commit()
    cursor.close()
    conn.close()

    print("\nDone! Database is ready.")
    print(f"  Host    : localhost")
    print(f"  Database: {DB_NAME}")
    print(f"  Tables  : {', '.join(TABLES.keys())}")
    print("\nNext step: run App.py to start the Flask server.")


if __name__ == "__main__":
    main()
