#!/usr/bin/env python3
"""
Create a complete database with ALL required tables and columns.
No fallbacks, no migrations - just the complete schema.
"""

import sqlite3
import os
from pathlib import Path

def create_complete_database():
    db_path = "music_library.db"
    
    print("🔨 Creating complete database from scratch...")
    
    # Delete existing database to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)
        print("✅ Removed old database")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute('PRAGMA foreign_keys = ON')
    
    # 1. Create tracks table with ALL columns
    cursor.execute('''
        CREATE TABLE tracks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT UNIQUE NOT NULL,
            title TEXT,
            artist TEXT,
            album TEXT,
            year INTEGER,
            genre TEXT,
            duration REAL,
            sample_rate INTEGER,
            bit_rate INTEGER,
            bitrate INTEGER,  -- Some code uses bitrate, some bit_rate
            channels INTEGER,
            bpm REAL,
            initial_key TEXT,
            energy_level INTEGER,
            date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_played TIMESTAMP,
            play_count INTEGER DEFAULT 0,
            rating INTEGER,
            color TEXT,
            comment TEXT,
            waveform_data TEXT,
            album_art BLOB,
            analyzed BOOLEAN DEFAULT 0,
            file_size INTEGER,
            file_modified TIMESTAMP,
            track_number INTEGER,
            disc_number INTEGER,
            album_artist TEXT,
            composer TEXT,
            grouping TEXT,
            artwork_url TEXT,
            lyrics TEXT
        )
    ''')
    print("✅ Created tracks table")
    
    # 2. Create hamms_advanced table with BOTH track_id and file_id
    cursor.execute('''
        CREATE TABLE hamms_advanced (
            track_id INTEGER PRIMARY KEY,
            file_id INTEGER,
            vector TEXT,
            vector_12d TEXT,
            vector_pca TEXT,
            rhythmic_pattern TEXT,
            spectral_features TEXT,
            metadata TEXT,
            tempo_stability REAL,
            harmonic_complexity REAL,
            dynamic_range REAL,
            ml_confidence REAL,
            energy_curve TEXT,
            transition_points TEXT,
            genre_cluster TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX idx_hamms_track_id ON hamms_advanced(track_id)')
    cursor.execute('CREATE INDEX idx_hamms_file_id ON hamms_advanced(file_id)')
    print("✅ Created hamms_advanced table")
    
    # 3. Create ai_analysis table with ALL columns
    cursor.execute('''
        CREATE TABLE ai_analysis (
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
            FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE
        )
    ''')
    print("✅ Created ai_analysis table")
    
    # 4. Create playlists table
    cursor.execute('''
        CREATE TABLE playlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP,
            cover_art BLOB,
            play_count INTEGER DEFAULT 0,
            is_smart BOOLEAN DEFAULT 0,
            parameters TEXT
        )
    ''')
    print("✅ Created playlists table")
    
    # 5. Create playlist_tracks table
    cursor.execute('''
        CREATE TABLE playlist_tracks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            playlist_id INTEGER NOT NULL,
            track_id INTEGER NOT NULL,
            position INTEGER NOT NULL,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            transition_score REAL,
            FOREIGN KEY (playlist_id) REFERENCES playlists(id) ON DELETE CASCADE,
            FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE,
            UNIQUE(playlist_id, position)
        )
    ''')
    print("✅ Created playlist_tracks table")
    
    # 6. Create mix_compatibility table
    cursor.execute('''
        CREATE TABLE mix_compatibility (
            track1_id INTEGER,
            track2_id INTEGER,
            compatibility_score REAL,
            harmonic_distance INTEGER,
            bpm_compatibility REAL,
            energy_compatibility REAL,
            optimal_transition TEXT,
            transition_type TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (track1_id, track2_id),
            FOREIGN KEY (track1_id) REFERENCES tracks(id) ON DELETE CASCADE,
            FOREIGN KEY (track2_id) REFERENCES tracks(id) ON DELETE CASCADE
        )
    ''')
    cursor.execute('CREATE INDEX idx_mix_track1 ON mix_compatibility(track1_id)')
    cursor.execute('CREATE INDEX idx_mix_track2 ON mix_compatibility(track2_id)')
    print("✅ Created mix_compatibility table")
    
    # 7. Create genre_clusters table
    cursor.execute('''
        CREATE TABLE genre_clusters (
            cluster_id INTEGER PRIMARY KEY,
            cluster_name TEXT,
            centroid_vector TEXT,
            member_count INTEGER,
            avg_bpm REAL,
            dominant_keys TEXT,
            energy_profile TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    print("✅ Created genre_clusters table")
    
    # 8. Create analysis_queue table
    cursor.execute('''
        CREATE TABLE analysis_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            track_id INTEGER NOT NULL,
            analysis_type TEXT NOT NULL,
            priority INTEGER DEFAULT 5,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            started_at TIMESTAMP,
            completed_at TIMESTAMP,
            error_message TEXT,
            FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE
        )
    ''')
    print("✅ Created analysis_queue table")
    
    # 9. Create user_preferences table
    cursor.execute('''
        CREATE TABLE user_preferences (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    print("✅ Created user_preferences table")
    
    # 10. Create cache_metadata table
    cursor.execute('''
        CREATE TABLE cache_metadata (
            cache_key TEXT PRIMARY KEY,
            cache_value TEXT,
            expires_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    print("✅ Created cache_metadata table")
    
    # Create indices for better performance
    cursor.execute('CREATE INDEX idx_tracks_artist ON tracks(artist)')
    cursor.execute('CREATE INDEX idx_tracks_album ON tracks(album)')
    cursor.execute('CREATE INDEX idx_tracks_genre ON tracks(genre)')
    cursor.execute('CREATE INDEX idx_tracks_bpm ON tracks(bpm)')
    cursor.execute('CREATE INDEX idx_tracks_key ON tracks(initial_key)')
    cursor.execute('CREATE INDEX idx_tracks_energy ON tracks(energy_level)')
    cursor.execute('CREATE INDEX idx_ai_analysis_genre ON ai_analysis(genre)')
    cursor.execute('CREATE INDEX idx_analysis_queue_status ON analysis_queue(status)')
    cursor.execute('CREATE INDEX idx_analysis_queue_track ON analysis_queue(track_id)')
    
    print("✅ Created all indices")
    
    # Commit all changes
    conn.commit()
    
    # Verify all tables were created
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    
    print("\n📊 Database created with tables:")
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM pragma_table_info('{table[0]}')")
        col_count = cursor.fetchone()[0]
        print(f"  - {table[0]}: {col_count} columns")
    
    conn.close()
    print("\n✅ Complete database created successfully!")

if __name__ == "__main__":
    create_complete_database()