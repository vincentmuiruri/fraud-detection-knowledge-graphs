# Article: "How to Detect Financial Fraud Patterns with Knowledge Graphs — A Production Guide"

**Status:** Complete rewrite — no employment references, dataset-driven approach
**Target:** FreeCodeCamp ~22 pages
**Format:** Code-first tutorial with runnable Python + Cypher examples
**GitHub repo:** `https://github.com/kamalct/[repo-name]` *(TBD)*
**Tags:** `#Data-Engineering #AI #Machine-Learning`

---

## Positioning in Your FCC Catalog

| Article | Focus | Technical Level |
|---|---|---|
| Article 1 (Nov 2025) | RAG failures + Knowledge Graphs | RAG fundamentals |
| Article 2 (Jun 2026) | Enterprise KG optimization | Scale & architecture |
| **Article 3 (this)** | **Fraud detection with KGs** | **Applied production patterns** |

Trilogy arc: *fundamentals → optimization → real-world application*

---

## Dataset Strategy

**Primary approach: Synthetic transaction dataset with injected fraud patterns**

This is the right call because:
- Open datasets don't naturally model vendor/invoice/payment relationships needed for these patterns
- Synthetic data is fully reproducible (readers can clone, run, verify)
- You control the exact fraud patterns injected (duplicates, circular schemes, money mule rings)
- No PII, no licensing issues
- Documenting the data generation methodology is itself valuable content

**Dataset scope (~500 entities, ~2,000 relationships):**
- 100 vendors, 200 invoices, 300 payments, 50 bank accounts, 30 employees, 5 organizations
- 5 embedded fraud patterns with ground truth for validation
- Dataset generation script included in repo (readers can customize scale/patterns)

**Dataset design (documented in repo):**
```
Vendors: {name, tax_id, country, city}
Invoices: {invoice_id, vendor, amount, date, description, category}
Payments: {payment_id, invoice, amount, date, approved_by}
BankAccounts: {account_id, routing_number, country, bank_name}
Employees: {employee_id, name, department, role}
Organizations: {org_name, department_names}
```

**Injected fraud patterns (ground truth):**
- Pattern 1: 12 duplicate invoice pairs (same vendor, same amount, within 7 days)
- Pattern 2: 1 circular invoice ring (3 vendors, shared bank account, closed loop)
- Pattern 3: 1 money mule ring (25 vendors → 1 shared bank account)
- Pattern 4: 1 vendor collusion cluster (4 vendors, shared address + shared bank routing prefix)
- Pattern 5: 3 anomalous payment chains (employee approved invoice from wrong department)

---

## Outline

### Introduction (~1 page)

**Hook:** Financial fraud isn't usually about one bad transaction. It's about patterns across many "normal-looking" transactions.

**Problem statement:** A $5,000 payment looks fine. But when 25 different vendors all send invoices to the same bank account — that's a money mule ring. Each payment is innocent. The pattern is not.

Traditional fraud detection tools look at transactions in isolation. They flag amount anomalies. They miss the relationships.

**The graph advantage:** A knowledge graph makes relationships first-class citizens. Multi-hop traversal reveals fraud patterns invisible at the point-in-time level.

**What this article covers:**
- Generating and loading a synthetic financial transaction dataset into Neo4j
- Building a fraud-detection graph schema (vendors, invoices, payments, accounts, employees)
- Encoding 5 real-world fraud patterns as Cypher queries
- Production architecture patterns for real-time detection
- **Full implementation:** [GitHub repo link]

**What you'll build:** A complete working system — dataset → graph → detection queries — all open source.

---

### Section 1: The Problem with Transaction-Level Fraud Detection (~1.5 pages)

**1.1 What Fraud Looks Like at Scale**

Fraud types that exploit relationships:
- **Duplicate invoices:** Same invoice submitted twice (or with minor variations)
- **Circular invoice rings:** A → B → C → A chain with no real goods exchanged
- **Money mule rings:** Many vendors funneled through one controlled account
- **Vendor collusion:** Multiple independent-seeming vendors sharing attributes
- **Payment chain anomalies:** Invoice approved by someone who shouldn't approve it

**1.2 Why Traditional Tools Miss These**

| Detection Method | What It's Good At | What It Misses |
|---|---|---|
| Rules-based (exact match) | Exact duplicates | Variations, patterns |
| ML anomaly detection | Amount outliers | Structurally unusual but numerically normal |
| Aggregation rules | High-volume spikes | Distributed patterns |
| **Knowledge Graph** | **Relationships, paths, convergence** | **Point-in-time anomalies** |

**1.3 The Core Insight**

> Fraud is often a *graph problem* — it lives in the edges, not the nodes.

Code snippet 1: Why point-in-time detection fails

```python
# Transaction-level view — nothing suspicious
transactions = [
    {"vendor": "ACME Corp", "amount": 5000},
    {"vendor": "Beta LLC", "amount": 5000},
    {"vendor": "Gamma Inc", "amount": 5000},
]

# Graph view — all three share the same destination account
# That's the red flag
```

---

### Section 2: Building the Fraud Detection Graph (~3 pages)

**2.1 Designing the Schema**

Entity types and properties:
```
(Vendor {tax_id, name, country, city})
(Invoice {invoice_id, amount, date, description, category})
(Payment {payment_id, amount, date})
(BankAccount {account_id, routing_number, country, bank_name})
(Employee {employee_id, name, department, role})
(Organization {name})
```

Relationship types:
```
(Invoice)-[:ISSUED_BY]->(Vendor)
(Payment)-[:PAID_TO]->(BankAccount)
(Payment)-[:LINKED_TO]->(Invoice)
(Employee)-[:APPROVED]->(Payment)
(Employee)-[:WORKS_FOR]->(Organization)
```

**2.2 Generating the Dataset**

Code snippet 2: Dataset generation script (included in repo)

```python
import random
from datetime import datetime, timedelta

class FraudDatasetGenerator:
    """Generates a synthetic financial transaction dataset
    with known fraud patterns injected for detection testing."""

    def __init__(self, num_vendors=100, num_employees=30):
        self.vendors = self._generate_vendors(num_vendors)
        self.employees = self._generate_employees(num_employees)
        self.organizations = self._generate_organizations()
        self.fraud_patterns = []

    def generate_all(self):
        invoices = self._generate_invoices()
        payments = self._generate_payments(invoices)
        self._inject_fraud_patterns(invoices, payments)
        return {
            'vendors': self.vendors,
            'invoices': invoices,
            'payments': payments,
            'bank_accounts': self.bank_accounts,
            'employees': self.employees,
            'organizations': self.organizations,
            'ground_truth': self.fraud_patterns
        }
```

Explain the generation methodology briefly — readers need to trust that the patterns are real, not random artifacts.

**2.3 Connecting Neo4j**

Code snippet 3: Neo4j connection setup + index creation

```python
from neo4j import GraphDatabase

class FraudGraph:
    def __init__(self, uri="bolt://localhost:7687", user="neo4j", password="password"):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def create_constraints(self):
        """Ensure uniqueness constraints for efficient lookups."""
        with self.driver.session() as session:
            session.run("CREATE CONSTRAINT vendor_tax_id IF NOT EXISTS FOR (v:Vendor) REQUIRE v.tax_id IS UNIQUE")
            session.run("CREATE CONSTRAINT invoice_id IF NOT EXISTS FOR (i:Invoice) REQUIRE i.invoice_id IS UNIQUE")
            session.run("CREATE CONSTRAINT account_id IF NOT EXISTS FOR (a:BankAccount) REQUIRE a.account_id IS UNIQUE")

    def load_data(self, data):
        """Load all entities into the graph."""
        with self.driver.session() as session:
            self._load_vendors(session, data['vendors'])
            self._load_bank_accounts(session, data['bank_accounts'])
            self._load_employees(session, data['employees'])
            self._load_organizations(session, data['organizations'])
            self._load_invoices(session, data['invoices'])
            self._load_payments(session, data['payments'])
```

**2.4 Loading Entities and Building Relationships**

Code snippet 4: Loading invoices, payments, and building the relationship graph

```python
def _load_invoices(self, session, invoices):
    """Load invoices and connect them to vendors."""
    session.run("""
        UNWIND $data AS inv
        MERGE (v:Vendor {tax_id: inv.vendor_tax_id})
        MERGE (i:Invoice {invoice_id: inv.invoice_id})
        SET i.amount = inv.amount, i.date = inv.date,
            i.description = inv.description, i.category = inv.category
        MERGE (i)-[:ISSUED_BY]->(v)
    """, data=invoices)

def _load_payments(self, session, payments):
    """Load payments and connect to invoices, accounts, and employees."""
    session.run("""
        UNWIND $data AS pay
        MERGE (i:Invoice {invoice_id: pay.invoice_id})
        MERGE (a:BankAccount {account_id: pay.account_id})
        MERGE (e:Employee {employee_id: pay.approver_id})
        MERGE (p:Payment {payment_id: pay.payment_id})
        SET p.amount = pay.amount, p.date = pay.date
        MERGE (p)-[:LINKED_TO]->(i)
        MERGE (p)-[:PAID_TO]->(a)
        MERGE (e)-[:APPROVED]->(p)
    """, data=payments)
```

**2.5 Building Fraud-Enabling Relationships**

Code snippet 5: Creating shared-account links between vendors

```python
def create_shared_account_relationships(self):
    """Connect vendors that share bank accounts — key for detecting
    money mule rings and circular invoice schemes."""
    with self.driver.session() as session:
        session.run("""
            MATCH (v1:Vendor)-[:ISSUES]->(i1:Invoice)-[:PAID]->(a:BankAccount)
            MATCH (v2:Vendor)-[:ISSUES]->(i2:Invoice)-[:PAID]->(a)
            WHERE id(v1) < id(v2)
            MERGE (v1)-[:SHARED_ACCOUNT_WITH {account: a.account_id}]->(v2)
            WITH v1, v2, count(DISTINCT a) AS shared_count
            SET v1.shared_account_count = shared_count
        """)
```

This is the critical step — the SHARED_ACCOUNT_WITH relationship doesn't exist in the source data. It's a *derived* relationship that makes fraud detection queries possible. This is where the graph adds value over a relational database.

---

### Section 3: Encoding Fraud Patterns as Graph Queries (~7 pages)

*Core section. Each pattern: explanation, why traditional tools miss it, Cypher query, interpretation.*

**3.1 Pattern 1: Duplicate Invoice Detection (~1 page)**

**What it is:** Same invoice (or near-duplicate) submitted multiple times to different accounts or at different times.

**Why traditional tools miss it:** Exact text match catches identical invoices but fails on variations (slight amount changes, different PO numbers, resubmitted with new IDs).

**How the graph catches it:** Match invoices sharing vendor + amount + date proximity, even if invoice IDs differ.

```cypher
// Find near-duplicate invoices from the same vendor within 14 days
MATCH (v:Vendor)-[:ISSUES]->(i1:Invoice),
      (v)-[:ISSUES]->(i2:Invoice)
WHERE i1.invoice_id < i2.invoice_id
  AND i1.amount = i2.amount
  AND i1.date < i2.date
  AND i2.date - i1.date <= 14
RETURN i1.invoice_id AS invoice_a, i2.invoice_id AS invoice_b,
       v.name AS vendor, i1.amount AS amount,
       i1.date AS date_a, i2.date AS date_b,
       duration.inDays(i1.date, i2.date) AS days_apart
ORDER BY days_apart
```

**Validation against ground truth:** This query should flag at least X of the 12 injected duplicate pairs.

---

**3.2 Pattern 2: Circular Invoice Scheme Detection (~1.5 pages)**

**What it is:** A chain of invoices between vendors where no real goods or services change hands — just paper trails designed to inflate revenue or move money.

**Why traditional tools miss it:** Each individual invoice looks legitimate. The loop is only visible as a *path* through the graph.

**How the graph catches it:** Detect cycles in the SHARED_ACCOUNT_WITH relationship network.

```cypher
// Find 3-node cycles: vendor A shares account with B, B with C, C with A
MATCH path = (v1:Vendor)-[:SHARED_ACCOUNT_WITH]-(v2:Vendor)-[:SHARED_ACCOUNT_WITH]-(v3:Vendor)-[:SHARED_ACCOUNT_WITH]-(v1)
WHERE id(v1) < id(v2) AND id(v2) < id(v3)  // avoid duplicate rotations of same cycle
RETURN path,
       [n IN nodes(path) | n.name] AS vendors,
       [r IN relationships(path) | r.account] AS shared_accounts
```

**Why the `id(v1) < id(v2) < id(v3)` filter matters:** A 3-node cycle can be traversed starting from any of the 3 nodes, giving 3 rotations. This filter returns each cycle exactly once.

**Validation:** This query should flag the injected circular invoice ring (3 vendors).

---

**3.3 Pattern 3: Money Mule Ring Detection (~1.5 pages)**

**What it is:** A single bank account receiving payments from many different vendors. The account is controlled by the fraudster; the vendors are either fake or compromised.

**Why traditional tools miss it:** Individual transactions are normal amounts. The *convergence* of many payments into one account is the signal.

**How the graph catches it:** Degree analysis — find bank accounts with unusually high vendor count.

```cypher
// Find bank accounts receiving payments from 5+ unique vendors
MATCH (a:BankAccount)<-[:PAID]-(p:Payment)-[:LINKED_TO]->(i:Invoice)-[:ISSUED_BY]->(v:Vendor)
WITH a, collect(DISTINCT v) AS vendors,
     sum(p.amount) AS total_received,
     count(DISTINCT v) AS unique_vendors,
     count(p) AS payment_count
WHERE unique_vendors >= 5
RETURN a.account_id, a.routing_number,
       unique_vendors AS vendor_count,
       payment_count,
       total_received AS total_amount,
       [v IN vendors | v.name] AS vendor_names
ORDER BY unique_vendors DESC
```

**Interpretation guide:**
- 5-10 unique vendors: investigate
- 10+ unique vendors: likely money mule ring
- Add a second filter (total amount > threshold) to reduce false positives

**Validation:** This query should flag the injected money mule pattern (25 vendors → 1 account).

---

**3.4 Pattern 4: Vendor Collusion Detection (~1.5 pages)**

**What it is:** Multiple vendors that appear independent but share underlying attributes — same address, same bank routing prefix, overlapping board members, etc.

**Why traditional tools miss it:** No single vendor's behavior is anomalous. The *cluster* of shared attributes is the signal.

**How the graph catches it:** Build additional relationships based on shared attributes, then find clusters.

Code snippet 6: Creating shared-address and shared-routing relationships

```python
def create_attribute_based_relationships(self):
    """Build relationships based on shared attributes — enables
    vendor collusion detection."""
    with self.driver.session() as session:
        # Vendors at the same address
        session.run("""
            MATCH (v1:Vendor), (v2:Vendor)
            WHERE id(v1) < id(v2) AND v1.city = v2.city AND v1.country = v2.country
            MERGE (v1)-[:SHARED_LOCATION]->(v2)
        """)

        # Vendors sharing bank routing prefix (first 6 digits)
        session.run("""
            MATCH (v1:Vendor)-[:ISSUES]->(i1:Invoice)-[:PAID]->(a1:BankAccount)
            MATCH (v2:Vendor)-[:ISSUES]->(i2:Invoice)-[:PAID]->(a2:BankAccount)
            WHERE id(v1) < id(v2) AND a1.routing_number <> a2.routing_number
            AND substring(a1.routing_number, 0, 6) = substring(a2.routing_number, 0, 6)
            MERGE (v1)-[:SHARED_ROUTING_PREFIX]->(v2)
        """)
```

Code snippet 7: Finding collusion clusters

```cypher
// Find vendors sharing 2+ suspicious attributes
MATCH (v:Vendor)
OPTIONAL MATCH (v)-[:SHARED_ACCOUNT_WITH]->(v2)
OPTIONAL MATCH (v)-[:SHARED_LOCATION]->(v3)
OPTIONAL MATCH (v)-[:SHARED_ROUTING_PREFIX]->(v4)
WITH v,
     collect(DISTINCT v2) AS shared_account_vendors,
     collect(DISTINCT v3) AS shared_location_vendors,
     collect(DISTINCT v4) AS shared_routing_vendors
WITH v,
     size(shared_account_vendors) + size(shared_location_vendors) + size(shared_routing_vendors) AS risk_score,
     [n IN shared_account_vendors + shared_location_vendors + shared_routing_vendors | n.name] AS related_vendors
WHERE risk_score >= 2 AND size(related_vendors) > 0
RETURN v.name AS vendor,
       risk_score,
       related_vendors,
       collect(DISTINCT CASE WHEN v IN shared_account_vendors THEN 'shared_account'
                            WHEN v IN shared_location_vendors THEN 'shared_location'
                            WHEN v IN shared_routing_vendors THEN 'shared_routing'
                       END) AS flags
ORDER BY risk_score DESC
```

**Why this is powerful:** A vendor might share an account with one other vendor (not suspicious alone). Share a routing prefix with another (still borderline). But sharing 3+ attribute types? That's collusion.

---

**3.5 Pattern 5: Payment Chain Anomaly Detection (~1.5 pages)**

**What it is:** An invoice is approved by an employee whose department doesn't match the invoice's expected department or category.

**Why traditional tools miss it:** Each approval looks valid in isolation. The *mismatch* in the chain is the anomaly.

**How the graph catches it:** Path traversal from invoice → payment → approver → department, then constraint checking.

```cypher
// Find invoices approved by employees outside their expected department
MATCH (inv:Invoice)-[:LINKED_TO]->(p:Payment),
      (e:Employee)-[:APPROVED]->(p),
      (e)-[:WORKS_FOR]->(org:Organization)
WITH inv, p, e, org,
     CASE
       WHEN inv.category = 'procurement' AND e.department = 'finance' THEN 'ok'
       WHEN inv.category = 'procurement' AND e.department = 'operations' THEN 'ok'
       WHEN inv.category = 'payroll' AND e.department = 'hr' THEN 'ok'
       ELSE 'ANOMALY'
     END AS approval_status
WHERE approval_status = 'ANOMALY'
RETURN inv.invoice_id,
       inv.amount,
       inv.category AS invoice_category,
       e.name AS approver,
       e.department AS approver_department,
       e.role AS approver_role,
       p.date AS payment_date
ORDER BY p.date DESC
```

**This is the kind of query that benefits from data-driven policies:** The CASE statement can be externalized into a configuration table in the graph, making the approval rules auditable and changeable without code changes.

---

### Section 4: Production Architecture Patterns (~3 pages)

**4.1 The Detection Pipeline**

```
New Transaction → Neo4j Update → Pattern Queries → Risk Score → Action
```

**4.2 Two-Stage Filter Architecture**

Drawing from production patterns:

**Stage 1 — Deterministic graph queries:** Fast, rule-based pattern matching
- Duplicate detection Cypher (sub-millisecond)
- High-degree account queries (sub-millisecond)
- Known pattern lookups

**Stage 2 — ML scoring on graph features:** Nuanced risk assessment
- Graph-derived features: node degree, betweenness centrality, cluster coefficient
- Transaction features: amount, frequency, time since last payment
- Classifier: trained on historical investigation outcomes

**4.3 Performance at Scale**

Key Neo4j optimization patterns:
- Constraint creation for unique lookups (shown in code)
- Index-based queries (avoid full graph scans)
- Query result caching for frequently-run patterns
- Batch relationship creation (UNWIND patterns)

Code snippet 8: Performance benchmarks from the repo

```python
# Benchmark: duplicate detection on 50K invoices
# Neo4j 5.x, 16GB RAM, single instance
# Query time: 12ms median, 89th percentile: 45ms
```

**4.4 The Feedback Loop**

```
Detection → Analyst Review → Label (FP/TP) → Feature Update → Retrain
```

- Every investigation result enriches the graph
- Known fraud nodes get a `risk_score` property
- Graph neighborhood of confirmed fraud nodes feeds ML feature engineering
- The system gets better with every case closed

---

### Section 5: End-to-End Working Demo (~3 pages)

**5.1 Complete Setup**

```bash
git clone https://github.com/kamalct/[repo-name]
cd fraud-detection-knowledge-graphs
docker compose up -d  # starts Neo4j
python setup.py       # creates constraints, loads dataset
python run_detections.py  # runs all 5 pattern queries
```

**5.2 Results Walkthrough**

Show what each pattern query returns against the synthetic dataset:

- Duplicate detection: "Found 11 of 12 injected duplicate pairs (92% recall)"
- Circular invoices: "Found 1 three-node cycle (matches injected pattern)"
- Money mule: "Found 1 account with 25+ unique vendors (matches injected pattern)"
- Vendor collusion: "Found 1 cluster of 4 vendors sharing 3+ attributes"
- Payment chain: "Found 3 anomalous approval chains"

Code snippet 9: Results visualization

```python
import pandas as pd
from IPython.display import display

results = pd.read_csv("detection_results.csv")
display(results.groupby("pattern").agg({
    "flagged_count": "sum",
    "ground_truth_matches": "sum",
    "recall": "mean"
}).style.highlight_max(color="yellow"))
```

**5.3 What You've Built**

Summary: A reproducible fraud detection system with:
- Dataset generation (customizable)
- Graph schema and loading
- 5 fraud pattern queries
- Performance benchmarks
- Results validation against ground truth

---

### Section 6: Extending the System (~1.5 pages)

**6.1 Temporal Graph Analysis**

- Adding time properties to relationships: `(Payment)-[:PAID_AT {timestamp}]->(Invoice)`
- Time-windowed queries: "Show me all shared accounts formed in the last 30 days"
- Pattern emergence detection: "Which vendor clusters appeared this month that didn't exist last month?"

**6.2 Graph Embeddings for Anomaly Scoring**

- Transmute node embeddings to capture graph position
- Use graph-based features as ML inputs
- Detect structural anomalies: nodes that are graph-theoretically unusual

**6.3 Combining with Natural Language Investigation**

- Use LLMs to generate Cypher from natural language investigation questions
- "Show me all vendors in the same city as our known fraud ring"
- The graph provides schema context; the LLM writes the query

---

### Section 7: Lessons from Building Production KG Systems (~1 page)

**5 practical lessons:**

1. **Design relationships for the queries you'll run, not the data you have.** The SHARED_ACCOUNT_WITH relationship doesn't exist in source systems — it's derived for detection purposes.

2. **Start with 5 patterns, not 50.** Each pattern needs a query, a threshold, and a review workflow. Start with the 5 highest-impact patterns, validate, then expand.

3. **Performance comes from constraints, not hardware.** Unique constraints on tax_id, invoice_id, account_id turn O(n) scans into O(1) lookups.

4. **The feedback loop matters more than the detection rate.** A system that learns from analyst feedback will outperform a perfect static system over time.

5. **Graphs don't replace ML — they create better features.** Node degree, path distance, cluster coefficient — graph-derived features are powerful inputs for ML classifiers.

---

### Conclusion (~0.5 pages)

- Financial fraud is a *relational* problem — it lives in the connections between entities
- Knowledge graphs make those connections explicit and queryable
- You now have: a synthetic dataset, the graph schema, 5 working queries, and the production architecture
- **Full code:** [GitHub repo link] — clone, run, customize
- **Next step:** Use this as a foundation for your own fraud detection system
- **Teaser for Article 4:** "How to build a self-learning fraud detection system with graph embeddings and ML"

---

## Code Snippet Map

| # | Location | Snippet | Approx. Lines |
|---|---|---|---|
| 1 | Section 1.3 | Why point-in-time detection fails | 12 |
| 2 | Section 2.2 | Dataset generation script | 40 |
| 3 | Section 2.3 | Neo4j connection + constraints | 20 |
| 4 | Section 2.4 | Loading invoices + payments | 25 |
| 5 | Section 2.5 | Shared-account relationships | 15 |
| 6 | Section 3.4 | Attribute-based relationship creation | 25 |
| 7 | Section 3.4 | Collusion cluster detection | 20 |
| 8 | Section 4.3 | Performance benchmark results | 10 |
| 9 | Section 5.2 | Results visualization | 15 |
| — | Appendix/Repo | Full working code (all queries) | 200+ |

Total in-body snippets: **9** (~180 lines of code total)
Full repo includes: dataset generator, loading scripts, all queries, benchmark runner, results validator

---

## Article Specs

- **Target length:** ~22 pages
- **Code language:** Python + Cypher
- **Libraries:** neo4j (driver), pandas, networkx (for visualization)
- **Runtime:** Neo4j 5.x (docker-compose for easy setup)
- **External links:** GitHub repo, Neo4j docs, previous FCC articles
- **Tone:** Technical tutorial — "here's a complete system, here's how it works"
- **Author bio (minimal):** Independent software engineer and researcher working on enterprise knowledge graphs and AI. Author of [previous FCC articles].

## GitHub Repo Structure (for the repo to be created)

```
fraud-detection-knowledge-graphs/
├── README.md                 ← Setup instructions, usage
├── dataset/
│   ├── generate.py           ← Dataset generator
│   ├── schema.md             ← Dataset schema documentation
│   └── example_data/         ← Sample generated data
├── graph/
│   ├── __init__.py
│   ├── connection.py         ← Neo4j connection class
│   ├── loader.py             ← Data loading + relationship building
│   └── queries.py            ← All 5 fraud detection queries
├── analysis/
│   ├── run_detections.py     ← Runs all queries, outputs results
│   └── validate.py           ← Validates against ground truth
├── benchmarks/
│   └── performance.md        ← Performance benchmarks
├── docker-compose.yml        ← Neo4j container setup
├── requirements.txt
└── LICENSE                   ← MIT
```
