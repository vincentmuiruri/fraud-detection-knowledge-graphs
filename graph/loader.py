"""
FraudGraphLoader — Load synthetic transaction data into Neo4j and build
relationships between entities.

Usage:
    from graph.loader import FraudGraphLoader

    loader = FraudGraphLoader(graph)
    loader.load_data(data)
    loader.create_shared_account_relationships()
    loader.create_attribute_based_relationships()
"""

import json
import os


class FraudGraphLoader:
    """Loads synthetic transaction data into Neo4j graph database."""

    def __init__(self, graph):
        """
        Args:
            graph: FraudGraph instance (connected)
        """
        self.graph = graph

    def load_all(self, data):
        """Load all entities and relationships from generated data.

        Args:
            data: Dict with keys: vendors, invoices, payments,
                  bank_accounts, employees, organizations
        """
        self._load_organizations(data['organizations'])
        self._load_vendors(data['vendors'])
        self._load_bank_accounts(data['bank_accounts'])
        self._load_employees(data['employees'])
        self._load_invoices(data['invoices'])
        self._load_payments(data['payments'])

    def _load_vendors(self, vendors):
        """Load vendors and connect them to organizations."""
        with self.graph.driver.session() as session:
            session.run("""
                UNWIND $data AS v
                MERGE (vendor:Vendor {tax_id: v.tax_id})
                SET vendor.name = v.name,
                    vendor.country = v.country,
                    vendor.city = v.city
                WITH vendor, v
                MATCH (org:Organization {org_id: v.organization})
                MERGE (vendor)-[:BELONGS_TO]->(org)
            """, data=vendors)

    def _load_bank_accounts(self, accounts):
        """Load bank accounts."""
        with self.graph.driver.session() as session:
            session.run("""
                UNWIND $data AS a
                MERGE (account:BankAccount {account_id: a.account_id})
                SET account.routing_number = a.routing_number,
                    account.country = a.country,
                    account.bank_name = a.bank_name
            """, data=accounts)

    def _load_employees(self, employees):
        """Load employees and connect to organizations."""
        with self.graph.driver.session() as session:
            session.run("""
                UNWIND $data AS e
                MERGE (employee:Employee {employee_id: e.employee_id})
                SET employee.name = e.name,
                    employee.department = e.department,
                    employee.role = e.role
                WITH employee, e
                MATCH (org:Organization {org_id: e.organization})
                MERGE (employee)-[:WORKS_FOR]->(org)
            """, data=employees)

    def _load_organizations(self, organizations):
        """Load organizations and departments."""
        with self.graph.driver.session() as session:
            session.run("""
                UNWIND $data AS o
                CREATE (org:Organization {org_id: o.org_id})
                SET org.name = o.name
                WITH org, o
                UNWIND o.departments AS dept
                CREATE (d:Department {name: dept})
                MERGE (org)-[:HAS_DEPARTMENT]->(d)
            """, data=organizations)

    def _load_invoices(self, invoices):
        """Load invoices and connect to vendors."""
        with self.graph.driver.session() as session:
            session.run("""
                UNWIND $data AS inv
                MERGE (vendor:Vendor {tax_id: inv.vendor_tax_id})
                MERGE (invoice:Invoice {invoice_id: inv.invoice_id})
                SET invoice.amount = inv.amount,
                    invoice.date = inv.date,
                    invoice.description = inv.description,
                    invoice.category = inv.category,
                    invoice.vendor_name = inv.vendor_name
                MERGE (invoice)-[:ISSUED_BY]->(vendor)
            """, data=invoices)

    def _load_payments(self, payments):
        """Load payments and connect to invoices, accounts, and employees."""
        with self.graph.driver.session() as session:
            session.run("""
                UNWIND $data AS pay
                MERGE (invoice:Invoice {invoice_id: pay.invoice_id})
                MERGE (account:BankAccount {account_id: pay.account_id})
                MERGE (employee:Employee {employee_id: pay.approver_id})
                MERGE (payment:Payment {payment_id: pay.payment_id})
                SET payment.amount = pay.amount,
                    payment.date = pay.date
                MERGE (payment)-[:LINKED_TO]->(invoice)
                MERGE (payment)-[:PAID_TO]->(account)
                MERGE (employee)-[:APPROVED]->(payment)
            """, data=payments)

    def create_shared_account_relationships(self):
        """Build relationships between vendors that share bank accounts.

        Path: Vendor ←ISSUED_BY─ Invoice ←LINKED_TO─ Payment →PAID_TO─ BankAccount
        This is a derived relationship — it doesn't exist in the source data
        but is essential for detecting money mule rings and circular schemes.
        """
        with self.graph.driver.session() as session:
            session.run("""
                MATCH (v1:Vendor)<-[:ISSUED_BY]-(i1:Invoice)<-[:LINKED_TO]-(p1:Payment)-[:PAID_TO]->(a:BankAccount)
                MATCH (v2:Vendor)<-[:ISSUED_BY]-(i2:Invoice)<-[:LINKED_TO]-(p2:Payment)-[:PAID_TO]->(a)
                WHERE id(v1) < id(v2)
                MERGE (v1)-[:SHARED_ACCOUNT_WITH]->(v2)
                ON CREATE SET v1.shared_account_count = 1,
                              v2.shared_account_count = 1
            """)

    def create_attribute_based_relationships(self):
        """Build relationships based on shared attributes for collusion detection.

        Creates:
        - SHARED_LOCATION: vendors in the same city and country
        - SHARED_ROUTING_PREFIX: vendors whose payments go to accounts
          sharing the same bank routing prefix (first 3 digits)
        """
        with self.graph.driver.session() as session:
            # Shared location
            session.run("""
                MATCH (v1:Vendor), (v2:Vendor)
                WHERE id(v1) < id(v2)
                  AND v1.city = v2.city
                  AND v1.country = v2.country
                MERGE (v1)-[:SHARED_LOCATION]->(v2)
            """)

            # Shared routing prefix
            session.run("""
                MATCH (v1:Vendor)<-[:ISSUED_BY]-(i1:Invoice)<-[:LINKED_TO]-(p1:Payment)-[:PAID_TO]->(a1:BankAccount)
                MATCH (v2:Vendor)<-[:ISSUED_BY]-(i2:Invoice)<-[:LINKED_TO]-(p2:Payment)-[:PAID_TO]->(a2:BankAccount)
                WHERE id(v1) < id(v2)
                  AND a1.account_id <> a2.account_id
                  AND substring(a1.routing_number, 0, 3) = substring(a2.routing_number, 0, 3)
                MERGE (v1)-[:SHARED_ROUTING_PREFIX]->(v2)
            """)
