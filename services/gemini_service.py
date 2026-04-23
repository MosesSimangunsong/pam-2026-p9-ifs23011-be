import json
import re
import google.generativeai as genai
from config import Config


class GeminiService:
    """
    Service untuk komunikasi dengan Google Gemini API.

    Alasan dipisah jadi service tersendiri:
    - Route tidak perlu tahu detail Gemini API
    - Prompt engineering terpusat di satu tempat
    - Mudah diganti dengan AI lain jika diperlukan
    - Bisa di-test secara independen

    Alasan pakai lazy init (_model = None):
    - genai.configure() hanya perlu dipanggil sekali
    - Model tidak dibuat sampai pertama kali dipakai
    - Hemat resource jika ada request lain yang tidak butuh AI
    """

    _model = None

    @classmethod
    def _get_model(cls):
        """
        Inisialisasi model Gemini (lazy — hanya sekali).
        Setelah pertama kali dibuat, instance disimpan di _model.
        """
        if cls._model is None:
            if not Config.GEMINI_API_KEY:
                raise RuntimeError(
                    "GEMINI_API_KEY belum diisi di file .env. "
                    "Dapatkan API key di: https://makersuite.google.com/app/apikey"
                )
            genai.configure(api_key=Config.GEMINI_API_KEY)
            cls._model = genai.GenerativeModel(Config.GEMINI_MODEL)
        return cls._model

    @classmethod
    def generate_recommendation(cls, mood: str) -> dict:
        """
        Generate rekomendasi olahraga + kegiatan berdasarkan mood.

        Args:
            mood: Suasana hati user (contoh: "sedih dan tidak semangat")

        Returns:
            {
                "exercise":   ["item1", "item2", "item3"],
                "activities": ["item1", "item2", "item3"],
                "raw":        "<raw text dari Gemini>"
            }

        Raises:
            RuntimeError: jika API key tidak ada, Gemini error,
                          atau response tidak bisa di-parse

        Alasan minta JSON langsung dari Gemini:
        - Menghindari parsing teks bebas yang tidak pasti
        - Lebih reliable dan mudah di-handle di Flutter
        - Gemini 1.5 Flash cukup konsisten mengikuti format JSON
        """
        prompt = cls._build_prompt(mood)

        try:
            model    = cls._get_model()
            response = model.generate_content(prompt)
            raw_text = response.text.strip()

        except RuntimeError:
            raise

        except Exception as e:
            raise RuntimeError(f"Gagal memanggil Gemini API: {e}") from e

        # Parse response JSON
        return cls._parse_response(raw_text, mood)

    @classmethod
    def _build_prompt(cls, mood: str) -> str:
        """
        Bangun prompt yang jelas dan memaksa Gemini return JSON murni.

        Teknik prompt engineering yang dipakai:
        1. Beri peran ("Kamu adalah asisten...") agar Gemini lebih fokus
        2. Sertakan mood di dalam tanda kutip agar tidak ambigu
        3. Contoh format JSON yang eksplisit
        4. Larangan tegas: "tanpa teks lain, tanpa markdown"
        5. Kriteria kualitas di akhir agar output relevan
        """
        return f"""Kamu adalah asisten kesehatan mental dan kebugaran yang empatik dan supportif.

Pengguna sedang merasakan suasana hati: "{mood}"

Tugasmu: berikan 3 rekomendasi olahraga DAN 3 rekomendasi kegiatan positif yang SPESIFIK dan RELEVAN dengan suasana hati tersebut.

PENTING: Jawab HANYA dalam format JSON berikut, tanpa teks lain, tanpa markdown, tanpa penjelasan di luar JSON:

{{
  "exercise": [
    "Nama olahraga — alasan singkat mengapa cocok untuk mood ini (1 kalimat)",
    "Nama olahraga — alasan singkat mengapa cocok untuk mood ini (1 kalimat)",
    "Nama olahraga — alasan singkat mengapa cocok untuk mood ini (1 kalimat)"
  ],
  "activities": [
    "Nama kegiatan — alasan singkat mengapa cocok untuk mood ini (1 kalimat)",
    "Nama kegiatan — alasan singkat mengapa cocok untuk mood ini (1 kalimat)",
    "Nama kegiatan — alasan singkat mengapa cocok untuk mood ini (1 kalimat)"
  ]
}}

Kriteria rekomendasi yang baik:
- Realistis dan bisa dilakukan sehari-hari
- Relevan langsung dengan suasana hati "{mood}"
- Positif, membangun, dan tidak menghakimi
- Setiap item maksimal 2 kalimat pendek"""

    @classmethod
    def _parse_response(cls, raw_text: str, mood: str) -> dict:
        """
        Parse raw text dari Gemini menjadi dict terstruktur.

        Alasan perlu cleaning sebelum json.loads():
        - Gemini kadang membungkus JSON dengan ```json ... ```
        - Kadang ada spasi/newline ekstra di awal/akhir
        - Cleaning dengan regex lebih robust dari split sederhana

        Jika parsing gagal, raise RuntimeError dengan info yang cukup
        untuk debugging (raw_text snippet + pesan error).
        """
        # Bersihkan markdown fence jika ada (```json ... ``` atau ``` ... ```)
        cleaned = re.sub(r"```(?:json)?", "", raw_text).strip()
        cleaned = cleaned.replace("```", "").strip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise RuntimeError(
                f"Response Gemini bukan JSON valid. "
                f"Error: {e}. "
                f"Raw (50 char pertama): '{raw_text[:50]}'"
            ) from e

        # Validasi struktur
        exercise   = parsed.get("exercise",   [])
        activities = parsed.get("activities", [])

        if not isinstance(exercise, list) or len(exercise) == 0:
            raise RuntimeError(
                f"Field 'exercise' kosong atau bukan list. "
                f"Parsed: {parsed}"
            )

        if not isinstance(activities, list) or len(activities) == 0:
            raise RuntimeError(
                f"Field 'activities' kosong atau bukan list. "
                f"Parsed: {parsed}"
            )

        return {
            # Ambil maks 3 item, pastikan semua string
            "exercise":   [str(item) for item in exercise[:3]],
            "activities": [str(item) for item in activities[:3]],
            # Simpan raw text untuk debugging — tidak dikirim ke Flutter
            "raw":        raw_text,
        }
