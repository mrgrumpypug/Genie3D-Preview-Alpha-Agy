import sqlite3
import os
import sys

sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from LDraw_Parser_and_Connectivity_Logic import LDrawParser

def populate_bounds():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    db_path = os.path.join(root_dir, "brickgenius_graph.db")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Grab all unique parts currently in the DAG database
    cursor.execute("SELECT DISTINCT part_id FROM Build_Steps")
    parts = [row[0] for row in cursor.fetchall()]
    
    parser = LDrawParser(ldraw_dir=os.path.join(root_dir, "ldraw"))
    cached_count = 0
    
    for part in parts:
        # Strip .dat for the parser argument
        base_part = part.replace('.dat', '')
        data = parser.parse_dat_file(base_part)
        
        if data:
            min_b, max_b = data["Bounding Box"]
            cursor.execute('''
                INSERT OR REPLACE INTO LDraw_Parts 
                (part_id, name, bbox_min_x, bbox_min_y, bbox_min_z, bbox_max_x, bbox_max_y, bbox_max_z)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (part, part, float(min_b[0]), float(min_b[1]), float(min_b[2]), float(max_b[0]), float(max_b[1]), float(max_b[2])))
            cached_count += 1
            
    conn.commit()
    conn.close()
    print(f"Successfully cached bounding boxes for {cached_count} unique parts in CPU RAM.")

if __name__ == "__main__":
    populate_bounds()
