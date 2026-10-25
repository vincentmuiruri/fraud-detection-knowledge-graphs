# Dataset Schema

Synthetic financial transaction dataset for fraud detection testing.

## Entity Types

### Vendor
| Field | Type | Description |
|---|---|---|
| tax_id | string | Unique tax ID (primary key) |
| name | string | Company name |
| country | string | Two-letter country code |
| city | string | City name |
| organization | string | Parent org ID |

### Invoice
| Field | Type | Description |
|---|---|---|
| invoice_id | string | Unique invoice ID |
| vendor_tax_id | string | FK → Vendor.tax_id |
| vendor_name | string | Denormalized vendor name |
| amount | float | Invoice amount in USD |
| date | string | Invoice date (YYYY-MM-DD) |
| description | string | Invoice description |
| category | string | One of: procurement, payroll, services, consulting, travel, supplies, maintenance, software |

### Payment
| Field | Type | Description |
|---|---|---|
| payment_id | string | Unique payment ID |
| invoice_id | string | FK → Invoice.invoice_id |
| amount | float | Payment amount |
| date | string | Payment date |
| account_id | string | FK → BankAccount.account_id |
| approver_id | string | FK → Employee.employee_id |

### BankAccount
| Field | Type | Description |
|---|---|---|
| account_id | string | Unique account ID (primary key) |
| routing_number | string | Bank routing number |
| country | string | Two-letter country code |
| bank_name | string | Bank name |

### Employee
| Field | Type | Description |
|---|---|---|
| employee_id | string | Unique employee ID (primary key) |
| name | string | Full name |
| department | string | Department name |
| role | string | Job title |
| organization | string | Parent org ID |

### Organization
| Field | Type | Description |
|---|---|---|
| org_id | string | Unique org ID |
| name | string | Organization name |
| departments | list | List of department names |

## Relationship Types

| Relationship | Direction | Description |
|---|---|---|
| ISSUED_BY | Invoice → Vendor | Invoice was issued by this vendor |
| PAID_TO | Payment → BankAccount | Payment went to this account |
| LINKED_TO | Payment → Invoice | Payment is for this invoice |
| APPROVED | Employee → Payment | Employee approved this payment |
| WORKS_FOR | Employee → Organization | Employee works for this org |
| BELONGS_TO | Vendor → Organization | Vendor belongs to this org |
| SHARED_ACCOUNT_WITH | Vendor ↔ Vendor | **Derived:** Both vendors pay to same account |
| SHARED_LOCATION | Vendor ↔ Vendor | **Derived:** Same city and country |
| SHARED_ROUTING_PREFIX | Vendor ↔ Vendor | **Derived:** Shared bank routing prefix |

## Generated Statistics

| Metric | Default Value |
|---|---|
| Vendors | 100 |
| Invoices | 200 (base) + 20 (fraud) = 220 |
| Payments | 300 (base) + 31 (fraud) = 331 |
| Bank Accounts | 50 (+ 1 mule account) = 51 |
| Employees | 30 |
| Organizations | 5 |
| Fraud Patterns | 5 types, 20 total patterns |

## Fraud Patterns (Ground Truth)

### Pattern 1: Duplicate Invoices
12 pairs of near-identical invoices from same vendor, same amount, within 7 days.

### Pattern 2: Circular Invoice Ring
3 vendors in a closed loop, all paying to the same bank account.

### Pattern 3: Money Mule Ring
25 different vendors sending invoices to 1 shared bank account.

### Pattern 4: Vendor Collusion
4 vendors sharing same city/country AND bank routing prefix.

### Pattern 5: Payment Anomalies
3 cases where employees approved invoices outside their department's normal scope.
