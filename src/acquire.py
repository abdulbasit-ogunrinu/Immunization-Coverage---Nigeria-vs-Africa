"""Step 1 - data acquisition.

Downloads and caches every raw input used in the analysis:

* WHO/UNICEF WUENIC estimates (DTP1, DTP3, MCV1) for the WHO African Region,
  2000-2025, via the WHO Global Health Observatory OData API.
* Nigeria DHS survey metadata and vaccination indicators (national, regional,
  wealth, residence and education breakdowns) via The DHS Program API.
* Nigeria ADM1 boundaries from geoBoundaries (gbOpen).

Every download is written verbatim to data/raw and recorded in a manifest with
its URL, retrieval time, row count and SHA-256 hash so results can be audited.

Usage
-----
    python -m src.acquire            # download anything missing
    python -m src.acquire --force    # re-download everything
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

from . import config as C

GHO_BASE = "https://ghoapi.azureedge.net/api"
DHS_BASE = "https://api.dhsprogram.com/rest/dhs"
GEOBOUNDARIES_API = "https://www.geoboundaries.org/api/current/gbOpen/NGA/ADM1/"

MANIFEST_PATH = C.RAW / "manifest.json"
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "immunization-analysis/1.0 (research project)"})


def _get(url: str, params: dict | None = None, retries: int = 4,
         timeout: int = 120) -> requests.Response:
    """GET with exponential back-off; raises after the final attempt."""
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = SESSION.get(url, params=params, timeout=timeout)
            resp.raise_for_status()
            return resp
        except Exception as err:  # noqa: BLE001 - retry any transport/HTTP error
            last_err = err
            wait = 2 ** attempt
            print(f"    retry {attempt + 1}/{retries} in {wait}s ({err})")
            time.sleep(wait)
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def _save_json(path: Path, payload, url: str, source: str, dataset: str,
               n_rows: int | None = None) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=1)
    # Hash and count the bytes actually written. Using write_text() here would
    # translate LF to CRLF on Windows while the manifest recorded the LF bytes,
    # making every hash unverifiable on that platform.
    data = (text + "\n").encode("utf-8")
    path.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    entry = {
        "source": source,
        "dataset": dataset,
        "url": url,
        "path": path.relative_to(C.ROOT).as_posix(),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_rows": n_rows,
        "sha256": digest,
        "bytes": len(data),
    }
    print(f"  saved {path.relative_to(C.ROOT)}  rows={n_rows}  {entry['bytes']:,} bytes")
    return entry


def fetch_who(force: bool = False) -> list[dict]:
    """WUENIC series for every WHO African Region country, 2000-2025."""
    entries = []
    for key in ("dtp1", "dtp3", "mcv1"):
        code = C.INDICATORS[key]["who_code"]
        out = C.RAW / "who" / f"{code}.json"
        if out.exists() and not force:
            print(f"  cached who/{code}.json")
            continue

        flt = (
            f"ParentLocationCode eq 'AFR' and TimeDim ge {C.START_YEAR} "
            f"and TimeDim le {C.END_YEAR}"
        )
        url = f"{GHO_BASE}/{code}?$filter={quote(flt)}"
        resp = _get(url)
        payload = resp.json()
        rows = payload.get("value", [])
        entries.append(
            _save_json(out, payload, url, "WHO Global Health Observatory",
                       f"WUENIC {code}", len(rows))
        )
    return entries


def fetch_dhs_surveys(force: bool = False) -> list[dict]:
    out = C.RAW / "dhs" / "ng_surveys.json"
    if out.exists() and not force:
        print("  cached dhs/ng_surveys.json")
        return []

    url = f"{DHS_BASE}/surveys"
    params = {
        "f": "json",
        "countryIds": "NG",
        "returnFields": (
            "SurveyId,SurveyYear,SurveyYearLabel,SurveyType,FieldworkStart,"
            "FieldworkEnd,NumberOfWomen,NumberOfMen"
        ),
    }
    resp = _get(url, params=params)
    payload = resp.json()
    rows = payload.get("Data", [])
    return [_save_json(out, payload, resp.url, "The DHS Program",
                       "Nigeria survey list", len(rows))]


def fetch_dhs_primary(force: bool = False) -> list[dict]:
    """All breakdowns (state, wealth, residence, education...) for NDHS 2023-24."""
    entries = []
    for key in ("dtp1", "dtp3", "mcv1", "basic", "none"):
        code = C.INDICATORS[key]["dhs_code"]
        out = C.RAW / "dhs" / f"{C.PRIMARY_SURVEY}_{code}_all.json"
        if out.exists() and not force:
            print(f"  cached dhs/{out.name}")
            continue

        url = f"{DHS_BASE}/data"
        params = {
            "f": "json",
            "surveyIds": C.PRIMARY_SURVEY,
            "indicatorIds": code,
            "breakdown": "all",
        }
        resp = _get(url, params=params)
        payload = resp.json()
        rows = payload.get("Data", [])
        entries.append(
            _save_json(out, payload, resp.url, "The DHS Program",
                       f"NDHS 2023-24 {code} (all breakdowns)", len(rows))
        )
    return entries


def fetch_dhs_trend(force: bool = False) -> list[dict]:
    """National vaccination totals for the survey IDs selected in config."""
    out = C.RAW / "dhs" / "ng_national_trend.json"
    if out.exists() and not force:
        print("  cached dhs/ng_national_trend.json")
        return []

    survey_ids = ",".join(s for s, _ in C.SURVEY_TREND)
    codes = ",".join(C.INDICATORS[k]["dhs_code"] for k in ("dtp3", "mcv1", "basic", "none"))
    url = f"{DHS_BASE}/data"
    params = {
        "f": "json",
        "surveyIds": survey_ids,
        "indicatorIds": codes,
        "breakdown": "national",
    }
    resp = _get(url, params=params)
    payload = resp.json()
    rows = payload.get("Data", [])
    pages = payload.get("TotalPages")
    if pages not in (None, 1, "1"):
        raise RuntimeError(f"DHS national trend response is paginated: {pages} pages")
    if not rows:
        raise RuntimeError("DHS national trend request returned no rows")
    return [_save_json(out, payload, resp.url, "The DHS Program",
                       "Nigeria national vaccination trend", len(rows))]


def fetch_boundaries(force: bool = False) -> list[dict]:
    out = C.RAW / "geoBoundaries-NGA-ADM1_simplified.geojson"
    if out.exists() and not force:
        print("  cached geoBoundaries-NGA-ADM1_simplified.geojson")
        return []

    meta = _get(GEOBOUNDARIES_API).json()
    url = meta["simplifiedGeometryGeoJSON"]
    resp = _get(url)
    payload = resp.json()
    out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    entry = {
        "source": "geoBoundaries (gbOpen)",
        "dataset": "Nigeria ADM1 boundaries",
        "url": url,
        "path": out.relative_to(C.ROOT).as_posix(),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_rows": len(payload.get("features", [])),
        "sha256": digest,
        "bytes": out.stat().st_size,
        "license": meta.get("licenseDetail") or "gbOpen (CC BY 4.0)",
    }
    print(f"  saved {out.relative_to(C.ROOT)}  features={entry['n_rows']}")
    return [entry]


def write_manifest(new_entries: list[dict]) -> None:
    existing = []
    if MANIFEST_PATH.exists():
        existing = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    by_path = {e["path"]: e for e in existing}
    for entry in new_entries:
        by_path[entry["path"]] = entry
    MANIFEST_PATH.write_text(
        json.dumps(sorted(by_path.values(), key=lambda e: e["path"]),
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"  manifest: {len(by_path)} datasets -> {MANIFEST_PATH.relative_to(C.ROOT)}")


def verify_cache() -> list[str]:
    """Return cached files whose bytes disagree with the manifest."""
    if not MANIFEST_PATH.exists():
        return []
    entries = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    problems = []
    for entry in entries:
        # Accept legacy Windows-separator paths in an existing manifest.
        path = C.ROOT / entry["path"].replace("\\", "/")
        if not path.exists():
            problems.append(f"missing: {entry['path']}")
            continue
        raw = path.read_bytes()
        if (hashlib.sha256(raw).hexdigest() != entry.get("sha256")
                or len(raw) != entry.get("bytes")):
            problems.append(f"hash mismatch: {entry['path']}")
    return problems


def main(force: bool = False) -> None:
    if not force:
        problems = verify_cache()
        if problems:
            print("  WARNING: cached raw files failed manifest verification:")
            for problem in problems:
                print(f"    {problem}")
            print("  Re-run with --force to replace them.")
    print("Acquiring WHO/UNICEF WUENIC estimates...")
    entries = fetch_who(force)
    print("Acquiring DHS survey metadata...")
    entries += fetch_dhs_surveys(force)
    print("Acquiring NDHS 2023-24 indicator tables...")
    entries += fetch_dhs_primary(force)
    print("Acquiring Nigeria survey trend...")
    entries += fetch_dhs_trend(force)
    print("Acquiring state boundaries...")
    entries += fetch_boundaries(force)
    write_manifest(entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download raw immunization data")
    parser.add_argument("--force", action="store_true", help="re-download cached files")
    args = parser.parse_args()
    main(force=args.force)
