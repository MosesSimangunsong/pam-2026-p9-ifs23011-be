"""
Test untuk _parse_response() tanpa perlu API key Gemini.
Jalankan: python3 test_gemini_parser.py
"""
import sys
import json

# ── Mock Config agar tidak perlu .env ─────────────────────────────────────────
import types
config_mock = types.ModuleType("config")
config_mock.Config = type("Config", (), {
    "GEMINI_API_KEY": "test-key",
    "GEMINI_MODEL":   "gemini-1.5-flash",
})
sys.modules["config"] = config_mock

# ── Mock google.generativeai ───────────────────────────────────────────────────
genai_mock = types.ModuleType("google.generativeai")
genai_mock.configure     = lambda **kwargs: None
genai_mock.GenerativeModel = lambda model: None
google_mock = types.ModuleType("google")
google_mock.generativeai = genai_mock
sys.modules["google"]                = google_mock
sys.modules["google.generativeai"]   = genai_mock

from services.gemini_service import GeminiService

# ── Helper ─────────────────────────────────────────────────────────────────────
passed = 0
failed = 0

def test(name, fn):
    global passed, failed
    try:
        fn()
        print(f"  PASS  {name}")
        passed += 1
    except Exception as e:
        print(f"  FAIL  {name}: {e}")
        failed += 1


# ── Test Cases ─────────────────────────────────────────────────────────────────

def test_valid_json():
    """Response JSON normal tanpa fence."""
    raw = json.dumps({
        "exercise":   ["Jalan kaki — menenangkan pikiran", "Yoga — relaksasi", "Renang — meditasi"],
        "activities": ["Journaling — ekspresikan perasaan", "Musik — mood booster", "Teman — cerita bersama"],
    })
    result = GeminiService._parse_response(raw, "sedih")
    assert len(result["exercise"])   == 3, "exercise harus 3 item"
    assert len(result["activities"]) == 3, "activities harus 3 item"
    assert result["raw"] == raw,           "raw harus tersimpan"


def test_json_with_markdown_fence():
    """Gemini sering membungkus JSON dengan ```json ... ```."""
    raw = """```json
{
  "exercise": ["Lari — endorfin naik", "Push-up — energi positif", "Sepeda — udara segar"],
  "activities": ["Meditasi — tenang", "Membaca — fokus", "Masak — produktif"]
}
```"""
    result = GeminiService._parse_response(raw, "stres")
    assert len(result["exercise"])   == 3
    assert len(result["activities"]) == 3


def test_json_more_than_3_items():
    """Jika Gemini beri lebih dari 3 item, ambil 3 pertama saja."""
    raw = json.dumps({
        "exercise":   ["A", "B", "C", "D", "E"],
        "activities": ["X", "Y", "Z", "W"],
    })
    result = GeminiService._parse_response(raw, "lelah")
    assert len(result["exercise"])   == 3, f"Dapat {len(result['exercise'])}, harusnya 3"
    assert len(result["activities"]) == 3, f"Dapat {len(result['activities'])}, harusnya 3"


def test_invalid_json_raises_error():
    """Teks biasa (bukan JSON) harus raise RuntimeError."""
    try:
        GeminiService._parse_response("ini bukan json sama sekali", "marah")
        assert False, "Harusnya raise RuntimeError"
    except RuntimeError as e:
        assert "JSON valid" in str(e), f"Pesan error tidak tepat: {e}"


def test_empty_exercise_raises_error():
    """exercise kosong harus raise RuntimeError."""
    raw = json.dumps({"exercise": [], "activities": ["A", "B", "C"]})
    try:
        GeminiService._parse_response(raw, "bosan")
        assert False, "Harusnya raise RuntimeError"
    except RuntimeError as e:
        assert "exercise" in str(e).lower()


def test_missing_activities_raises_error():
    """Tidak ada field activities harus raise RuntimeError."""
    raw = json.dumps({"exercise": ["A", "B", "C"]})
    try:
        GeminiService._parse_response(raw, "cemas")
        assert False, "Harusnya raise RuntimeError"
    except RuntimeError as e:
        assert "activities" in str(e).lower()


def test_prompt_contains_mood():
    """Prompt harus menyertakan mood yang dikirim user."""
    mood   = "sangat sedih dan putus asa"
    prompt = GeminiService._build_prompt(mood)
    assert mood in prompt, "Mood harus ada di dalam prompt"
    assert "JSON" in prompt,  "Prompt harus minta format JSON"
    assert "exercise" in prompt,   "Prompt harus menyebut 'exercise'"
    assert "activities" in prompt, "Prompt harus menyebut 'activities'"


# ── Run semua test ─────────────────────────────────────────────────────────────
print("\nMenjalankan test GeminiService._parse_response()...\n")
test("JSON valid tanpa fence",           test_valid_json)
test("JSON dengan markdown fence",       test_json_with_markdown_fence)
test("Lebih dari 3 item → ambil 3 saja", test_json_more_than_3_items)
test("Teks bukan JSON → RuntimeError",  test_invalid_json_raises_error)
test("exercise kosong → RuntimeError",  test_empty_exercise_raises_error)
test("activities hilang → RuntimeError", test_missing_activities_raises_error)
test("Prompt menyertakan mood",         test_prompt_contains_mood)

print(f"\nHasil: {passed} passed, {failed} failed")
if failed > 0:
    sys.exit(1)
