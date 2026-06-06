"""
Download real agricultural PDFs for RAG ingestion.
Sources: ICAR e-publications, eKrishi Shiksha (public domain)
Run: python scripts/download_data.py
"""
import os
import httpx
import asyncio
from pathlib import Path

PDF_DIR = Path(__file__).parent.parent / "backend" / "data" / "pdfs"
PDF_DIR.mkdir(parents=True, exist_ok=True)

# Publicly accessible ICAR / government agricultural documents
SOURCES = [
    {
        "name": "tomato_production",
        "url": "https://www.niphm.gov.in/images/pdf/Tomato.pdf",
        "desc": "NIPHM Tomato Pest Management",
    },
    {
        "name": "rice_cultivation",
        "url": "https://www.niphm.gov.in/images/pdf/Rice.pdf",
        "desc": "NIPHM Rice Pest Management",
    },
    {
        "name": "cotton_ipm",
        "url": "https://www.niphm.gov.in/images/pdf/Cotton.pdf",
        "desc": "NIPHM Cotton IPM",
    },
    {
        "name": "vegetable_ipm",
        "url": "https://www.niphm.gov.in/images/pdf/Vegetables.pdf",
        "desc": "NIPHM Vegetable IPM",
    },
    {
        "name": "wheat_production",
        "url": "https://www.niphm.gov.in/images/pdf/Wheat.pdf",
        "desc": "NIPHM Wheat Pest Management",
    },
]


async def download_pdf(name: str, url: str, desc: str) -> bool:
    dest = PDF_DIR / f"{name}.pdf"
    if dest.exists():
        print(f"  ✓ {name}.pdf already exists, skipping")
        return True

    print(f"  ↓ Downloading {desc}...")
    try:
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            dest.write_bytes(resp.content)
            size_kb = len(resp.content) // 1024
            print(f"  ✅ {name}.pdf saved ({size_kb} KB)")
            return True
    except Exception as e:
        print(f"  ⚠️  Failed {name}: {e}")
        print(f"     Manually download from: {url}")
        print(f"     Save as: {dest}")
        return False


async def main():
    print(f"\n=== Downloading Agricultural PDFs to {PDF_DIR} ===\n")
    results = await asyncio.gather(*[download_pdf(**s) for s in SOURCES])
    ok = sum(results)
    print(f"\n{ok}/{len(SOURCES)} PDFs ready.")
    print("\nManual sources if downloads fail:")
    print("  ICAR eBooks:    https://www.kiran.nic.in/")
    print("  NIPHM PDFs:     https://www.niphm.gov.in/")
    print("  KVK Resources:  https://kvk.icar.gov.in/\n")
    print("After downloading, run:")
    print("  cd backend && python -m app.rag.ingest\n")


if __name__ == "__main__":
    asyncio.run(main())
