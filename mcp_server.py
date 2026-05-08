from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from fastmcp import FastMCP


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "fbr_data"
SUPPORTED_SUFFIXES = {".pdf", ".txt"}

mcp = FastMCP("FBR Tax Assistant MCP")


@dataclass(frozen=True)
class TaxRates:
    standard_rate: float
    further_rate: float


def _tax_documents() -> list[Path]:
    if not DATA_DIR.exists():
        return []

    return sorted(
        path
        for path in DATA_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES
    )


def _read_pdf(path: Path) -> str:
    pages: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(f"--- {path.name}, page {page_number} ---\n{text.strip()}")
    return "\n\n".join(pages)


def _read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return _read_pdf(path)
    return path.read_text(encoding="utf-8")


def _read_all_rules() -> str:
    documents = _tax_documents()
    if not documents:
        return (
            "No tax documents were found. Add FBR sales tax PDFs to the "
            f"{DATA_DIR} folder."
        )

    sections: list[str] = []
    for path in documents:
        try:
            text = _read_document(path)
        except Exception as exc:
            text = f"Could not read {path.name}: {exc}"
        sections.append(f"## Source: {path.name}\n{text.strip()}")

    return "\n\n".join(sections)


def _rate_near(label_patterns: list[str], rules_text: str) -> float | None:
    for pattern in label_patterns:
        match = re.search(pattern, rules_text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            return float(match.group(1))
    return None


def _extract_rates(rules_text: str) -> TaxRates:
    standard_rate = _rate_near(
        [
            r"standard(?:\s+rate)?(?:\s+of)?(?:\s+sales\s+tax)?[^%\n]{0,80}?(\d+(?:\.\d+)?)\s*%",
            r"gst[^%\n]{0,80}?(\d+(?:\.\d+)?)\s*%",
        ],
        rules_text,
    )
    further_rate = _rate_near(
        [
            r"further\s+tax[^%\n]{0,80}?rate\s*:\s*(\d+(?:\.\d+)?)\s*%",
            r"further\s+tax[^%\n]{0,80}?(\d+(?:\.\d+)?)\s*%",
        ],
        rules_text,
    )

    return TaxRates(
        standard_rate=standard_rate if standard_rate is not None else 18.0,
        further_rate=further_rate if further_rate is not None else 4.0,
    )


@mcp.tool()
def list_tax_documents() -> list[str]:
    """List local FBR tax PDFs and fallback text files available to the MCP server."""
    return [path.name for path in _tax_documents()]


@mcp.tool()
def get_fbr_rules() -> str:
    """Read local FBR sales tax PDFs from fbr_data and return their extracted text."""
    return _read_all_rules()


@mcp.tool()
def calculate_sales_tax(sale_amount: float, buyer_registered: bool) -> dict:
    """Calculate Pakistani sales tax using rates extracted from local FBR documents."""
    if sale_amount < 0:
        raise ValueError("sale_amount must be zero or greater.")

    rules_text = _read_all_rules()
    rates = _extract_rates(rules_text)
    standard_tax = round(sale_amount * rates.standard_rate / 100, 2)
    further_tax = 0.0 if buyer_registered else round(sale_amount * rates.further_rate / 100, 2)
    total_tax = round(standard_tax + further_tax, 2)

    return {
        "sale_amount": round(sale_amount, 2),
        "buyer_registered": buyer_registered,
        "standard_rate": rates.standard_rate,
        "standard_tax": standard_tax,
        "further_rate": 0.0 if buyer_registered else rates.further_rate,
        "further_tax": further_tax,
        "total_tax": total_tax,
        "total_payable": round(sale_amount + total_tax, 2),
        "source_documents": list_tax_documents(),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
