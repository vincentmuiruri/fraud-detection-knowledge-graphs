# How to Detect Financial Fraud Patterns with Knowledge Graphs

A complete, reproducible fraud detection system using Neo4j knowledge graphs.

This project accompanies the FreeCodeCamp article: **"How to Detect Financial Fraud Patterns with Knowledge Graphs — A Production Guide"** by Kamal Kishore and recomputed/executed by Vincent Muiruri.

## What You'll Build

A working fraud detection system that identifies 5 real-world fraud patterns:

| Pattern | Description | Detection Method |
|---|---|---|
| Duplicate Invoices | Same invoice submitted multiple times | Amount + date proximity matching |
| Circular Invoice Rings | Vendors invoicing each other in loops | Cycle detection in shared-account network |
| Money Mule Rings | Many vendors → 1 controlled account | Degree analysis on bank accounts |
| Vendor Collusion | Independent-seeming vendors sharing attributes | Multi-attribute clustering |
| Payment Anomalies | Approvals by wrong department | Path traversal + constraint checking |

## Quick Start

### 1. Start Neo4j

```bash
docker compose up -d
```

Neo4j will be available at:
- **Browser:** http://localhost:7474
- **Bolt driver:** bolt://localhost:7687

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the detection pipeline

```bash
python analysis/run_detections.py
```

This will:
1. Generate a synthetic dataset (100 vendors, 200 invoices, 300 payments, 50 bank accounts)
2. Load it into Neo4j
3. Build derived relationships for fraud detection
4. Run all 5 detection patterns
5. Save results to `analysis/output/`

### 4. Validate results

```bash
python analysis/validate.py
```

This compares detection results against known injected ground truth. With seed=42:
- **Duplicate invoices**: 12/12 detected (100% recall)
- **Circular invoice rings**: 1/1 detected (100% recall)
- **Money mule rings**: 1/1 detected (100% recall)
- **Payment anomalies**: 3/3 detected (100% recall)
- **Vendor collusion**: Detected via risk scoring (high-confidence flags)

### 5. (Optional) Re-generate fresh data with clean graph

```bash
python analysis/validate.py
```

Compares detection results against known injected fraud patterns to calculate recall.

## Project Structure

```
fraud-detection-knowledge-graphs/
├── dataset/
│   ├── generate.py           ← Dataset generator (synthetic data)
│   └── schema.md             ← Dataset schema documentation
├── graph/
│   ├── __init__.py
│   ├── connection.py         ← Neo4j connection management
│   ├── loader.py             ← Data loading + derived relationships
│   └── queries.py            ← All 5 fraud detection Cypher queries
├── analysis/
│   ├── run_detections.py     ← End-to-end detection runner
│   └── validate.py           ← Ground truth validation
├── benchmarks/               ← Performance benchmarks (coming soon)
├── docker-compose.yml        ← Neo4j container
├── requirements.txt
└── LICENSE
```

## Customization

### Adjust dataset size

```bash
python dataset/generate.py --num-vendors 200 --num-employees 50
```

### Change fraud injection parameters

Edit `dataset/generate.py` to adjust:
- Number of duplicate pairs (default: 12)
- Money mule vendor count (default: 25)
- Circular ring size (default: 3)

### Detection thresholds

```python
# Money mule: flag accounts with 5+ vendors
queries.detect_money_mule_rings(min_vendor_count=10)

# Collusion: flag vendors sharing 3+ attributes
queries.detect_vendor_collusion(min_risk_score=3)
```

## Article

This project is the companion code for the FreeCodeCamp article. The article walks through each component in detail:

1. Why transaction-level fraud detection fails
2. Building the fraud detection graph schema
3. Encoding 5 fraud patterns as Cypher queries
4. Production architecture patterns
5. End-to-end working demo

## License

MIT License — see [LICENSE](LICENSE)
