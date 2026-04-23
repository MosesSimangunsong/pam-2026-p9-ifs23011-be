from functools import wraps
from flask import request, g
import jwt
from config import Config
from utils.response import error


def jwt_required(f):
    """
    Decorator untuk melindungi endpoint yang butuh autentikasi.

    Cara kerja:
    1. Ambil header Authorization: Bearer <token>
    2. Decode dan validasi token JWT
    3. Simpan payload ke g.user = {"user_id": ..., "username": ...}
    4. Jika token tidak valid → return 401

    Alasan pakai g (Flask global context):
    - g hanya hidup selama 1 request
    - Aman untuk menyimpan data user per-request
    - Tidak perlu pass user_id ke setiap function

    Cara pakai:
        @app.get("/protected")
        @jwt_required
        def protected():
            return success({"user": g.user["username"]})
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return error("Token tidak ditemukan. Silakan login.", 401)

        token = auth_header.split(" ", 1)[1]

        try:
            payload = jwt.decode(
                token,
                Config.JWT_SECRET_KEY,
                algorithms=[Config.JWT_ALGORITHM],
            )
            g.user = payload  # {"user_id": 1, "username": "admin", "exp": ...}

        except jwt.ExpiredSignatureError:
            return error("Token sudah kadaluarsa. Silakan login ulang.", 401)
        except jwt.InvalidTokenError:
            return error("Token tidak valid.", 401)

        return f(*args, **kwargs)
    return wrapper
