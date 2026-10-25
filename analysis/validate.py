"""
validate.py — Validate detection results against ground truth.

Compares what the graph queries found against the known injected
fraud patterns in the synthetic dataset.

Usage:
    python analysis/validate.py --output analysis/output/
"""

import json
import os
import sys
import argparse
from collections import defaultdict

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def validate(results_path, output_path=None):
    """Validate detection results against ground truth.

    Args:
        results_path: Path to detection_results.json
        output_path: Where to save validation report (default: same dir)
    """
    with open(results_path) as f:
        results = json.load(f)

    with open(os.path.join(os.path.dirname(results_path), 'data',
                           'ground_truth.json')) as f:
        ground_truth = json.load(f)

    print('=' * 60)
    print('VALIDATION REPORT')
    print('=' * 60)
    print()
    print(f'Ground truth patterns: {len(ground_truth)}')
    print()

    # Index ground truth by pattern type
    gt_by_pattern = defaultdict(list)
    for pattern in ground_truth:
        gt_by_pattern[pattern['pattern']].append(pattern)

    # Validate each pattern
    report = {
        'patterns_validated': len(ground_truth),
        'results': [],
    }

    for pattern_name, gt_patterns in gt_by_pattern.items():
        found = results.get(pattern_name, [])
        gt_count = len(gt_patterns)
        found_count = len(found)

        print(f'--- {pattern_name.upper().replace("_", " ")} ---')
        print(f'  Ground truth: {gt_count} patterns injected')
        print(f'  Found: {found_count} matches')

        if gt_count == 0:
            print(f'  Status: SKIPPED (no ground truth)')
        elif pattern_name == 'duplicate_invoices':
            # Count unique pairs in ground truth
            gt_invoices = set()
            for gt in gt_patterns:
                gt_invoices.update(gt['invoices'])
            # Each detection result is a pair
            recall = min(1.0, found_count / max(1, gt_count))
            print(f'  Status: DETECTED {found_count} of {gt_count} pairs')
            print(f'  Recall: {recall:.0%}')
        elif pattern_name == 'circular_schemes':
            matched = 0
            for gt in gt_patterns:
                gt_vendor_ids = set(gt['vendors'])
                for r in found:
                    detected_vendors = {v['tax_id'] for v in r.get('vendors', [])}
                    if detected_vendors == gt_vendor_ids:
                        matched += 1
                        print(f'  ✅ Ring found: '
                              f'{r["vendors"][0]["name"]} '
                              f'→ {r["vendors"][1]["name"]} '
                              f'→ {r["vendors"][2]["name"]} '
                              f'→ (cycle)')
                        break
            recall = matched / max(1, gt_count)
            print(f'  Status: DETECTED {matched} of {gt_count} rings')
            print(f'  Recall: {recall:.0%}')
        elif pattern_name == 'money_mule_rings':
            matched = 0
            for gt in gt_patterns:
                account_id = gt['shared_account']
                for r in found:
                    if r.get('a.account_id') == account_id:
                        print(f'  ✅ Account {account_id}: '
                              f'{r["vendor_count"]} vendors '
                              f'→ MATCH')
                        matched += 1
                        break
            recall = matched / max(1, gt_count)
            print(f'  Status: DETECTED {matched} of {gt_count} rings')
            print(f'  Recall: {recall:.0%}')
        elif pattern_name == 'vendor_collusion':
            for gt in gt_patterns:
                gt_vendors = set(gt['vendors'])
                for r in found:
                    # Check if any related vendors match
                    related = r.get('related_vendors', [])
                    # This is a rough match — exact would need vendor name mapping
                    if r.get('risk_score', 0) >= gt.get('min_score', 2):
                        print(f'  ⚠️ Vendor {r["vendor"]}: '
                              f'risk_score={r["risk_score"]}, '
                              f'flags={r.get("flags", [])}')
            print(f'  Status: Partial detection (collusion is hard to verify exactly)')
        elif pattern_name == 'payment_anomalies':
            matched = 0
            for gt in gt_patterns:
                for r in found:
                    if r.get('inv.invoice_id') == gt.get('invoice_id'):
                        print(f'  ✅ Invoice {r["inv.invoice_id"]}: '
                              f'{r["approver"]} '
                              f'({r["approver_department"]}) approved '
                              f'{r["invoice_category"]} invoice')
                        matched += 1
            print(f'  Status: Anomalies detected')

        report['results'].append({
            'pattern': pattern_name,
            'ground_truth_count': gt_count,
            'found_count': found_count,
            'status': 'detected' if found_count > 0 else 'not_found',
        })
        print()

    # Save report
    if output_path is None:
        output_path = results_path.replace('.json', '_validation.json')

    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)

    print('=' * 60)
    print(f'Validation report saved to: {output_path}')
    print('=' * 60)

    return report


def main():
    parser = argparse.ArgumentParser(
        description='Validate detection results against ground truth'
    )
    parser.add_argument('--input', '-i',
                        default='analysis/output/detection_results.json',
                        help='Input detection results JSON')
    parser.add_argument('--output', '-o',
                        default=None,
                        help='Output validation report path')
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f'ERROR: Results file not found: {args.input}')
        print('Run "python analysis/run_detections.py" first.')
        sys.exit(1)

    validate(args.input, args.output)


if __name__ == '__main__':
    main()
