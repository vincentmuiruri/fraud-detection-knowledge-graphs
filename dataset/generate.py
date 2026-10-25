"""
FraudDatasetGenerator — Generates a synthetic financial transaction dataset
with known fraud patterns injected for detection testing.

Dataset scope (~500 entities, ~2,000 relationships):
- 100 vendors, 200 invoices, 300 payments, 50 bank accounts
- 30 employees, 5 organizations
- 5 embedded fraud patterns with ground truth for validation

Usage:
    python dataset/generate.py --output dataset/output/

Output:
    vendors.json, invoices.json, payments.json, bank_accounts.json,
    employees.json, organizations.json, ground_truth.json
"""

import random
import json
import os
import argparse
from datetime import datetime, timedelta


class FraudDatasetGenerator:
    """Generates a synthetic financial transaction dataset with known
    fraud patterns injected for detection testing."""

    def __init__(self, num_vendors=100, num_employees=30, num_organizations=5,
                 seed=42):
        self.rng = random.Random(seed)
        self.num_vendors = num_vendors
        self.num_employees = num_employees
        self.num_organizations = num_organizations

        self.vendors = []
        self.employees = []
        self.organizations = []
        self.bank_accounts = []
        self.invoices = []
        self.payments = []
        self.fraud_patterns = []

    def generate_all(self):
        """Generate complete dataset and return as structured dicts."""
        self._generate_organizations()
        self._generate_vendors()
        self._generate_bank_accounts()
        self._generate_employees()
        self._generate_invoices()
        self._generate_payments()
        self._inject_fraud_patterns()
        return {
            'vendors': self.vendors,
            'invoices': self.invoices,
            'payments': self.payments,
            'bank_accounts': self.bank_accounts,
            'employees': self.employees,
            'organizations': self.organizations,
            'ground_truth': self.fraud_patterns,
        }

    # ---- Organization Generation ----

    def _generate_organizations(self):
        dept_names = [
            'engineering', 'finance', 'procurement', 'hr', 'operations',
            'marketing', 'legal', 'sales', 'research', 'customer_support',
        ]
        for i in range(self.num_organizations):
            num_depts = self.rng.randint(3, 7)
            org = {
                'org_id': f'ORG-{i+1:03d}',
                'name': f'Organization {i+1}',
                'departments': self.rng.sample(dept_names, num_depts),
            }
            self.organizations.append(org)

    # ---- Vendor Generation ----

    def _generate_vendors(self):
        company_prefixes = ['Alpha', 'Beta', 'Gamma', 'Delta', 'Epsilon',
                            'Zeta', 'Eta', 'Theta', 'Iota', 'Kappa']
        company_suffixes = ['Corp', 'LLC', 'Inc', 'Ltd', 'GmbH', 'AG',
                            'SRL', 'BV', 'GmbH', 'Pty']
        countries = ['US', 'UK', 'DE', 'FR', 'CA', 'IN', 'JP', 'AU']
        cities = {
            'US': ['New York', 'Chicago', 'Houston', 'Phoenix'],
            'UK': ['London', 'Manchester', 'Birmingham'],
            'DE': ['Berlin', 'Munich', 'Frankfurt'],
            'FR': ['Paris', 'Lyon', 'Marseille'],
            'CA': ['Toronto', 'Vancouver', 'Montreal'],
            'IN': ['Mumbai', 'Bangalore', 'Delhi'],
        }

        for i in range(self.num_vendors):
            country = self.rng.choice(list(cities.keys()))
            city = self.rng.choice(cities[country])
            vendor = {
                'tax_id': f'TAX-{self.rng.randint(100000000, 999999999)}',
                'name': f'{self.rng.choice(company_prefixes)} '
                        f'{self.rng.choice(company_suffixes)}',
                'country': country,
                'city': city,
                'organization': self.rng.choice(self.organizations)['org_id'],
            }
            self.vendors.append(vendor)

    # ---- Bank Account Generation ----

    def _generate_bank_accounts(self):
        banks = ['Chase', 'BoA', 'Wells Fargo', 'Citi', 'HSBC',
                 'Barclays', 'Deutsche Bank', 'BNP Paribas']
        countries = ['US', 'UK', 'DE', 'FR', 'CA']

        for i in range(50):
            country = self.rng.choice(countries)
            routing = f'{self.rng.randint(100, 999)}'  # 3-digit routing
            account = {
                'account_id': f'ACC-{i+1:04d}',
                'routing_number': routing,
                'country': country,
                'bank_name': self.rng.choice(banks),
            }
            self.bank_accounts.append(account)

    # ---- Employee Generation ----

    def _generate_employees(self):
        first_names = ['Alice', 'Bob', 'Carol', 'Dave', 'Eve', 'Frank',
                       'Grace', 'Henry', 'Ivy', 'Jack', 'Karen', 'Leo',
                       'Mona', 'Nate', 'Olivia', 'Paul', 'Quinn', 'Rose',
                       'Sam', 'Tina', 'Uma', 'Victor', 'Wendy', 'Xander',
                       'Yara', 'Zach', 'Anna', 'Ben', 'Clara', 'Dan']
        last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones',
                      'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez']

        org = self.rng.choice(self.organizations)
        departments = org['departments']

        for i in range(self.num_employees):
            employee = {
                'employee_id': f'EMP-{i+1:03d}',
                'name': f'{self.rng.choice(first_names)} '
                        f'{self.rng.choice(last_names)}',
                'department': self.rng.choice(departments),
                'role': self.rng.choice([
                    'analyst', 'manager', 'director', 'specialist',
                    'coordinator', 'lead',
                ]),
                'organization': org['org_id'],
            }
            self.employees.append(employee)

    # ---- Invoice Generation ----

    def _generate_invoices(self):
        categories = ['procurement', 'payroll', 'services', 'consulting',
                      'travel', 'supplies', 'maintenance', 'software']
        descriptions = [
            'Office supplies purchase', 'Software license renewal',
            'Consulting services', 'IT maintenance', 'Travel expenses',
            'Marketing campaign', 'Cloud infrastructure', 'Security audit',
            'Equipment purchase', 'Training program',
        ]

        base_date = datetime(2025, 1, 1)
        num_invoices = 200

        for i in range(num_invoices):
            vendor = self.rng.choice(self.vendors)
            invoice = {
                'invoice_id': f'INV-{i+1:05d}',
                'vendor_tax_id': vendor['tax_id'],
                'vendor_name': vendor['name'],
                'amount': round(self.rng.uniform(500, 15000), 2),
                'date': (base_date + timedelta(
                    days=self.rng.randint(0, 365))).strftime('%Y-%m-%d'),
                'description': self.rng.choice(descriptions),
                'category': self.rng.choice(categories),
            }
            self.invoices.append(invoice)

    # ---- Payment Generation ----

    def _generate_payments(self):
        base_date = datetime(2025, 1, 1)

        for i in range(300):
            invoice = self.rng.choice(self.invoices)
            account = self.rng.choice(self.bank_accounts)
            employee = self.rng.choice(self.employees)
            payment = {
                'payment_id': f'PAY-{i+1:05d}',
                'invoice_id': invoice['invoice_id'],
                'amount': invoice['amount'],
                'date': (base_date + timedelta(
                    days=self.rng.randint(30, 400))).strftime('%Y-%m-%d'),
                'account_id': account['account_id'],
                'approver_id': employee['employee_id'],
            }
            self.payments.append(payment)

    # ---- Fraud Pattern Injection ----

    def _inject_fraud_patterns(self):
        """Inject 5 fraud patterns with ground truth tracking."""

        # Pattern 1: Duplicate Invoice Pairs (12 pairs = 24 invoices)
        self._inject_duplicate_invoices()

        # Pattern 2: Circular Invoice Ring (3 vendors)
        self._inject_circular_ring()

        # Pattern 3: Money Mule Ring (25 vendors → 1 account)
        self._inject_money_mule_ring()

        # Pattern 4: Vendor Collusion Cluster (4 vendors)
        self._inject_vendor_collusion()

        # Pattern 5: Payment Chain Anomaly (3 cases)
        self._inject_payment_anomalies()

    def _inject_duplicate_invoices(self):
        """Inject 12 duplicate invoice pairs."""
        self.rng.shuffle(self.invoices)
        used_vendors = set()

        for i in range(12):
            orig = self.invoices[i]
            same_vendor_invoices = [
                inv for inv in self.invoices
                if inv['vendor_tax_id'] == orig['vendor_tax_id']
                and inv['invoice_id'] not in used_vendors
            ]

            if not same_vendor_invoices:
                continue

            template = self.rng.choice(same_vendor_invoices)
            days_offset = self.rng.randint(1, 7)
            invoice_date = datetime.strptime(template['date'], '%Y-%m-%d') + \
                timedelta(days=days_offset)

            new_invoice = {
                'invoice_id': f'INV-DUP-{i+1:03d}',
                'vendor_tax_id': template['vendor_tax_id'],
                'vendor_name': template['vendor_name'],
                'amount': template['amount'],
                'date': invoice_date.strftime('%Y-%m-%d'),
                'description': template['description'],
                'category': template['category'],
            }
            self.invoices.append(new_invoice)
            used_vendors.add(new_invoice['invoice_id'])

            # Create associated payment
            account = self.rng.choice(self.bank_accounts)
            employee = self.rng.choice(self.employees)
            pay_date = invoice_date + timedelta(days=self.rng.randint(1, 5))
            new_payment = {
                'payment_id': f'PAY-DUP-{i+1:03d}',
                'invoice_id': new_invoice['invoice_id'],
                'amount': template['amount'],
                'date': pay_date.strftime('%Y-%m-%d'),
                'account_id': account['account_id'],
                'approver_id': employee['employee_id'],
            }
            self.payments.append(new_payment)

            self.fraud_patterns.append({
                'pattern': 'duplicate_invoices',
                'pattern_id': i + 1,
                'invoices': [template['invoice_id'], new_invoice['invoice_id']],
                'vendor_tax_id': template['vendor_tax_id'],
                'amount': template['amount'],
                'description': f'Duplicate pair #{i+1}: '
                               f'{template["invoice_id"]} ↔ '
                               f'{new_invoice["invoice_id"]}',
            })

    def _inject_circular_ring(self):
        """Inject 1 circular invoice ring with 3 vendors."""
        # Pick 3 vendors
        ring_vendors = self.rng.sample(self.vendors, 3)
        ring_invoices = []
        shared_account = self.rng.choice(self.bank_accounts)
        days_offset = 0

        for i in range(3):
            inv_date = (datetime(2025, 6, 1) + timedelta(days=days_offset)).strftime('%Y-%m-%d')
            invoice = {
                'invoice_id': f'INV-RING-{i+1:03d}',
                'vendor_tax_id': ring_vendors[i]['tax_id'],
                'vendor_name': ring_vendors[i]['name'],
                'amount': round(self.rng.uniform(5000, 10000), 2),
                'date': inv_date,
                'description': 'Inter-company service fee',
                'category': 'services',
            }
            ring_invoices.append(invoice)
            self.invoices.append(invoice)

            payment = {
                'payment_id': f'PAY-RING-{i+1:03d}',
                'invoice_id': invoice['invoice_id'],
                'amount': invoice['amount'],
                'date': (datetime(2025, 6, 1) + timedelta(days=days_offset + 7)).strftime('%Y-%m-%d'),
                'account_id': shared_account['account_id'],
                'approver_id': self.rng.choice(self.employees)['employee_id'],
            }
            self.payments.append(payment)
            days_offset += 3

        self.fraud_patterns.append({
            'pattern': 'circular_schemes',
            'pattern_id': 1,
            'vendors': [v['tax_id'] for v in ring_vendors],
            'invoices': [inv['invoice_id'] for inv in ring_invoices],
            'shared_account': shared_account['account_id'],
            'description': f'Circular ring: ' +
                           ' → '.join([v['name'] for v in ring_vendors]),
        })

    def _inject_money_mule_ring(self):
        """Inject 1 money mule ring: 25 vendors → 1 shared account."""
        mule_vendors = self.rng.sample(self.vendors, 25)
        mule_account = {
            'account_id': f'ACC-MULE-001',
            'routing_number': '999',  # Suspicious routing
            'country': self.rng.choice(['US', 'UK']),
            'bank_name': self.rng.choice(['Chase', 'BoA']),
        }
        self.bank_accounts.append(mule_account)

        mule_invoices = []
        for i, vendor in enumerate(mule_vendors):
            invoice = {
                'invoice_id': f'INV-MULE-{i+1:03d}',
                'vendor_tax_id': vendor['tax_id'],
                'vendor_name': vendor['name'],
                'amount': round(self.rng.uniform(1000, 3000), 2),
                'date': (datetime(2025, 8, 1) + timedelta(days=i)).strftime('%Y-%m-%d'),
                'description': 'Miscellaneous services',
                'category': 'services',
            }
            mule_invoices.append(invoice)
            self.invoices.append(invoice)

            payment = {
                'payment_id': f'PAY-MULE-{i+1:03d}',
                'invoice_id': invoice['invoice_id'],
                'amount': invoice['amount'],
                'date': (datetime(2025, 8, 1) + timedelta(days=i + 5)).strftime('%Y-%m-%d'),
                'account_id': mule_account['account_id'],
                'approver_id': self.rng.choice(self.employees)['employee_id'],
            }
            self.payments.append(payment)

        self.fraud_patterns.append({
            'pattern': 'money_mule_rings',
            'pattern_id': 1,
            'vendors': [v['tax_id'] for v in mule_vendors],
            'invoices': [inv['invoice_id'] for inv in mule_invoices],
            'shared_account': mule_account['account_id'],
            'vendor_count': 25,
            'description': f'Money mule ring: 25 vendors → '
                           f'{mule_account["account_id"]}',
        })

    def _inject_vendor_collusion(self):
        """Inject 1 vendor collusion cluster: 4 vendors sharing address
        and bank routing prefix."""
        collusion_vendors = self.rng.sample(self.vendors, 4)
        # Set shared address
        shared_city = 'New York'
        shared_country = 'US'
        for v in collusion_vendors:
            v['city'] = shared_city
            v['country'] = shared_country

        # Set shared routing prefix (first 3 digits)
        shared_routing = '123'
        for i, v in enumerate(collusion_vendors):
            v['tax_id'] = f'TAX-{i + 100000000}'  # Unique tax IDs

        # Create invoices from these vendors with similar amounts
        base_amount = 7500.0
        for i, vendor in enumerate(collusion_vendors):
            invoice = {
                'invoice_id': f'INV-COLL-{i+1:03d}',
                'vendor_tax_id': vendor['tax_id'],
                'vendor_name': vendor['name'],
                'amount': base_amount + self.rng.uniform(-200, 200),
                'date': (datetime(2025, 9, 1) + timedelta(days=i*2)).strftime('%Y-%m-%d'),
                'description': 'Specialized consulting',
                'category': 'consulting',
            }
            self.invoices.append(invoice)

        self.fraud_patterns.append({
            'pattern': 'vendor_collusion',
            'pattern_id': 1,
            'vendors': [v['tax_id'] for v in collusion_vendors],
            'shared_address': {'city': shared_city, 'country': shared_country},
            'shared_routing_prefix': shared_routing,
            'description': f'Collusion cluster: ' +
                           ', '.join([v['name'] for v in collusion_vendors]),
        })

    def _inject_payment_anomalies(self):
        """Inject 3 anomalous payment chains where employees approved
        invoices outside their department."""
        # Pick employees from finance/operations
        approvers = [e for e in self.employees
                     if e['department'] in ['finance', 'operations']]
        if len(approvers) < 3:
            approvers = self.employees[:3]

        for i in range(3):
            approver = approvers[i]
            # Pick an invoice with a category that doesn't match the approver
            # Department
            mismatch_categories = {
                'finance': ['travel', 'marketing'],
                'operations': ['payroll', 'hr'],
            }
            valid_cats = mismatch_categories.get(
                approver['department'],
                ['travel', 'marketing', 'payroll']
            )
            target_cat = self.rng.choice(valid_cats)
            matching_invoices = [
                inv for inv in self.invoices
                if inv['category'] == target_cat
            ]
            if not matching_invoices:
                continue

            target_invoice = self.rng.choice(matching_invoices)
            payment = {
                'payment_id': f'PAY-ANOM-{i+1:03d}',
                'invoice_id': target_invoice['invoice_id'],
                'amount': target_invoice['amount'],
                'date': (datetime(2025, 10, 1) +
                         timedelta(days=self.rng.randint(0, 30))).strftime('%Y-%m-%d'),
                'account_id': self.rng.choice(self.bank_accounts)['account_id'],
                'approver_id': approver['employee_id'],
            }
            self.payments.append(payment)

            self.fraud_patterns.append({
                'pattern': 'payment_anomalies',
                'pattern_id': i + 1,
                'invoice_id': target_invoice['invoice_id'],
                'approver_id': approver['employee_id'],
                'approver_department': approver['department'],
                'invoice_category': target_cat,
                'description': f'Anomaly: {approver["name"]} ({approver["department"]}) '
                               f'approved {target_cat} invoice',
            })

    # ---- Persistence ----

    def save(self, output_dir='dataset/output'):
        """Save all generated data as JSON files."""
        os.makedirs(output_dir, exist_ok=True)
        data = self.generate_all()

        for name in ['vendors', 'invoices', 'payments', 'bank_accounts',
                      'employees', 'organizations', 'ground_truth']:
            path = os.path.join(output_dir, f'{name}.json')
            with open(path, 'w') as f:
                json.dump(data[name], f, indent=2, default=str)

        return os.path.abspath(output_dir)


def main():
    parser = argparse.ArgumentParser(
        description='Generate synthetic fraud detection dataset'
    )
    parser.add_argument('--output', '-o', default='dataset/output',
                        help='Output directory')
    parser.add_argument('--num-vendors', type=int, default=100)
    parser.add_argument('--num-employees', type=int, default=30)
    parser.add_argument('--seed', type=int, default=42,
                        help='Random seed for reproducibility')
    args = parser.parse_args()

    print(f'Generating dataset: {args.num_vendors} vendors, '
          f'{args.num_employees} employees, seed={args.seed}')

    gen = FraudDatasetGenerator(
        num_vendors=args.num_vendors,
        num_employees=args.num_employees,
        seed=args.seed,
    )
    output_dir = gen.save(args.output)
    data = gen.generate_all()

    print(f'Output: {output_dir}')
    print(f'  Vendors: {len(data["vendors"])}')
    print(f'  Invoices: {len(data["invoices"])}')
    print(f'  Payments: {len(data["payments"])}')
    print(f'  Bank Accounts: {len(data["bank_accounts"])}')
    print(f'  Employees: {len(data["employees"])}')
    print(f'  Organizations: {len(data["organizations"])}')
    print(f'  Fraud Patterns: {len(data["ground_truth"])}')

    for pattern in data['ground_truth']:
        print(f'    [{pattern["pattern"]}] {pattern["description"]}')


if __name__ == '__main__':
    main()
