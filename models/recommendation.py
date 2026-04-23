import json
from database import db_cursor


class RecommendationModel:
    """
    Data access layer untuk tabel recommendations.

    Alasan exercise & activities disimpan sebagai JSON string (TEXT):
    - Tidak perlu tabel relasi terpisah (lebih sederhana)
    - Data tidak pernah di-query per item individual
    - Cukup untuk skala project ini
    - _parse() menangani konversi JSON string → Python list secara otomatis
    """

    @staticmethod
    def create(
        user_id: int,
        mood: str,
        exercise: list,
        activities: list,
        ai_raw_response: str,
    ) -> dict:
        """
        Simpan rekomendasi baru ke database.
        Return dict row yang baru dibuat (RETURNING *).

        Alasan pakai RETURNING *:
        - Dapat data lengkap (termasuk id, created_at) dalam 1 query
        - Tidak perlu query SELECT terpisah setelah INSERT
        """
        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO recommendations
                    (user_id, mood, exercise, activities, ai_raw_response)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    user_id,
                    mood,
                    json.dumps(exercise,   ensure_ascii=False),
                    json.dumps(activities, ensure_ascii=False),
                    ai_raw_response,
                ),
            )
            row = cur.fetchone()
        return RecommendationModel._parse(row)

    @staticmethod
    def find_by_user(user_id: int, page: int, per_page: int) -> tuple:
        """
        Ambil history rekomendasi milik user, diurutkan terbaru dulu.
        Return (list_of_items, total_count).

        total_count dipakai Flutter untuk menghitung has_more.
        Alasan pakai 2 query terpisah (COUNT + SELECT):
        - COUNT(*) cepat di PostgreSQL dengan index
        - Lebih jelas dan mudah dibaca dari subquery
        """
        offset = (page - 1) * per_page

        with db_cursor() as cur:
            # Query 1: hitung total
            cur.execute(
                "SELECT COUNT(*) AS total FROM recommendations WHERE user_id = %s",
                (user_id,),
            )
            total = cur.fetchone()["total"]

            # Query 2: ambil data dengan pagination
            cur.execute(
                """
                SELECT *
                FROM   recommendations
                WHERE  user_id = %s
                ORDER  BY created_at DESC
                LIMIT  %s OFFSET %s
                """,
                (user_id, per_page, offset),
            )
            rows = [RecommendationModel._parse(r) for r in cur.fetchall()]

        return rows, total

    @staticmethod
    def find_by_id(rec_id: int, user_id: int) -> dict | None:
        """
        Ambil 1 rekomendasi berdasarkan id DAN user_id.

        Alasan filter user_id juga:
        - Mencegah user A mengakses data user B (IDOR vulnerability)
        - Jika rec_id ada tapi bukan milik user ini → return None → 404
        """
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT * FROM recommendations
                WHERE id = %s AND user_id = %s
                """,
                (rec_id, user_id),
            )
            row = cur.fetchone()
        return RecommendationModel._parse(row) if row else None

    @staticmethod
    def update_notes(rec_id: int, user_id: int, notes: str) -> dict | None:
        """
        Update field notes saja.

        Alasan hanya notes yang bisa diedit:
        - exercise & activities adalah hasil AI → mengubahnya akan
          membuat data tidak konsisten dengan mood yang di-input
        - notes adalah ruang personal user untuk refleksi

        updated_at otomatis diperbarui oleh trigger PostgreSQL.
        """
        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                UPDATE recommendations
                SET    notes = %s
                WHERE  id = %s AND user_id = %s
                RETURNING *
                """,
                (notes, rec_id, user_id),
            )
            row = cur.fetchone()
        return RecommendationModel._parse(row) if row else None

    @staticmethod
    def delete(rec_id: int, user_id: int) -> bool:
        """
        Hapus rekomendasi berdasarkan id dan user_id.
        Return True jika berhasil dihapus, False jika tidak ditemukan.
        """
        with db_cursor(commit=True) as cur:
            cur.execute(
                """
                DELETE FROM recommendations
                WHERE id = %s AND user_id = %s
                RETURNING id
                """,
                (rec_id, user_id),
            )
            deleted = cur.fetchone()
        return deleted is not None

    # ── Private helper ────────────────────────────────────────────────────────

    @staticmethod
    def _parse(row) -> dict | None:
        """
        Konversi row PostgreSQL → Python dict.

        Yang perlu dikonversi:
        - exercise   : JSON string → Python list
        - activities : JSON string → Python list
        - created_at : datetime object → string (agar JSON serializable)
        - updated_at : datetime object → string
        """
        if row is None:
            return None

        d = dict(row)

        # Deserialise JSON string → list
        if isinstance(d.get("exercise"), str):
            d["exercise"] = json.loads(d["exercise"])

        if isinstance(d.get("activities"), str):
            d["activities"] = json.loads(d["activities"])

        # Konversi datetime → string ISO format
        if d.get("created_at"):
            d["created_at"] = str(d["created_at"])

        if d.get("updated_at"):
            d["updated_at"] = str(d["updated_at"])

        return d
