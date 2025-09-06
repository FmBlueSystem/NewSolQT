#!/usr/bin/env python3
"""
Add ALL missing columns that might appear in the codebase
"""

import sqlite3
import os

def add_all_missing_columns():
    db_path = "music_library.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} not found")
        return
    
    print("🔧 Adding all possible missing columns...")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get current columns
    cursor.execute("PRAGMA table_info(tracks)")
    existing_columns = {col[1] for col in cursor.fetchall()}
    
    # All possible columns that might be referenced in the codebase
    all_possible_columns = [
        'artwork_data TEXT',
        'artwork_path TEXT',
        'release_date TEXT',
        'track_number INTEGER',
        'disc_number INTEGER',
        'album_artist TEXT',
        'composer TEXT',
        'grouping TEXT',
        'artwork_url TEXT',
        'lyrics TEXT',
        'bitrate INTEGER',
        'total_tracks INTEGER',
        'total_discs INTEGER',
        'isrc TEXT',
        'catalog_number TEXT',
        'label TEXT',
        'copyright TEXT',
        'encoded_by TEXT',
        'encoder_settings TEXT',
        'replay_gain_track_gain REAL',
        'replay_gain_track_peak REAL',
        'replay_gain_album_gain REAL',
        'replay_gain_album_peak REAL',
        'musicbrainz_trackid TEXT',
        'musicbrainz_artistid TEXT',
        'musicbrainz_albumid TEXT',
        'musicbrainz_albumartistid TEXT',
        'musicbrainz_releasegroupid TEXT',
        'acoustid_id TEXT',
        'acoustid_fingerprint TEXT',
        'original_year INTEGER',
        'sort_title TEXT',
        'sort_artist TEXT',
        'sort_album TEXT',
        'sort_albumartist TEXT',
        'mood TEXT',
        'occasion TEXT',
        'quality TEXT',
        'tempo TEXT',
        'work TEXT',
        'movement TEXT',
        'movement_total INTEGER',
        'show_work_movement INTEGER',
        'compilation INTEGER',
        'gapless_playback INTEGER',
        'podcast INTEGER',
        'podcast_url TEXT',
        'podcast_description TEXT',
        'itunes_advisory INTEGER',
        'media_kind INTEGER'
    ]
    
    added_columns = []
    
    for column_def in all_possible_columns:
        column_name = column_def.split()[0]
        if column_name not in existing_columns:
            try:
                cursor.execute(f"ALTER TABLE tracks ADD COLUMN {column_def}")
                added_columns.append(column_name)
                print(f"✅ Added column: {column_name}")
            except Exception as e:
                print(f"⚠️ Could not add {column_name}: {e}")
    
    conn.commit()
    
    # Final count
    cursor.execute("SELECT COUNT(*) FROM pragma_table_info('tracks')")
    total_columns = cursor.fetchone()[0]
    
    conn.close()
    
    print(f"\n📊 Final Status:")
    print(f"  - Total columns now: {total_columns}")
    print(f"  - Added {len(added_columns)} new columns")
    
    if added_columns:
        print(f"  - New columns: {', '.join(added_columns)}")
    
    print("\n✅ All possible columns added!")

if __name__ == "__main__":
    add_all_missing_columns()