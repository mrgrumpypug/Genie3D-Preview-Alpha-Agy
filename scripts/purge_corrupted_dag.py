# scripts/purge_corrupted_dag.py
import sqlite3
import gc

db_path = "brickgenius_graph.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("Purging corrupted primitive steps from Knowledge Graph...")
cursor.execute("DELETE FROM Build_Steps;")
cursor.execute("DELETE FROM SNOT_Techniques;")
conn.commit()
conn.close()

gc.collect()
print("Database flushed. Ready for clean Phase 15 ingestion.")
