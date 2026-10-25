"""
FraudGraph — Neo4j connection and graph management for fraud detection.

Usage:
    from graph.connection import FraudGraph

    graph = FraudGraph()
    graph.create_constraints()
    graph.load_data(data)
    graph.create_shared_account_relationships()
"""

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, AuthError
import os


class FraudGraph:
    """Manages the Neo4j connection for fraud detection."""

    def __init__(self, uri=None, user=None, password=None):
        self.uri = uri or os.environ.get('NEO4J_URI', 'bolt://localhost:7687')
        self.user = user or os.environ.get('NEO4J_USER', 'neo4j')
        self.password = password or os.environ.get('NEO4J_PASSWORD', 'password')
        self.driver = None

    def connect(self):
        """Establish Neo4j connection."""
        self.driver = GraphDatabase.driver(
            self.uri,
            auth=(self.user, self.password),
            max_connection_pool_size=50,
            connection_acquisition_timeout=30,
        )
        # Verify connection
        with self.driver.session() as session:
            session.run('RETURN 1')
        return self

    def close(self):
        """Close Neo4j connection."""
        if self.driver:
            self.driver.close()
            self.driver = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def create_constraints(self):
        """Create uniqueness constraints for efficient lookups."""
        with self.driver.session() as session:
            session.run("""
                CREATE CONSTRAINT vendor_tax_id IF NOT EXISTS
                FOR (v:Vendor) REQUIRE v.tax_id IS UNIQUE
            """)
            session.run("""
                CREATE CONSTRAINT invoice_id IF NOT EXISTS
                FOR (i:Invoice) REQUIRE i.invoice_id IS UNIQUE
            """)
            session.run("""
                CREATE CONSTRAINT account_id IF NOT EXISTS
                FOR (a:BankAccount) REQUIRE a.account_id IS UNIQUE
            """)
            session.run("""
                CREATE CONSTRAINT employee_id IF NOT EXISTS
                FOR (e:Employee) REQUIRE e.employee_id IS UNIQUE
            """)

    def drop_constraints(self):
        """Drop all constraints (for clean re-loads)."""
        with self.driver.session() as session:
            for constraint in [
                'vendor_tax_id', 'invoice_id', 'account_id', 'employee_id'
            ]:
                session.run(f'DROP CONSTRAINT {constraint} IF EXISTS')

    def get_info(self):
        """Get graph statistics."""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (n)
                RETURN labels(n)[0] AS label, count(n) AS node_count
                ORDER BY node_count DESC
            """)
            stats = {record['label']: record['node_count']
                     for record in result}

            rel_result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) AS type, count(r) AS count
                ORDER BY count DESC
            """)
            rel_stats = {record['type']: record['count']
                         for record in rel_result}

            return {'nodes': stats, 'relationships': rel_stats}
