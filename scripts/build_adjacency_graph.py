import sqlite3
import os
import math
import gc

def build_adjacency():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    db_path = os.path.join(root_dir, "brickgenius_graph.db")
    
    if not os.path.exists(db_path):
        print("Database not found.")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Find all models that actually utilize SNOT techniques
    cursor.execute("SELECT DISTINCT model_name FROM Build_Steps WHERE is_snot = 1")
    models_with_snot = [row[0] for row in cursor.fetchall()]

    total_relationships = 0

    for model in models_with_snot:
        cursor.execute("""
            SELECT b.step_id, b.matrix_t_x, b.matrix_t_y, b.matrix_t_z, b.is_snot,
                   p.bbox_min_x, p.bbox_max_x, p.bbox_min_y, p.bbox_max_y, p.bbox_min_z, p.bbox_max_z
            FROM Build_Steps b
            LEFT JOIN LDraw_Parts p ON b.part_id = p.part_id
            WHERE b.model_name = ?
        """, (model,))
        steps = cursor.fetchall()

        snot_steps = [s for s in steps if s[4]]
        standard_steps = [s for s in steps if not s[4]]

        for snot in snot_steps:
            snot_id, sx, sy, sz = snot[0], snot[1], snot[2], snot[3]
            # Calculate an approximate collision radius from bounding box limits (fallback to 20 LDraw units)
            snot_rad = max(abs(snot[6]-snot[5]), 20) if snot[5] is not None else 20

            for std in standard_steps:
                std_id, tx, ty, tz = std[0], std[1], std[2], std[3]
                std_rad = max(abs(std[6]-std[5]), 20) if std[5] is not None else 20

                # Euclidean distance between part origins
                dist = math.sqrt((sx-tx)**2 + (sy-ty)**2 + (sz-tz)**2)

                # If the distance is within 75% of their combined bounding radii, they are physically connected
                if dist < (snot_rad + std_rad) * 0.75:
                    cursor.execute('''
                        INSERT INTO SNOT_Techniques (base_step_id, snot_step_id, technique_type)
                        VALUES (?, ?, ?)
                    ''', (std_id, snot_id, "lateral_adjacency"))
                    total_relationships += 1

    conn.commit()
    conn.close()
    
    print(f"--- Knowledge Graph Edges Built ---")
    print(f"Identified and mapped {total_relationships} SNOT anchor relationships across {len(models_with_snot)} models.")
    
    # Enforce VRAM/Memory hygiene
    gc.collect()

if __name__ == "__main__":
    build_adjacency()
