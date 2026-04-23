from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from config import Config
from models.user import UserModel


class AuthService:
    """
    Business logic untuk autentikasi.

    Dipisah dari route agar:
    - Route hanya handle HTTP (request/response)
    - AuthService hanya handle logic (verify password, issue token)
    - Lebih mudah di-test dan di-maintain
    """

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verifikasi password plaintext dengan bcrypt hash.

        Alasan pakai bcrypt:
        - Secara otomatis menyimpan salt di dalam hash
        - Sengaja lambat (cost factor) untuk mencegah brute force
        - Tidak bisa di-reverse (one-way hash)
        """
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )

    @staticmethod
    def issue_token(user_id: int, username: str) -> str:
        """
        Generate JWT token yang berisi:
        - user_id: untuk identifikasi user di setiap request
        - username: untuk display tanpa query DB lagi
        - exp: waktu kadaluarsa (default 24 jam)
        - iat: waktu token dibuat

        Alasan pakai HS256 (HMAC-SHA256):
        - Cukup untuk project ini (1 server, 1 secret key)
        - Lebih sederhana dari RS256 yang butuh key pair
        """
        now = datetime.now(tz=timezone.utc)
        payload = {
            "user_id":  user_id,
            "username": username,
            "exp":      now + timedelta(hours=Config.JWT_EXPIRY_HOURS),
            "iat":      now,
        }
        return jwt.encode(
            payload,
            Config.JWT_SECRET_KEY,
            algorithm=Config.JWT_ALGORITHM,
        )

    @staticmethod
    def login(username: str, password: str) -> dict:
        """
        Validasi credentials dan kembalikan token + user.

        Flow:
        1. Validasi input tidak kosong
        2. Cari user di DB
        3. Verifikasi password dengan bcrypt
        4. Issue JWT token
        5. Return token + data user (tanpa password)

        Raise ValueError dengan pesan yang jelas jika gagal.
        Route akan catch ValueError dan return 401.

        PENTING: Pesan error sengaja dibuat sama ("Username atau password salah")
        untuk kedua kasus (user tidak ada & password salah) — ini best practice
        security agar attacker tidak tahu mana yang benar.
        """
        if not username or not password:
            raise ValueError("Username dan password wajib diisi.")

        user = UserModel.find_by_username(username)
        if not user:
            raise ValueError("Username atau password salah.")

        if not AuthService.verify_password(password, user["password"]):
            raise ValueError("Username atau password salah.")

        token = AuthService.issue_token(user["id"], user["username"])

        return {
            "token": token,
            "user":  UserModel.to_public(user),
        }
