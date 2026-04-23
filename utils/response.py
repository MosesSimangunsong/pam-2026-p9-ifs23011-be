from flask import jsonify


def success(data=None, message: str = "Success", status: int = 200):
    """
    Standar response sukses.
    Semua endpoint sukses mengembalikan format ini agar konsisten.

    Contoh:
        return success({"id": 1}, "Data berhasil dibuat", 201)
    """
    payload = {"success": True, "message": message}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status


def error(message: str = "Terjadi kesalahan", status: int = 400, details=None):
    """
    Standar response error.
    details bisa diisi info tambahan (misal: field yang salah).

    Contoh:
        return error("Username tidak ditemukan.", 404)
    """
    payload = {"success": False, "message": message}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status


def paginated(items, total: int, page: int, per_page: int):
    """
    Response untuk data paginated (list dengan halaman).
    has_more = True berarti masih ada data di halaman berikutnya.

    Contoh:
        return paginated(items, 50, 1, 10)
        # → has_more: True (10 * 1 = 10 < 50)
    """
    return jsonify({
        "success":  True,
        "data":     items,
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "has_more": (page * per_page) < total,
    }), 200
