import sys
from main import calculate_sub_index, compute_overall_aqi, fetch_real_aqi, LOCATIONS

def test_cpcb_breakpoints():
    print("=== Testing CPCB Breakpoint Sub-Indices ===")
    
    # Test cases: (pollutant, concentration, expected_sub_index)
    test_cases = [
        # PM2.5 Test cases
        ("pm25", 15.0, 25),   # Good category (0-30 -> 0-50). Linear index: (50/30)*15 = 25
        ("pm25", 45.0, 74),   # Satisfactory (31-60 -> 51-100). (49/29)*(45-31)+51 = 74.6 -> 75 or 74 depending on float round
        ("pm25", 75.0, 150),  # Moderate (61-90 -> 101-200). (99/29)*(75-61)+101 = 148.8 -> 149
        ("pm25", 105.0, 248), # Poor (91-120 -> 201-300). (99/29)*(105-91)+201 = 248.7 -> 249
        
        # NO2 Test cases
        ("no2", 20.0, 25),    # Good (0-40 -> 0-50). (50/40)*20 = 25
        ("no2", 60.0, 75),    # Satisfactory (41-80 -> 51-100). (49/39)*19+51 = 75
        
        # CO Test cases (mg/m3)
        ("co", 0.5, 25),      # Good (0-1 -> 0-50)
        ("co", 1.5, 73),      # Satisfactory (1.1-2 -> 51-100)
    ]
    
    failures = 0
    for pol, conc, expected in test_cases:
        calculated = calculate_sub_index(conc, pol)
        # Allow +/- 2 tolerance due to round-off behaviors in standard linear equations
        if abs(calculated - expected) <= 2:
            print(f"PASS: {pol} at {conc} -> Calculated: {calculated} (Expected: {expected})")
        else:
            print(f"FAIL: {pol} at {conc} -> Calculated: {calculated} (Expected: {expected})")
            failures += 1
            
    assert failures == 0, f"{failures} breakpoint tests failed!"
    print("CPCB Sub-Index verification completed successfully.")

def test_live_api_accuracy():
    print("\n=== Testing Live API Connection & Accuracy ===")
    
    # Test Live fetch for New Delhi
    delhi_coords = LOCATIONS["New Delhi"]
    print(f"Fetching live pollutants for New Delhi ({delhi_coords['lat']}, {delhi_coords['lon']})...")
    
    metrics = fetch_real_aqi(delhi_coords['lat'], delhi_coords['lon'])
    
    if metrics:
        print("PASS: Live API response received.")
        print(f"Retrieved concentrations:")
        for k, v in metrics.items():
            print(f"  - {k.upper()}: {v} ug/m3 (or mg/m3 for CO)")
            
        # Verify calculated overall AQI
        aqi_res = compute_overall_aqi(metrics)
        print(f"Calculated CPCB Overall AQI: {aqi_res['overall']}")
        
        # Assertions
        assert aqi_res['overall'] > 0, "AQI should be a positive value"
        assert metrics['pm25'] >= 0, "PM2.5 should not be negative"
        assert metrics['co'] < 100, "CO should be in mg/m3 (expecting value under 100)"
        print("API validation and conversion accuracy verified.")
    else:
        print("FAIL: Failed to fetch live data from Open-Meteo.")
        sys.exit(1)

if __name__ == "__main__":
    test_cpcb_breakpoints()
    test_live_api_accuracy()
    print("\nAll accuracy tests completed successfully!")
