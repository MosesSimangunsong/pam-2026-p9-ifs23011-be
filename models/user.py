from database import db_cursor


class UserModel:
    """
    Data access layer untuk tabel users.

    Alasan semua method static:
    - Tidak perlu instance — ini bukan ORM
    - Lebih sederhana untuk project skala ini
    - Cukup panggil UserModel.find_by_username("admin")
    """

    @staticmethod
    def find_by_username(username: str) -> dict | None:
        """
        Cari user berdasarkan username.
        Return dict dengan semua kolom (termasuk password hash),
        atau None jika tidak ditemukan.

        Dipakai oleh AuthService untuk verifikasi login.
        """
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT id, username, password, created_at
                FROM users
                WHERE username = %s
                """,
                (username,),
            )
            row = cur.fetchone()
        return dict(row) if row else None

    @staticmethod
    def find_by_id(user_id: int) -> dict | None:
        """
        Cari user berdasarkan ID.
        TIDAK mengambil kolom password — aman untuk dikirim ke client.

        Dipakai oleh endpoint GET /auth/me.
        """
        with db_cursor() as cur:
            cur.execute(
                """
                SELECT id, username, created_at
                FROM users
                WHERE id = %s
                """,
                (user_id,),
            )
            row = cur.fetchone()
        return dict(row) if row else None

    @staticmethod
    def to_public(user: dict) -> dict:
        """
        Hapus kolom sensitif sebelum dikirim ke client.
        Pastikan password TIDAK pernah keluar dari server.
        """
        return {
            "id":         user["id"],
            "username":   user["username"],
            "created_at": str(user["created_at"]),
        }
