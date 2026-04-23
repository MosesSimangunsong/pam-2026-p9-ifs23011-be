from flask import Blueprint, request, g
from services.auth_service import AuthService
from models.user import UserModel
from utils.decorators import jwt_required
from utils.response import success, error

# Blueprint untuk semua endpoint auth.
# url_prefix="/auth" artinya semua route di sini diawali /auth
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.post("/login")
def login():
    """
    POST /auth/login
    Body : { "username": "admin", "password": "admin123" }

    Response sukses (200):
    {
        "success": true,
        "message": "Login berhasil.",
        "data": {
            "token": "eyJhbGci...",
            "user":  { "id": 1, "username": "admin", "created_at": "..." }
        }
    }

    Response gagal (401):
    { "success": false, "message": "Username atau password salah." }
    """
    body = request.get_json(silent=True) or {}

    username = (body.get("username") or "").strip()
    password = (body.get("password") or "").strip()

    if not username or not password:
        return error("Username dan password wajib diisi.", 400)

    try:
        result = AuthService.login(username, password)
        return success(result, "Login berhasil.")

    except ValueError as e:
        # ValueError dari AuthService = credentials salah
        return error(str(e), 401)

    except Exception as e:
        # Exception lain = server error (misal DB tidak konek)
        print(f"[LOGIN ERROR] {e}")
        return error("Terjadi kesalahan server.", 500)


@auth_bp.get("/me")
@jwt_required
def me():
    """
    GET /auth/me
    Header: Authorization: Bearer <token>

    Mengembalikan profil user yang sedang login.
    g.user sudah diisi oleh @jwt_required decorator.

    Response (200):
    {
        "success": true,
        "data": { "id": 1, "username": "admin", "created_at": "..." }
    }

    Kegunaan endpoint ini di Flutter:
    - Verifikasi token saat app startup
    - Jika token masih valid → langsung ke HomeScreen
    - Jika token invalid/expired → ke LoginScreen
    """
    user = UserModel.find_by_id(g.user["user_id"])
    if not user:
        return error("User tidak ditemukan.", 404)

    return success(UserModel.to_public(user))
