#!/usr/bin/env python3
"""
Fix HAMMS table to match exact schema expected by analyzer
"""

import sqlite3
import os

def fix_hamms_schema_exact():
    db_path = "music_library.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} not found")
        return
    
    print("🔧 Recreating HAMMS table with exact expected schema...")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Drop existing table
    print("Dropping existing hamms_advanced table...")
    cursor.execute("DROP TABLE IF EXISTS hamms_advanced")
    
    # Create with EXACT schema from hamms_analyzer.py
    print("Creating hamms_advanced with exact expected schema...")
    cursor.execute('''
        CREATE TABLE hamms_advanced (
            track_id INTEGER PRIMARY KEY,
            file_id INTEGER,
            vector_12d TEXT,
            vector_pca TEXT,
            rhythmic_pattern TEXT,
            spectral_features TEXT,
            tempo_stability REAL,
            harmonic_complexity REAL,
            dynamic_range REAL,
            energy_curve TEXT,
            transition_points TEXT,
            genre_cluster INTEGER,
            ml_confidence REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE
        )
    ''')
    
    # Create exact indices expected
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_hamms_track_id ON hamms_advanced(track_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_hamms_file_id ON hamms_advanced(file_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_mix_track1 ON mix_compatibility(track1_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_mix_track2 ON mix_compatibility(track2_id)')
    
    conn.commit()
    
    # Verify schema
    cursor.execute("PRAGMA table_info(hamms_advanced)")
    columns = cursor.fetchall()
    
    print(f"✅ Recreated hamms_advanced with {len(columns)} columns:")
    for col in columns:
        print(f"  {col[1]} {col[2]}")
    
    conn.close()
    print("✅ HAMMS table schema fixed to exact specification")

if __name__ == "__main__":
    fix_hamms_schema_exact()