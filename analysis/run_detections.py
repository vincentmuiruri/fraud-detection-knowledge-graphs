"""
run_detections.py — End-to-end fraud detection runner.

Usage:
    python analysis/run_detections.py

Steps:
    1. Generate dataset (if not already present)
    2. Load data into Neo4j
    3. Run all 5 fraud detection queries
    4. Save results to CSV
    5. Print summary statistics
"""

import json
import csv
import os
import sys
import argparse
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataset.generate import FraudDatasetGenerator
from graph.connection import FraudGraph
from graph.loader import FraudGraphLoader
from graph.queries import FraudQueries


def run_pipeline(output_dir='analysis/output', force_regenerate=False):
    """Run the complete detection pipeline.

    Args:
        output_dir: Where to save results
        force_regenerate: Re-generate dataset even if it exists
    """
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: Generate dataset
    print('=' * 60)
    print('STEP 1: Generating dataset')
    print('=' * 60)

    dataset_path = os.path.join(output_dir, 'data')
    if not os.path.exists(os.path.join(dataset_path, 'vendors.json')) or force_regenerate:
        gen = FraudDatasetGenerator(seed=42)
        actual_path = gen.save(dataset_path)
        print(f'Dataset generated at: {actual_path}')
    else:
        print(f'Dataset already exists at: {dataset_path}')

    # Load JSON files
    data = {}
    for name in ['vendors', 'invoices', 'payments', 'bank_accounts',
                  'employees', 'organizations', 'ground_truth']:
        with open(os.path.join(dataset_path, f'{name}.json')) as f:
            data[name] = json.load(f)

    print(f'Loaded: {len(data["vendors"])} vendors, '
          f'{len(data["invoices"])} invoices, '
          f'{len(data["payments"])} payments')
    print(f'Ground truth patterns: {len(data["ground_truth"])}')

    # Step 2: Load into Neo4j
    print()
    print('=' * 60)
    print('STEP 2: Loading data into Neo4j')
    print('=' * 60)

    try:
        graph = FraudGraph()
        graph.connect()
        print('Connected to Neo4j')

        # Check existing data
        try:
            info = graph.get_info()
            total_nodes = sum(info['nodes'].values())
            if total_nodes > 0:
                print(f'Existing graph: {total_nodes} nodes, '
                      f'{sum(info["relationships"].values())} relationships')
        except Exception:
            pass

        # Create constraints and load data
        print('Creating constraints...')
        graph.create_constraints()

        print('Loading entities and relationships...')
        loader = FraudGraphLoader(graph)
        loader.load_all(data)

        print('Building derived relationships...')
        loader.create_shared_account_relationships()
        loader.create_attribute_based_relationships()

        # Print graph stats
        info = graph.get_info()
        print()
        print('Graph statistics:')
        for label, count in sorted(info['nodes'].items(),
                                   key=lambda x: -x[1]):
            print(f'  {label}: {count} nodes')
        print()
        for rel, count in sorted(info['relationships'].items(),
                                 key=lambda x: -x[1]):
            print(f'  {rel}: {count} relationships')

    except Exception as e:
        print(f'ERROR: Could not connect to Neo4j: {e}')
        print('Make sure Neo4j is running (docker compose up -d)')
        raise

    # Step 3: Run detection queries
    print()
    print('=' * 60)
    print('STEP 3: Running fraud detection queries')
    print('=' * 60)

    queries = FraudQueries(graph)
    results = queries.detect_all()

    # Step 4: Save results
    results_path = os.path.join(output_dir, 'detection_results.json')
    with open(results_path, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f'Results saved to: {results_path}')

    # Step 5: Summary
    print()
    print('=' * 60)
    print('DETECTION RESULTS SUMMARY')
    print('=' * 60)

    for pattern, items in results.items():
        print(f'  {pattern}: {len(items)} findings')

    # Save summary to CSV for easy analysis
    csv_path = os.path.join(output_dir, 'detection_summary.csv')
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['pattern', 'count', 'timestamp'])
        for pattern, items in results.items():
            writer.writerow([pattern, len(items),
                             datetime.now().isoformat()])
    print(f'Summary saved to: {csv_path}')

    return results


def main():
    parser = argparse.ArgumentParser(
        description='Run fraud detection pipeline'
    )
    parser.add_argument('--output', '-o', default='analysis/output',
                        help='Output directory for results')
    parser.add_argument('--regenerate', action='store_true',
                        help='Force dataset regeneration')
    args = parser.parse_args()

    run_pipeline(args.output, args.regenerate)


if __name__ == '__main__':
    main()
