"""Recalculate summary counts from synthetic case-level results. No network or DB."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
assert len(rows) == len(set(r["id"] for r in rows)) == 16
for key, expected in (("ask", (7, 8)), ("agent", (16, 264))):
    results = []
    for row in rows:
        observation = row[key]
        requirements = Counter(row["requiredPhrases"])
        phrase_ok = all(observation["phraseCounts"].get(q, 0) >= n for q, n in requirements.items())
        source_ok = (all(v in observation["matchedRoutes"] for v in row["routes"])
                     if row["routes"] else observation["noSource"] and observation["provider"] == "LOCAL")
        results.append(phrase_ok and source_ok)
    actual = (sum(results), median(r[key]["wallMs"] for r in rows))
    assert actual == expected, (key, actual)
    print(key, actual[0], "of", len(rows), "median", actual[1], "ms")
