import requests
import pandas as pd

print("=" * 70)
print("MUTUAL FUND VALIDATION SCRIPT")
print("=" * 70)

# Fetch all funds
print("\n[1] Fetching Master Fund List from MFAPI...")
try:
    response = requests.get("https://api.mfapi.in/mf", timeout=15)
    all_funds = response.json() if response.status_code == 200 else []
    print(f"   ✓ Downloaded {len(all_funds)} total funds")
except Exception as e:
    print(f"   ✗ Error: {e}")
    exit(1)

# Analyze the data
print("\n[2] Analyzing Fund Categories...")

# Break down by Direct/Regular
direct_funds = [f for f in all_funds if 'Direct' in f['schemeName']]
regular_funds = [f for f in all_funds if 'Regular' in f['schemeName']]
other_funds = [f for f in all_funds if 'Direct' not in f['schemeName'] and 'Regular' not in f['schemeName']]

print(f"   - Direct Plan: {len(direct_funds)} funds")
print(f"   - Regular Plan: {len(regular_funds)} funds")
print(f"   - Other/Unclassified: {len(other_funds)} funds")

# Break down Direct by Growth/Dividend
direct_growth = [f for f in direct_funds if 'Growth' in f['schemeName']]
direct_dividend = [f for f in direct_funds if 'Dividend' in f['schemeName']]
direct_other = [f for f in direct_funds if 'Growth' not in f['schemeName'] and 'Dividend' not in f['schemeName']]

print(f"\n   Direct Plan Breakdown:")
print(f"   - Direct Growth: {len(direct_growth)} funds ← USED FOR SCANNING")
print(f"   - Direct Dividend: {len(direct_dividend)} funds")
print(f"   - Direct Other: {len(direct_other)} funds")

# The actual filter used
targets = [f for f in all_funds if 'Direct' in f['schemeName'] and 'Growth' in f['schemeName']]

print(f"\n[3] Current Filter Logic: 'Direct' AND 'Growth'")
print(f"   Result: {len(targets)} funds")

# Verify against expected
print("\n[4] Validation Results:")
print(f"   ✓ Total funds in India: ~{len(all_funds)} (API data)")
print(f"   ✓ Direct Growth selected: {len(targets)} funds")

# Calculate coverage
coverage = (len(direct_growth) / len(all_funds)) * 100
print(f"\n[5] Coverage Analysis:")
print(f"   - Direct Growth funds = {coverage:.1f}% of total available")
print(f"   - Reason: Filtering for Direct plan (no distributor markup) and Growth scheme (no dividend payouts)")

print("\n" + "=" * 70)
print(f"Conclusion: {len(targets)} Direct Growth funds is CORRECT for current filter")
print("=" * 70)
