"""
Test untuk RecommendationModel._parse() dan validasi logic routes.
Jalankan: python3 test_recommendation_model.py
"""
import sys
import json
import types
from datetime import datetime

# ── Mock database agar tidak perlu PostgreSQL ──────────────────────────────────
db_mock = types.ModuleType("database")

class FakeCursor:
    def __init__(self, rows=None, returning=None):
        self._rows     = rows or []
        self._returning = returning
        self.rowcount  = len(rows) if rows else 0
    def execute(self, *a, **k): pass
    def fetchone(self):  return self._returning
    def fetchall(self):  return self._rows

from contextlib import contextmanager
@contextmanager
def fake_db_cursor(commit=False):
    yield FakeCursor()

db_mock.db_cursor = fake_db_cursor
sys.modules["database"] = db_mock

# ── Mock config ────────────────────────────────────────────────────────────────
config_mock = types.ModuleType("config")
config_mock.Config = type("Config", (), {
    "DEFAULT_PER_PAGE": 10,
    "MAX_PER_PAGE": 50,
})
sys.modules["config"] = config_mock

sys.path.insert(0, ".")
from models.recommendation import RecommendationModel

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


# ── Test _parse() ──────────────────────────────────────────────────────────────

def test_parse_none():
    """_parse(None) harus return None."""
    assert RecommendationModel._parse(None) is None


def test_parse_json_strings():
    """exercise dan activities sebagai JSON string harus di-deserialise."""
    row = {
        "id": 1, "user_id": 1, "mood": "sedih",
        "exercise":   json.dumps(["Yoga", "Jalan kaki", "Renang"]),
        "activities": json.dumps(["Journaling", "Musik", "Teman"]),
        "ai_raw_response": "raw", "notes": None,
        "created_at": datetime(2026, 1, 1, 10, 0, 0),
        "updated_at": datetime(2026, 1, 1, 10, 0, 0),
    }
    result = RecommendationModel._parse(row)
    assert isinstance(result["exercise"],   list), "exercise harus list"
    assert isinstance(result["activities"], list), "activities harus list"
    assert len(result["exercise"])   == 3
    assert len(result["activities"]) == 3
    assert result["exercise"][0] == "Yoga"


def test_parse_datetime_to_string():
    """created_at dan updated_at (datetime) harus dikonversi ke string."""
    row = {
        "id": 2, "user_id": 1, "mood": "stres",
        "exercise":   json.dumps(["A", "B", "C"]),
        "activities": json.dumps(["X", "Y", "Z"]),
        "ai_raw_response": "", "notes": "catatan saya",
        "created_at": datetime(2026, 4, 22, 9, 30, 0),
        "updated_at": datetime(2026, 4, 22, 9, 30, 0),
    }
    result = RecommendationModel._parse(row)
    assert isinstance(result["created_at"], str), "created_at harus string"
    assert isinstance(result["updated_at"], str), "updated_at harus string"
    assert "2026" in result["created_at"]


def test_parse_already_list():
    """Jika exercise sudah list (bukan string), tidak di-parse ulang."""
    row = {
        "id": 3, "user_id": 1, "mood": "lelah",
        "exercise":   ["A", "B", "C"],  # sudah list
        "activities": ["X", "Y", "Z"],  # sudah list
        "ai_raw_response": "", "notes": None,
        "created_at": "2026-01-01",
        "updated_at": "2026-01-01",
    }
    result = RecommendationModel._parse(row)
    assert isinstance(result["exercise"],   list)
    assert isinstance(result["activities"], list)


def test_parse_notes_preserved():
    """Field notes harus tersimpan apa adanya (termasuk None)."""
    row_none = {
        "id": 4, "user_id": 1, "mood": "bosan",
        "exercise": "[]", "activities": "[]",
        "ai_raw_response": "", "notes": None,
        "created_at": "2026-01-01", "updated_at": "2026-01-01",
    }
    row_text = {**row_none, "id": 5, "notes": "Ini catatan saya"}

    assert RecommendationModel._parse(row_none)["notes"] is None
    assert RecommendationModel._parse(row_text)["notes"] == "Ini catatan saya"


# ── Run ────────────────────────────────────────────────────────────────────────
print("\nMenjalankan test RecommendationModel...\n")
test("_parse(None) → None",                     test_parse_none)
test("JSON string → Python list",               test_parse_json_strings)
test("datetime → string",                       test_parse_datetime_to_string)
test("list yang sudah list tidak diparse ulang", test_parse_already_list)
test("field notes tersimpan (None dan string)",  test_parse_notes_preserved)

print(f"\nHasil: {passed} passed, {failed} failed")
if failed > 0:
    sys.exit(1)
