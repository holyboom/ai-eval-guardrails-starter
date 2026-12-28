#!/usr/bin/env python3
"""
bind_orcid_and_zenodo_doi.py (v2 — Upstream-Canonical & Strict Checksum/DOI Gate)
---------------------------------------------------------------------------------
Deterministic validator & binder for `CITATION.cff`, `.zenodo.json`, and `holyboom.github.io`
canonical `Person.sameAs` sources (`scripts/data/site_seo_ssot.json` + `scripts/build-professional-profile.py`).

Fixes from Wave 6.2 Independent Audit:
  1. Rejects zero/leading-zero Zenodo record IDs (`10.5281/zenodo.0`) via `^10\.5281/zenodo\.[1-9]\d*$`.
  2. Synchronizes actual `--release-date YYYY-MM-DD` across both `CITATION.cff` and `.zenodo.json`.
  3. Updates canonical portfolio SSOT & profile generator (never `rglob("*.html")` output-only patching).
  4. Note: Checksum/syntax validation verifies identifier format only; resolve actual owner ORCID and
     Zenodo-minted DOI via official records before running with `--apply`.
"""

from __future__ import annotations

import argparse
from datetime import date
import json
import re
import subprocess
import sys
from pathlib import Path

ORCID_RE = re.compile(r"^(\d{4})-(\d{4})-(\d{4})-(\d{3}[\dX])$")
ZENODO_DOI_RE = re.compile(r"^10\.5281/zenodo\.[1-9]\d*$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def verify_orcid_checksum(orcid_bare: str) -> bool:
    """Validates ISO 7064 Mod 11-2 checksum required by ORCID and Zenodo."""
    m = ORCID_RE.match(orcid_bare)
    if not m:
        return False
    digits = "".join(m.groups())
    total = 0
    for ch in digits[:-1]:
        total = (total + int(ch)) * 2
    remainder = total % 11
    result = (12 - remainder) % 11
    expected = "X" if result == 10 else str(result)
    return digits[-1] == expected


def normalize_orcid(raw: str) -> str:
    cleaned = raw.strip().replace("https://orcid.org/", "").replace("http://orcid.org/", "")
    if not ORCID_RE.match(cleaned):
        raise ValueError(f"Invalid ORCID format: {raw!r} (expected 0000-0000-0000-0000)")
    if cleaned == "0000-0000-0000-0000" or not verify_orcid_checksum(cleaned):
        raise ValueError(f"ORCID {cleaned!r} failed ISO-7064 Mod 11-2 checksum (or is a dummy placeholder).")
    return cleaned


def normalize_doi(raw: str) -> str:
    cleaned = raw.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :]
    if not ZENODO_DOI_RE.match(cleaned):
        raise ValueError(f"Invalid Zenodo DOI format: {raw!r} (expected 10.5281/zenodo.<positive-integer>)")
    return cleaned


def normalize_release_date(raw: str) -> str:
    cleaned = raw.strip()
    if not ISO_DATE_RE.match(cleaned):
        raise ValueError(f"Invalid release date {raw!r} (expected YYYY-MM-DD)")
    date.fromisoformat(cleaned)
    return cleaned


def update_zenodo_json(z_text: str, orcid_bare: str | None, release_date: str | None) -> str:
    data = json.loads(z_text)
    assert data.get("upload_type") == "software"
    assert isinstance(data.get("creators"), list) and len(data["creators"]) >= 1
    if orcid_bare:
        data["creators"][0]["orcid"] = orcid_bare
    if release_date:
        data["publication_date"] = release_date
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def update_citation_cff(cff_text: str, orcid_bare: str | None, doi_bare: str | None, release_date: str | None) -> str:
    out = cff_text
    if release_date:
        out = re.sub(r'^date-released:\s*"[^"]+"$', f'date-released: "{release_date}"', out, count=1, flags=re.M)
    if orcid_bare:
        orcid_url = f"https://orcid.org/{orcid_bare}"
        if re.search(r"^\s*#?\s*orcid:\s*.*$", out, re.M):
            out = re.sub(r"^\s*#?\s*orcid:\s*.*$", f'    orcid: "{orcid_url}"', out, count=1, flags=re.M)
        else:
            out = out.replace(
                '    website: "https://holyboom.github.io/profile/"',
                f'    website: "https://holyboom.github.io/profile/"\n    orcid: "{orcid_url}"',
                1,
            )
    if doi_bare:
        if re.search(r"^doi:\s*.*$", out, re.M):
            out = re.sub(r"^doi:\s*.*$", f'doi: "{doi_bare}"', out, count=1, flags=re.M)
        else:
            out = re.sub(
                r'^(date-released:\s*"[^"]+")$',
                f'doi: "{doi_bare}"\n\\1',
                out,
                count=1,
                flags=re.M,
            )
    return out


def inject_orcid_into_portfolio_sources(portfolio_root: Path, orcid_bare: str, apply: bool, rebuild: bool) -> list[str]:
    orcid_url = f"https://orcid.org/{orcid_bare}"
    ssot_path = portfolio_root / "scripts" / "data" / "site_seo_ssot.json"
    gen_path = portfolio_root / "scripts" / "build-professional-profile.py"
    if not ssot_path.is_file() or not gen_path.is_file():
        raise FileNotFoundError(f"Missing canonical portfolio SSOT or generator under {portfolio_root}")

    touched: list[str] = []
    ssot = json.loads(ssot_path.read_text(encoding="utf-8"))
    same_as = ssot["entity"]["sameAs"]
    if orcid_url not in same_as:
        same_as.append(orcid_url)
        touched.append(str(ssot_path.relative_to(portfolio_root)))
        if apply:
            ssot_path.write_text(json.dumps(ssot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    gen_txt = gen_path.read_text(encoding="utf-8")
    if orcid_url not in gen_txt:
        anchor = "'sameAs':[LI,GITHUB,DEVTO]"
        if anchor not in gen_txt:
            raise ValueError(f"Could not find canonical sameAs anchor in {gen_path}")
        gen_updated = gen_txt.replace(anchor, f"'sameAs':[LI,GITHUB,DEVTO,'{orcid_url}']", 1)
        touched.append(str(gen_path.relative_to(portfolio_root)))
        if apply:
            gen_path.write_text(gen_updated, encoding="utf-8")

    if apply and rebuild and touched:
        subprocess.run(["npm", "run", "build"], cwd=portfolio_root, check=True)
    return touched


def main() -> int:
    ap = argparse.ArgumentParser(description="Bind verified ORCID iD & Zenodo DOI into CITATION.cff, .zenodo.json, and canonical portfolio SSOT")
    ap.add_argument("--repo", required=True, help="Path to ai-eval-guardrails-starter directory")
    ap.add_argument("--orcid", default="", help="Verified 16-digit ORCID iD (e.g., 0009-0004-1234-567X)")
    ap.add_argument("--doi", default="", help="Minted Zenodo DOI (e.g., 10.5281/zenodo.12345678)")
    ap.add_argument("--release-date", default="", help="Actual release date YYYY-MM-DD (optional)")
    ap.add_argument("--portfolio", default="", help="Optional path to holyboom.github.io to add ORCID to canonical Person.sameAs")
    ap.add_argument("--rebuild-portfolio", action="store_true", help="Run `npm run build` in --portfolio after updating canonical sources")
    ap.add_argument("--apply", action="store_true", help="Write updates to disk (default: dry-run check)")
    args = ap.parse_args()

    repo = Path(args.repo).expanduser().resolve()
    cff_path = repo / "CITATION.cff"
    zen_path = repo / ".zenodo.json"
    if not zen_path.exists() and (repo / "zenodo.json").exists():
        zen_path = repo / "zenodo.json"

    if not cff_path.exists() or not zen_path.exists():
        print(f"ERROR: Missing CITATION.cff or .zenodo.json in {repo}", file=sys.stderr)
        return 2

    orcid_bare = normalize_orcid(args.orcid) if args.orcid else None
    doi_bare = normalize_doi(args.doi) if args.doi else None
    rel_date = normalize_release_date(args.release_date) if args.release_date else None

    new_cff = update_citation_cff(cff_path.read_text(encoding="utf-8"), orcid_bare, doi_bare, rel_date)
    new_zen = update_zenodo_json(zen_path.read_text(encoding="utf-8"), orcid_bare, rel_date)

    json.loads(new_zen)
    assert "  - type: website\n" in new_cff, "CITATION.cff reference type must be 'website' (CFF 1.2.0 schema)"

    print(f"[OK] Validated CITATION.cff ({len(new_cff.encode('utf-8'))} B) and .zenodo.json ({len(new_zen.encode('utf-8'))} B)")
    if orcid_bare:
        print(f"[OK] ISO-7064 Mod 11-2 ORCID checksum PASSED: {orcid_bare}")
    if doi_bare:
        print(f"[OK] Zenodo DOI syntax PASSED: {doi_bare}")

    if args.apply:
        cff_path.write_text(new_cff, encoding="utf-8")
        (repo / ".zenodo.json").write_text(new_zen, encoding="utf-8")
        print(f"APPLIED updates to {cff_path} and {repo / '.zenodo.json'}")
    else:
        print("DRY-RUN ONLY (pass --apply to write files).")

    if args.portfolio and orcid_bare:
        p_root = Path(args.portfolio).expanduser().resolve()
        touched = inject_orcid_into_portfolio_sources(p_root, orcid_bare, apply=args.apply, rebuild=args.rebuild_portfolio)
        mode = "APPLIED" if args.apply else "WOULD UPDATE"
        print(f"[{mode}] Canonical Person.sameAs ORCID update across {len(touched)} source files: {touched}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
