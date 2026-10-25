"""
FraudQueries — All 5 fraud detection patterns as Cypher queries.

Each method returns a list of dicts with the query results.

Usage:
    from graph.queries import FraudQueries

    queries = FraudQueries(graph)
    results = queries.detect_all()
"""


class FraudQueries:
    """Cypher queries for detecting 5 fraud patterns."""

    def __init__(self, graph):
        self.graph = graph

    # ---- Pattern 1: Duplicate Invoice Detection ----

    def detect_duplicates(self, max_days_apart=14):
        """Find near-duplicate invoices from the same vendor.

        Matches invoices sharing vendor + amount + date proximity,
        even if invoice IDs differ.

        Args:
            max_days_apart: Maximum days between invoice dates (default: 14)

        Returns:
            List of dicts with invoice pairs that appear duplicated
        """
        query = """
        MATCH (v:Vendor)<-[:ISSUED_BY]-(i1:Invoice),
              (v)<-[:ISSUED_BY]-(i2:Invoice)
        WHERE i1.invoice_id < i2.invoice_id
          AND i1.amount = i2.amount
          AND i1.date < i2.date
          AND duration.between(date(i1.date), date(i2.date)).days <= $max_days
        RETURN i1.invoice_id AS invoice_a,
               i2.invoice_id AS invoice_b,
               v.name AS vendor,
               i1.amount AS amount,
               i1.date AS date_a,
               i2.date AS date_b,
               duration.between(date(i1.date), date(i2.date)).days AS days_apart
        ORDER BY days_apart
        """
        with self.graph.driver.session() as session:
            result = session.run(query, max_days=max_days_apart)
            return [record.data() for record in result]

    # ---- Pattern 2: Circular Invoice Scheme Detection ----

    def detect_circular_schemes(self, min_cycle_length=3):
        """Find cycles in the shared-account vendor network.

        Detects closed loops of vendors that share bank accounts —
        a hallmark of circular invoice schemes.

        The id(v1) < id(v2) < id(v3) filter ensures each cycle
        is returned exactly once (not rotated).

        Args:
            min_cycle_length: Minimum cycle length to detect (default: 3)

        Returns:
            List of dicts with cycle information
        """
        if min_cycle_length == 3:
            query = """
            MATCH path = (v1:Vendor)-[:SHARED_ACCOUNT_WITH]-(v2:Vendor)
                          -[:SHARED_ACCOUNT_WITH]-(v3:Vendor)
                          -[:SHARED_ACCOUNT_WITH]-(v1)
            WHERE id(v1) < id(v2) AND id(v2) < id(v3)
            RETURN path,
                   [n IN nodes(path) | {name: n.name, tax_id: n.tax_id}] AS vendors,
                   length(path) AS hops
            """
            with self.graph.driver.session() as session:
                result = session.run(query)
                return [record.data() for record in result]

        # Generic: detect cycles of any length up to 5
        query = """
        CALL apoc.path.subgraphAll(startNode, {
            relationshipFilter: 'SHARED_ACCOUNT_WITH>',
            minLevel: $min,
            maxLevel: 5,
            uniqueness: 'NODE_PATH'
        })
        YIELD nodes, relationships
        RETURN nodes, relationships
        """
        # Simpler fallback if APOC not available:
        query = """
        MATCH path = (v:Vendor)-[:SHARED_ACCOUNT_WITH*3..5]-(v)
        WHERE all(n IN tail(nodes(path)) WHERE n <> head(nodes(path)))
        WITH path, nodes(path)[0] AS startNode
        ORDER BY startNode.tax_id
        LIMIT 100
        RETURN path AS path,
               [n IN nodes(path) | n.name] AS vendors,
               length(path) AS hop_count
        """
        with self.graph.driver.session() as session:
            result = session.run(query, min=min_cycle_length)
            return [record.data() for record in result]

    # ---- Pattern 3: Money Mule Ring Detection ----

    def detect_money_mule_rings(self, min_vendor_count=5):
        """Find bank accounts receiving payments from many vendors.

        A single account receiving from many vendors is a classic
        money mule ring indicator.

        Args:
            min_vendor_count: Minimum unique vendors to flag (default: 5)

        Returns:
            List of dicts with suspicious accounts
        """
        query = """
        MATCH (a:BankAccount)<-[p_paid:PAID_TO]-(p:Payment)-[:LINKED_TO]->(i:Invoice)
                          -[:ISSUED_BY]->(v:Vendor)
        WITH a, collect(DISTINCT v) AS vendors,
             sum(p.amount) AS total_received,
             count(DISTINCT v) AS unique_vendors,
             count(p) AS payment_count
        WHERE unique_vendors >= $min_vendors
        RETURN a.account_id,
               a.routing_number,
               a.bank_name,
               a.country,
               unique_vendors AS vendor_count,
               payment_count,
               total_received AS total_amount,
               [vendor IN vendors | vendor.name] AS vendor_names,
               [vendor IN vendors | vendor.tax_id] AS vendor_tax_ids
        ORDER BY unique_vendors DESC
        """
        with self.graph.driver.session() as session:
            result = session.run(query, min_vendors=min_vendor_count)
            return [record.data() for record in result]

    # ---- Pattern 4: Vendor Collusion Detection ----

    def detect_vendor_collusion(self, min_risk_score=2):
        """Find vendors sharing 2+ suspicious attribute types.

        Collusion indicators:
        - SHARED_ACCOUNT_WITH: share bank accounts
        - SHARED_LOCATION: same city and country
        - SHARED_ROUTING_PREFIX: same bank routing prefix

        A vendor sharing 3+ attribute types is high-confidence collusion.

        Args:
            min_risk_score: Minimum shared attribute types to flag (default: 2)

        Returns:
            List of dicts with risk-scored vendors
        """
        query = """
        MATCH (v:Vendor)
        OPTIONAL MATCH (v)-[:SHARED_ACCOUNT_WITH]->(v2)
        OPTIONAL MATCH (v)-[:SHARED_LOCATION]->(v3)
        OPTIONAL MATCH (v)-[:SHARED_ROUTING_PREFIX]->(v4)
        WITH v,
             collect(DISTINCT v2) AS shared_account_vendors,
             collect(DISTINCT v3) AS shared_location_vendors,
             collect(DISTINCT v4) AS shared_routing_vendors
        WITH v,
             size(shared_account_vendors) AS sc,
             size(shared_location_vendors) AS sl,
             size(shared_routing_vendors) AS sr,
             shared_account_vendors,
             shared_location_vendors,
             shared_routing_vendors
        WHERE (sc + sl + sr) >= $min_score AND (sc + sl + sr) > 0
        RETURN v.name AS vendor,
               v.tax_id,
               v.city,
               v.country,
               (sc + sl + sr) AS risk_score,
               [n IN shared_account_vendors + shared_location_vendors + shared_routing_vendors | n.name] AS related_vendors,
               [x IN range(1, sc) | 'shared_account'] +
               [x IN range(1, sl) | 'shared_location'] +
               [x IN range(1, sr) | 'shared_routing'] AS flags
        ORDER BY risk_score DESC
        """
        with self.graph.driver.session() as session:
            result = session.run(query, min_score=min_risk_score)
            return [record.data() for record in result]

    # ---- Pattern 5: Payment Chain Anomaly Detection ----

    def detect_payment_anomalies(self):
        """Find invoices approved by employees outside their department.

        Checks that the approver's department is appropriate for the
        invoice category (e.g., procurement invoices should be approved
        by finance or operations, not HR).

        Returns:
            List of dicts with anomalous approvals
        """
        query = """
        MATCH (inv:Invoice)<-[:LINKED_TO]-(p:Payment),
              (e:Employee)-[:APPROVED]->(p),
              (e)-[:WORKS_FOR]->(org:Organization)
        WITH inv, p, e, org,
             CASE
               WHEN inv.category = 'procurement' AND
                    e.department IN ['finance', 'operations', 'procurement']
                    THEN 'ok'
               WHEN inv.category = 'payroll' AND
                    e.department IN ['hr', 'finance']
                    THEN 'ok'
               WHEN inv.category = 'travel' AND
                    e.department IN ['operations', 'finance', 'hr']
                    THEN 'ok'
               WHEN inv.category = 'marketing' AND
                    e.department IN ['marketing', 'finance']
                    THEN 'ok'
               WHEN inv.category = 'consulting' AND
                    e.department IN ['finance', 'operations', 'procurement']
                    THEN 'ok'
               WHEN inv.category = 'services' AND
                    e.department IN ['finance', 'operations', 'procurement']
                    THEN 'ok'
               WHEN inv.category = 'supplies' AND
                    e.department IN ['operations', 'procurement', 'finance']
                    THEN 'ok'
               WHEN inv.category = 'maintenance' AND
                    e.department IN ['operations', 'procurement', 'finance']
                    THEN 'ok'
               WHEN inv.category = 'software' AND
                    e.department IN ['engineering', 'operations', 'finance']
                    THEN 'ok'
               ELSE 'ANOMALY'
             END AS approval_status
        WHERE approval_status = 'ANOMALY'
        RETURN inv.invoice_id,
               inv.amount,
               inv.category AS invoice_category,
               inv.vendor_name,
               inv.date AS invoice_date,
               e.name AS approver,
               e.employee_id AS approver_id,
               e.department AS approver_department,
               e.role AS approver_role,
               p.date AS payment_date
        ORDER BY p.date DESC
        """
        with self.graph.driver.session() as session:
            result = session.run(query)
            return [record.data() for record in result]

    # ---- Aggregate: Run All Patterns ----

    def detect_all(self):
        """Run all 5 detection patterns and return combined results.

        Returns:
            Dict with pattern name → results list
        """
        return {
            'duplicate_invoices': self.detect_duplicates(),
            'circular_schemes': self.detect_circular_schemes(),
            'money_mule_rings': self.detect_money_mule_rings(),
            'vendor_collusion': self.detect_vendor_collusion(),
            'payment_anomalies': self.detect_payment_anomalies(),
        }
