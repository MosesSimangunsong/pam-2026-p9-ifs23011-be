import os
from flask import Flask, jsonify
from flask_cors import CORS

from database import init_db
from config import Config

def create_app() -> Flask:
    """
    Flask Application Factory.
    Semua blueprint sudah diregister di sini.
    """
    app = Flask(__name__)

    # Izinkan semua origin agar Flutter (emulator/device/web) bisa akses
    CORS(app, resources={r"/*": {"origins": "*"}})

    # ── Register Blueprints ───────────────────────────────────────────────────
    from routes.auth            import auth_bp
    from routes.recommendations import rec_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(rec_bp)

    # ── Health check ──────────────────────────────────────────────────────────
    @app.get("/")
    def health():
        return jsonify({
            "status":   "ok",
            "message":  "Mood AI Backend berjalan 🚀",
            "version":  "1.0.0",
            "endpoints": {
                "auth": [
                    "POST /auth/login",
                    "GET  /auth/me",
                ],
                "recommendations": [
                    "POST   /recommendations/generate",
                    "GET    /recommendations",
                    "GET    /recommendations/<id>",
                    "PUT    /recommendations/<id>",
                    "DELETE /recommendations/<id>",
                ],
            },
        })

    # ── Global error handlers ─────────────────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({
            "success": False,
            "message": "Endpoint tidak ditemukan.",
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({
            "success": False,
            "message": "Method tidak diizinkan.",
        }), 405

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({
            "success": False,
            "message": "Terjadi kesalahan server.",
        }), 500

    return app


if __name__ == "__main__":
    print("[APP] Menginisialisasi database...")
    init_db()

    app   = create_app()
    port  = Config.PORT 
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"

    print(f"[APP] Server berjalan di http://0.0.0.0:{port}")
    print(f"[APP] Endpoint tersedia:")
    print(f"      GET    /                           → health check")
    print(f"      POST   /auth/login                 → login")
    print(f"      GET    /auth/me                    → cek token")
    print(f"      POST   /recommendations/generate   → generate AI")
    print(f"      GET    /recommendations            → history")
    print(f"      GET    /recommendations/<id>       → detail")
    print(f"      PUT    /recommendations/<id>       → edit catatan")
    print(f"      DELETE /recommendations/<id>       → hapus")

    app.run(host="0.0.0.0", port=port, debug=debug)
