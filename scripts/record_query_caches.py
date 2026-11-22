"""Einmalig für ältere Abfrage-Zwischenspeicher des Pilots: Begleitdatei nachträglich schreiben.

Seit D-063 schreibt der Pilot die Begleitdatei beim Abruf. Ältere Zwischenspeicher (Wikidata,
GLEIF-API) hatten keine. Dieses Skript hält ihre Prüfsumme jetzt fest und kennzeichnet sie als
«nachträglich» (``recorded = after_fetch``): Das belegt nur, dass die Datei ab heute
unverändert bleibt, nicht, dass sie dem damaligen Abruf entspricht. Dateien mit Begleitdatei
bleiben unberührt. Kein Netz.

    python scripts/record_query_caches.py <ordner> [<ordner> …]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from transparenz.services.mapping_reference import SEARCH_CACHE_FILE  # noqa: E402
from transparenz.services.provenance import (  # noqa: E402
    QUERY_SOURCES,
    RECORDED_LATER,
    has_sidecar,
    write_query_sidecar,
)

PATTERNS: tuple[tuple[str, str, str], ...] = (
    ("*_wikidata_isin.json", "wikidata", "Wikidata (ISIN)"),
    ("*_wikidata_profile.json", "wikidata", "Wikidata (Branche, Register)"),
    ("*_gleif.json", "gleif_api", "GLEIF (Rechtsnamen)"),
    (SEARCH_CACHE_FILE, "gleif_api", "GLEIF-Namens- und Registersuche, fondsübergreifend"),
)


def _retrieved(data: Any) -> str | None:
    """Abrufzeit aus der Datei: ``fetched_at`` oben, sonst die späteste je Suchtext."""
    if not isinstance(data, dict):
        return None
    if data.get("fetched_at"):
        return str(data["fetched_at"])
    stamps = [v.get("fetched_at") for v in data.values() if isinstance(v, dict)]
    stamps = [s for s in stamps if s]
    return max(stamps) if stamps else None


def record_folder(folder: Path, today: str) -> list[Path]:
    written = []
    for pattern, source_key, query in PATTERNS:
        for path in sorted(folder.glob(pattern)):
            if has_sidecar(path):
                continue
            licence, terms = QUERY_SOURCES[source_key]
            retrieved = _retrieved(json.loads(path.read_text("utf-8")))
            write_query_sidecar(path, source_key, licence, terms, retrieved, query,
                                recorded=RECORDED_LATER, recorded_on=today)
            written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", type=Path, nargs="+")
    args = parser.parse_args(argv)
    today = date.today().isoformat()
    for folder in args.folders:
        written = record_folder(folder, today)
        print(f"{folder}: {len(written)} Begleitdateien nachträglich geschrieben")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
