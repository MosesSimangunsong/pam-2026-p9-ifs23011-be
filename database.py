import psycopg2
import psycopg2.extras
from contextlib import contextmanager
from config import Config


def get_connection():
    """
    Buat koneksi baru ke PostgreSQL.
    Menggunakan RealDictCursor agar row dikembalikan sebagai dict,
    bukan tuple — lebih mudah diakses dengan nama kolom.
    """
    return psycopg2.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        dbname=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        cursor_factory=psycopg2.extras.RealDictCursor,
    )


@contextmanager
def db_cursor(commit: bool = False):
    """
    Context manager yang yield cursor, lalu otomatis:
    - commit jika commit=True dan tidak ada error
    - rollback jika ada exception
    - tutup koneksi setelah selesai

    Alasan pakai context manager:
    - Memastikan koneksi SELALU ditutup (tidak leak)
    - Rollback otomatis jika ada error di tengah transaksi

    Cara pakai:
        with db_cursor(commit=True) as cur:
            cur.execute("INSERT ...")
    """
    conn = get_connection()
    cur  = conn.cursor()
    try:
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def init_db():
    """
    Buat tabel dan seed default user jika belum ada.
    Dipanggil SEKALI saat app pertama kali dijalankan.

    Menggunakan IF NOT EXISTS sehingga aman dijalankan berkali-kali
    tanpa menghapus data yang sudah ada.
    """
    import bcrypt

    schema_sql = """
    -- Tabel users: hanya 1 akun untuk testing
    CREATE TABLE IF NOT EXISTS users (
        id          SERIAL PRIMARY KEY,
        username    VARCHAR(50)  UNIQUE NOT NULL,
        password    VARCHAR(255) NOT NULL,
        created_at  TIMESTAMP DEFAULT NOW()
    );

    -- Tabel recommendations: menyimpan hasil AI per user
    CREATE TABLE IF NOT EXISTS recommendations (
        id               SERIAL PRIMARY KEY,
        user_id          INTEGER REFERENCES users(id) ON DELETE CASCADE,
        mood             VARCHAR(100) NOT NULL,
        exercise         TEXT NOT NULL,
        activities       TEXT NOT NULL,
        ai_raw_response  TEXT,
        notes            VARCHAR(500),
        created_at       TIMESTAMP DEFAULT NOW(),
        updated_at       TIMESTAMP DEFAULT NOW()
    );

    -- Fungsi untuk auto-update kolom updated_at
    CREATE OR REPLACE FUNCTION update_updated_at_column()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = NOW();
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;

    -- Trigger: jalankan fungsi di atas sebelum setiap UPDATE
    DROP TRIGGER IF EXISTS trg_recommendations_updated_at ON recommendations;
    CREATE TRIGGER trg_recommendations_updated_at
        BEFORE UPDATE ON recommendations
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    """

    with db_cursor(commit=True) as cur:
        # Buat tabel dan trigger
        cur.execute(schema_sql)

        # Seed default user (hanya jika belum ada)
        hashed_password = bcrypt.hashpw(
            Config.DEFAULT_PASSWORD.encode(),
            bcrypt.gensalt()
        ).decode()

        cur.execute(
            """
            INSERT INTO users (username, password)
            VALUES (%s, %s)
            ON CONFLICT (username) DO NOTHING
            """,
            (Config.DEFAULT_USERNAME, hashed_password),
        )

    print(f"[DB] Tabel siap. User '{Config.DEFAULT_USERNAME}' tersedia.")
