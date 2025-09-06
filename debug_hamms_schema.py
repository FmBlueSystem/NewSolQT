#!/usr/bin/env python3
"""
Debug HAMMS schema validation
"""

import sqlite3

def debug_hamms_schema():
    db_path = "music_library.db"
    conn = sqlite3.connect(db_path)
    
    # Check if table exists
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='hamms_advanced'")
    table_exists = cursor.fetchone()
    print(f"Table exists: {bool(table_exists)}")
    
    if table_exists:
        # Get actual columns
        cursor = conn.execute("PRAGMA table_info(hamms_advanced)")
        columns = {col[1]: col[2] for col in cursor.fetchall()}
        print(f"Actual columns: {columns}")
        
        # Expected schema
        required_schema = {
            'track_id': 'INTEGER',
            'file_id': 'INTEGER', 
            'vector_12d': 'TEXT',
            'vector_pca': 'TEXT',
            'rhythmic_pattern': 'TEXT',
            'spectral_features': 'TEXT',
            'tempo_stability': 'REAL',
            'harmonic_complexity': 'REAL',
            'dynamic_range': 'REAL',
            'energy_curve': 'TEXT',
            'transition_points': 'TEXT',
            'genre_cluster': 'INTEGER',
            'ml_confidence': 'REAL',
            'created_at': 'TIMESTAMP'
        }
        
        print(f"Required schema: {required_schema}")
        
        # Check each column
        schema_valid = True
        for col_name, col_type in required_schema.items():
            if col_name not in columns:
                print(f"❌ Missing column: {col_name}")
                schema_valid = False
                continue
                
            db_type = columns[col_name].upper()
            expected_type = col_type.upper()
            type_valid = (db_type == expected_type or 
                         (expected_type == 'INTEGER' and db_type in ['INT', 'INTEGER']) or
                         (expected_type == 'REAL' and db_type in ['REAL', 'FLOAT', 'NUMERIC']) or
                         (expected_type == 'TEXT' and db_type in ['TEXT', 'VARCHAR', 'CHAR']) or
                         (expected_type == 'TIMESTAMP' and db_type in ['TIMESTAMP', 'DATETIME', 'TEXT']))
            
            status = "✅" if type_valid else "❌"
            print(f"{status} {col_name}: {db_type} (expected {expected_type}) - {'VALID' if type_valid else 'INVALID'}")
            
            if not type_valid:
                schema_valid = False
        
        print(f"\n🔍 Schema validation result: {'VALID' if schema_valid else 'INVALID'}")
    
    conn.close()

if __name__ == "__main__":
    debug_hamms_schema()