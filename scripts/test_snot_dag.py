import os
import sys
import numpy as np

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from LEGO_Builder_DAG_Scraper import InstructionDAGScraper

def run_snot_validation():
    test_file = "test_snot.ldr"
    
    # Generate a synthetic .ldr with 1 standard brick and 1 sideways plate
    with open(test_file, "w") as f:
        f.write("0 Name: test_snot.ldr\n")
        f.write("0 Author: BrickGenius Engine Test\n")
        
        f.write("0 STEP\n")
        # Standard 3001.dat (2x4 brick) - standard Y-up (0, -1, 0) in LDraw space
        f.write("1 16 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat\n")
        
        f.write("0 STEP\n")
        # Sideways plate 3022.dat (2x2 plate) - rotated 90 degrees around X-axis
        f.write("1 4 0 -24 -10 1 0 0 0 0 -1 0 1 0 3022.dat\n")
    
    print(f"Generated synthetic test instruction: {test_file}")
    
    scraper = InstructionDAGScraper()
    dag = scraper.parse_ldr_instructions(test_file)
    
    print("\n--- DAG Verification Results ---")
    if dag:
        for node in dag:
            snot_status = "SNOT FLAGGED" if node["snot_flagged"] else "Standard"
            print(f"Step {node['step']} | Part {node['part_id']} | {snot_status}")
            print(f"Transformation Matrix:\n{node['matrix']}\n")
    else:
        print("Error: DAG Scraper failed to parse the test file.")

if __name__ == "__main__":
    run_snot_validation()
