#!/usr/bin/env python3
"""
Fix database schema inconsistencies
Ensures all required columns exist and fixes naming inconsistencies
"""

import sqlite3
import os

def fix_database_schema():
    db_path = "music_library.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} not found")
        return
    
    print("🔧 Fixing database schema...")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get current schema
    cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='hamms_advanced'")
    current_schema = cursor.fetchone()
    
    if current_schema:
        print("Current hamms_advanced table exists")
        
        # Check if we need to rename file_id to track_id
        cursor.execute("PRAGMA table_info(hamms_advanced)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        print(f"Current columns: {column_names}")
        
        # Create new table with all required columns
        print("Creating new hamms_advanced table with complete schema...")
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS hamms_advanced_new (
                track_id INTEGER PRIMARY KEY,
                file_id INTEGER,  -- Keep for compatibility
                vector TEXT,
                vector_12d TEXT,
                metadata TEXT,
                tempo_stability REAL,
                harmonic_complexity REAL,
                dynamic_range REAL,
                ml_confidence REAL,
                spectral_features TEXT,
                energy_curve TEXT,
                transition_points TEXT,
                genre_cluster TEXT,
                FOREIGN KEY (track_id) REFERENCES tracks(id)
            )
        """)
        
        # Copy existing data
        if 'track_id' in column_names:
            print("Copying data from old table (track_id exists)...")
            cursor.execute("""
                INSERT OR IGNORE INTO hamms_advanced_new (track_id, vector, metadata)
                SELECT track_id, vector, metadata FROM hamms_advanced
            """)
        elif 'file_id' in column_names:
            print("Copying data from old table (using file_id as track_id)...")
            cursor.execute("""
                INSERT OR IGNORE INTO hamms_advanced_new (track_id, file_id, vector, metadata)
                SELECT file_id, file_id, vector, metadata FROM hamms_advanced
            """)
        
        # Drop old table and rename new one
        cursor.execute("DROP TABLE hamms_advanced")
        cursor.execute("ALTER TABLE hamms_advanced_new RENAME TO hamms_advanced")
        
        # Create indices
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_hamms_track_id ON hamms_advanced(track_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_hamms_file_id ON hamms_advanced(file_id)")
        
        print("✅ hamms_advanced table schema fixed")
    
    # Check and fix other tables
    print("\nChecking other tables...")
    
    # Ensure ai_analysis table exists with correct schema
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_analysis (
            track_id INTEGER PRIMARY KEY,
            genre TEXT,
            subgenre TEXT,
            mood TEXT,
            energy_profile TEXT,
            structure TEXT,
            lyrics_context TEXT,
            similar_tracks TEXT,
            analysis_date TEXT,
            ai_version TEXT,
            language TEXT,
            explicit INTEGER,
            era TEXT,
            year_estimate INTEGER,
            tags TEXT,
            quality_metrics TEXT,
            context_tags TEXT,
            FOREIGN KEY (track_id) REFERENCES tracks(id)
        )
    """)
    print("✅ ai_analysis table verified")
    
    # Commit changes
    conn.commit()
    
    # Show final statistics
    cursor.execute("SELECT COUNT(*) FROM tracks")
    track_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM hamms_advanced")
    hamms_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM ai_analysis")
    ai_count = cursor.fetchone()[0]
    
    print("\n📊 Database Statistics:")
    print(f"  Tracks: {track_count}")
    print(f"  HAMMS analyses: {hamms_count}")
    print(f"  AI analyses: {ai_count}")
    
    conn.close()
    print("\n✅ Database schema fixed successfully!")

if __name__ == "__main__":
    fix_database_schema()