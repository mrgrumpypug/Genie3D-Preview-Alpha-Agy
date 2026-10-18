import sqlite3
import os

def initialize_db(db_path="brickgenius_graph.db"):
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    full_path = os.path.join(root_dir, db_path)
    
    print(f"Initializing Knowledge Graph Database at: {full_path}")
    conn = sqlite3.connect(full_path)
    cursor = conn.cursor()

    # Table 1: Part Geometry (Cached Bounding Boxes)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS LDraw_Parts (
        part_id TEXT PRIMARY KEY,
        name TEXT,
        bbox_min_x REAL, bbox_min_y REAL, bbox_min_z REAL,
        bbox_max_x REAL, bbox_max_y REAL, bbox_max_z REAL
    )
    ''')

    # Table 2: Model Build Steps (The DAG with Full 4x4 Affine Matrix & Color)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Build_Steps (
        step_id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_name TEXT,
        step_sequence INTEGER,
        part_id TEXT,
        color_code INTEGER,
        matrix_t_x REAL, matrix_t_y REAL, matrix_t_z REAL,
        matrix_r_00 REAL, matrix_r_01 REAL, matrix_r_02 REAL,
        matrix_r_10 REAL, matrix_r_11 REAL, matrix_r_12 REAL,
        matrix_r_20 REAL, matrix_r_21 REAL, matrix_r_22 REAL,
        is_snot BOOLEAN,
        FOREIGN KEY(part_id) REFERENCES LDraw_Parts(part_id)
    )
    ''')

    # Table 3: SNOT Technique Relationships
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS SNOT_Techniques (
        technique_id INTEGER PRIMARY KEY AUTOINCREMENT,
        base_step_id INTEGER,
        snot_step_id INTEGER,
        technique_type TEXT,
        FOREIGN KEY(base_step_id) REFERENCES Build_Steps(step_id),
        FOREIGN KEY(snot_step_id) REFERENCES Build_Steps(step_id)
    )
    ''')

    conn.commit()
    conn.close()
    print("Database schema successfully built with full 4x4 spatial matrices and color codes.")

if __name__ == "__main__":
    initialize_db()
