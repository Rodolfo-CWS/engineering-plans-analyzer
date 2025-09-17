#!/usr/bin/env python3
"""
Test HSS regex patterns specifically
"""

import re

def test_hss_regex():
    """Test different regex patterns for HSS"""
    
    hss_text = "HSS 1.50 X 1.50 X 11GA (.120) X 3.00 -STL. TUBING"
    print(f"Text: {hss_text}")
    print()
    
    # Let's try different variations
    patterns = [
        r'hss\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+)\s*ga\s*\(\s*(\d+\.?\d*)\s*\)\s*x\s*(\d+\.?\d*)',
        r'hss\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+)\s*ga\s*\(([^)]+)\)\s*x\s*(\d+\.?\d*)',
        r'hss\s*(\d+\.?\d*)\s*x\s*(\d+\.?\d*)\s*x\s*(\d+)\s*ga\s*\(\s*(\.?\d+\.?\d*)\s*\)\s*x\s*(\d+\.?\d*)',
        r'HSS\s*(\d+\.?\d*)\s*X\s*(\d+\.?\d*)\s*X\s*(\d+)GA\s*\(\s*(\.?\d+\.?\d*)\s*\)\s*X\s*(\d+\.?\d*)',
        r'HSS\s+(\d+\.?\d*)\s+X\s+(\d+\.?\d*)\s+X\s+(\d+)GA\s+\(\s*(\.?\d+\.?\d*)\s*\)\s+X\s+(\d+\.?\d*)',
        r'(\d+\.?\d*)\s*X\s*(\d+\.?\d*)\s*X\s*(\d+)GA\s*\(\s*(\.?\d+\.?\d*)\s*\)\s*X\s*(\d+\.?\d*)',
    ]
    
    for i, pattern in enumerate(patterns, 1):
        print(f"Pattern {i}: {pattern}")
        match = re.search(pattern, hss_text, re.IGNORECASE)
        if match:
            print(f"   ✓ Match: {match.groups()}")
        else:
            print(f"   ✗ No match")
        print()

if __name__ == "__main__":
    test_hss_regex()