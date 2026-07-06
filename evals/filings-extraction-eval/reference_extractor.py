"""Simple regex-based reference extractor — a baseline to prove the eval harness's scoring
mechanics work, NOT a substitute for filings-agent's real LLM-driven extraction. See
fixtures/README.md."""

import re


FIELD_PATTERNS = {
    "total_net_revenue": r"Total net revenue\s+\$?\s*([\d,]+\.?\d*)",
    "net_income": r"Net income(?: attributable to common stockholders)?\s+\$?\s*([\d,]+\.?\d*)",
    "diluted_shares_outstanding": r"Diluted weighted-average shares outstanding\s+([\d,]+\.?\d*)",
    "diluted_eps": r"Diluted earnings per share\s+\$?\s*([\d,]+\.?\d*)",
    "cash_and_equivalents": r"Cash and cash equivalents\s+\$?\s*([\d,]+\.?\d*)",
    "total_debt": r"Total debt \(current \+ long-term\)\s+\$?\s*([\d,]+\.?\d*)",
}


def extract(text: str) -> dict:
    fields = {}
    for field, pattern in FIELD_PATTERNS.items():
        m = re.search(pattern, text)
        if m:
            fields[field] = float(m.group(1).replace(",", ""))
    return {"fields": fields}


if __name__ == "__main__":
    import sys
    with open(sys.argv[1]) as f:
        text = f.read()
    import json
    print(json.dumps(extract(text), indent=2))
