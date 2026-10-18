import sqlite3
import urllib.request
import os
import time

DB_PATH = "C:/BrickGenius/brickgenius_graph.db"
OMR_DIR = "C:/BrickGenius/datasets/omr_raw"

os.makedirs(OMR_DIR, exist_ok=True)

def download_missing_models():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Query models that are not downloaded but have a valid OMR URL
        cursor.execute("SELECT model_name, omr_url FROM Model_Taxonomy WHERE is_downloaded = 0 AND omr_url IS NOT NULL")
        missing_models = cursor.fetchall()
        
        print(f"[*] Found {len(missing_models)} models to download from OMR.")
        
        for model_name, omr_url in missing_models:
            file_path = os.path.join(OMR_DIR, model_name)
            
            if not os.path.exists(file_path):
                print(f"    -> Downloading: {model_name}...")
                try:
                    # Using a basic User-Agent to prevent 403 Forbidden errors
                    req = urllib.request.Request(omr_url, headers={'User-Agent': 'Mozilla/5.0'})
                    with urllib.request.urlopen(req, timeout=10) as response, open(file_path, 'wb') as out_file:
                        out_file.write(response.read())
                    
                    # Mark as downloaded in DB
                    cursor.execute("UPDATE Model_Taxonomy SET is_downloaded = 1 WHERE model_name = ?", (model_name,))
                    conn.commit()
                    
                    # Crucial 1.5 second sleep to avoid LDraw HTTP 429 Rate Limit
                    time.sleep(1.5) 
                except Exception as e:
                    print(f"    [!] Failed to download {model_name}: {e}")
            else:
                # File exists but DB was out of sync
                cursor.execute("UPDATE Model_Taxonomy SET is_downloaded = 1 WHERE model_name = ?", (model_name,))
                conn.commit()

        conn.close()
        print("[+] Bulk download complete.")
    except Exception as e:
        print(f"[!] Database error: {e}")

if __name__ == "__main__":
    download_missing_models()