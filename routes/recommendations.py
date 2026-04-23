from flask import Blueprint, request, g
from models.recommendation import RecommendationModel
from services.gemini_service import GeminiService
from utils.decorators import jwt_required
from utils.response import success, error, paginated
from config import Config

# Semua endpoint diawali /recommendations
rec_bp = Blueprint("recommendations", __name__, url_prefix="/recommendations")


# ── 1. GENERATE ───────────────────────────────────────────────────────────────

@rec_bp.post("/generate")
@jwt_required
def generate():
    """
    POST /recommendations/generate
    Header : Authorization: Bearer <token>
    Body   : { "mood": "sedih dan tidak bersemangat" }

    Flow:
    1. Validasi input mood
    2. Panggil GeminiService → dapat exercise + activities
    3. Simpan ke database
    4. Return data lengkap ke Flutter

    Alasan generate + simpan dalam 1 endpoint:
    - Flutter tidak perlu 2 request (generate lalu save)
    - Jika DB gagal, user tahu langsung
    - Atomic: tidak ada data AI yang tidak tersimpan

    Response 201:
    {
        "success": true,
        "data": {
            "id": 1, "mood": "...", "exercise": [...],
            "activities": [...], "notes": null, ...
        }
    }
    """
    body = request.get_json(silent=True) or {}
    mood = (body.get("mood") or "").strip()

    # Validasi input
    if not mood:
        return error("Field 'mood' wajib diisi.", 400)

    if len(mood) > 100:
        return error("Mood maksimal 100 karakter.", 400)

    # Panggil Gemini AI
    try:
        ai_result = GeminiService.generate_recommendation(mood)
    except RuntimeError as e:
        # 502 = Backend kita dapat error dari upstream (Gemini)
        print(f"[GEMINI ERROR] {e}")
        return error(str(e), 502)

    # Simpan ke database
    try:
        rec = RecommendationModel.create(
            user_id         = g.user["user_id"],
            mood            = mood,
            exercise        = ai_result["exercise"],
            activities      = ai_result["activities"],
            ai_raw_response = ai_result["raw"],
        )
    except Exception as e:
        print(f"[DB ERROR] create recommendation: {e}")
        return error("Gagal menyimpan rekomendasi. Coba lagi.", 500)

    return success(rec, "Rekomendasi berhasil dibuat.", 201)


# ── 2. LIST (HISTORY) ─────────────────────────────────────────────────────────

@rec_bp.get("")
@jwt_required
def list_recommendations():
    """
    GET /recommendations?page=1&per_page=10
    Header: Authorization: Bearer <token>

    Mengembalikan history rekomendasi milik user yang login,
    diurutkan dari yang terbaru.

    Response 200:
    {
        "success": true,
        "data": [...],
        "total": 25,
        "page": 1,
        "per_page": 10,
        "has_more": true
    }
    """
    try:
        page     = max(1, int(request.args.get("page", 1)))
        per_page = min(
            max(1, int(request.args.get("per_page", Config.DEFAULT_PER_PAGE))),
            Config.MAX_PER_PAGE,
        )
    except (ValueError, TypeError):
        return error("Parameter pagination tidak valid.", 400)

    items, total = RecommendationModel.find_by_user(
        g.user["user_id"], page, per_page
    )
    return paginated(items, total, page, per_page)


# ── 3. DETAIL ─────────────────────────────────────────────────────────────────

@rec_bp.get("/<int:rec_id>")
@jwt_required
def get_recommendation(rec_id: int):
    """
    GET /recommendations/<id>
    Header: Authorization: Bearer <token>

    Mengambil 1 rekomendasi berdasarkan ID.
    Hanya bisa mengakses milik sendiri (404 jika bukan miliknya).
    """
    rec = RecommendationModel.find_by_id(rec_id, g.user["user_id"])
    if not rec:
        return error("Rekomendasi tidak ditemukan.", 404)

    return success(rec)


# ── 4. UPDATE NOTES ───────────────────────────────────────────────────────────

@rec_bp.put("/<int:rec_id>")
@jwt_required
def update_recommendation(rec_id: int):
    """
    PUT /recommendations/<id>
    Header : Authorization: Bearer <token>
    Body   : { "notes": "catatan saya..." }

    Hanya field 'notes' yang bisa diubah user.
    exercise & activities tidak bisa diubah (hasil AI, immutable).

    Response 200:
    { "success": true, "data": { ...rec dengan notes terbaru... } }
    """
    body  = request.get_json(silent=True) or {}
    notes = (body.get("notes") or "").strip()

    if len(notes) > 500:
        return error("Catatan maksimal 500 karakter.", 400)

    rec = RecommendationModel.update_notes(rec_id, g.user["user_id"], notes)
    if not rec:
        return error("Rekomendasi tidak ditemukan.", 404)

    return success(rec, "Catatan berhasil diperbarui.")


# ── 5. DELETE ─────────────────────────────────────────────────────────────────

@rec_bp.delete("/<int:rec_id>")
@jwt_required
def delete_recommendation(rec_id: int):
    """
    DELETE /recommendations/<id>
    Header: Authorization: Bearer <token>

    Hapus rekomendasi secara permanen.
    Hanya bisa menghapus milik sendiri.

    Response 200:
    { "success": true, "message": "Rekomendasi berhasil dihapus." }
    """
    deleted = RecommendationModel.delete(rec_id, g.user["user_id"])
    if not deleted:
        return error("Rekomendasi tidak ditemukan.", 404)

    return success(None, "Rekomendasi berhasil dihapus.")
