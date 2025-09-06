#!/usr/bin/env python3
"""
Import and analyze real audio files from a directory, saving tracks and HAMMS
to the project-local database (music_library.db).

Usage:
  PYTHONPATH=src python scripts/import_audio_dir.py /path/to/AudioDir [--limit N]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

import sqlite3

from database import MusicDatabase
from metadata_extractor import MetadataExtractor
from audio_analyzer_unified import UnifiedAudioAnalyzer
from hamms_analyzer import HAMMSAnalyzer
try:
    from ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI  # type: ignore
    _HAS_OPENAI = True
except Exception:
    MetadataEnrichmentOpenAI = None  # type: ignore
    _HAS_OPENAI = False


SUPPORTED_EXTS = {'.mp3', '.flac', '.m4a', '.aac', '.wav', '.ogg', '.aif', '.aiff'}


def find_audio_files(root: Path, limit: int | None = None) -> List[Path]:
    files: List[Path] = []
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS:
            files.append(p)
            if limit and len(files) >= limit:
                break
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('directory', type=str, help='Directory containing audio files')
    ap.add_argument('--limit', type=int, default=None, help='Limit number of files to import')
    args = ap.parse_args()

    root = Path(args.directory).expanduser()
    if not root.exists() or not root.is_dir():
        raise SystemExit(f"❌ Directory not found: {root}")

    files = find_audio_files(root, args.limit)
    if not files:
        raise SystemExit(f"❌ No audio files found under: {root}")

    print(f"📁 Found {len(files)} audio files to import from {root}")

    db = MusicDatabase()  # uses project-local DB
    analyzer = UnifiedAudioAnalyzer()
    hamms = HAMMSAnalyzer()  # same project-local DB

    imported = 0
    hamms_saved = 0
    ai_saved = 0

    for fp in files:
        try:
            print(f"\n🎵 Processing: {fp}")
            md = MetadataExtractor.extract_metadata(str(fp), with_pixmap=False)
            feats = analyzer.analyze_file(str(fp), md)
            complete = {**md, **feats}
            complete['file_path'] = str(fp)

            track_id = db.add_track(complete)
            if not track_id:
                # fetch existing id if upserted
                row = db.conn.execute('SELECT id FROM tracks WHERE file_path = ?', (str(fp),)).fetchone()
                track_id = row[0] if row else None
            if not track_id:
                print("   ⚠️ Could not persist track to DB; skipping HAMMS")
                continue
            imported += 1

            # Compute and save HAMMS
            vec = hamms.calculate_extended_vector(complete)
            meta = {
                'tempo_stability': complete.get('tempo_stability', 0.7),
                'harmonic_complexity': complete.get('harmonic_complexity', 0.5),
                'dynamic_range': complete.get('dynamic_range', 0.5),
                'energy_curve': complete.get('energy_curve', []),
                'transition_points': complete.get('transition_points', []),
                'genre_cluster': 0,
                'ml_confidence': 0.8,
            }
            if hamms.save_hamms_analysis(track_id, vec, meta):
                hamms_saved += 1
                print(f"   ✅ HAMMS saved (track_id={track_id})")
            else:
                print(f"   ❌ Failed to save HAMMS (track_id={track_id})")

            # Always run AI enrichment (OpenAI required; no fallback)
            try:
                # Try OpenAI first
                if _HAS_OPENAI:
                    enricher = MetadataEnrichmentOpenAI()  # raises if no API key
                    track_data = {
                        'title': complete.get('title'),
                        'artist': complete.get('artist'),
                        'album': complete.get('album'),
                        'year': complete.get('year'),
                        'duration': complete.get('duration'),
                        'file_path': str(fp),
                        'bpm': complete.get('bpm'),
                        'key': complete.get('key') or complete.get('initial_key'),
                        'energy': complete.get('energy'),
                    }
                    hamms_data = {
                        'bpm': complete.get('bpm'),
                        'key': complete.get('key') or complete.get('initial_key'),
                        'energy_level': complete.get('energy_level'),
                    }
                    enriched = enricher.enrich_track(track_data, hamms_data)
                    # Persist a compact mapping to ai_analysis
                    import json, sqlite3
                    conn = sqlite3.connect(str(db.db_path))
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO ai_analysis (
                            track_id, genre, subgenre, mood, energy_profile, structure,
                            lyrics_context, similar_tracks, analysis_date, ai_version,
                            language, explicit, era, year_estimate, tags,
                            quality_metrics, context_tags
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            track_id,
                            # genre fields
                            (enriched.get('genre') or {}).get('primary') if isinstance(enriched.get('genre'), dict) else enriched.get('genre'),
                            (enriched.get('genre') or {}).get('subgenre') if isinstance(enriched.get('genre'), dict) else None,
                            # mood
                            (enriched.get('mood_analysis') or {}).get('primary_mood') if isinstance(enriched.get('mood_analysis'), dict) else enriched.get('mood'),
                            json.dumps(enriched.get('energy_profile') or []),
                            json.dumps(enriched.get('structure') or []),
                            json.dumps(enriched.get('lyrics_analysis') or enriched.get('lyrics_context') or {}),
                            json.dumps(enriched.get('similar_tracks') or []),
                            __import__('datetime').datetime.now().isoformat(timespec='seconds'),
                            str((enriched.get('enrichment_metadata') or {}).get('version') or 'openai-2.0'),
                            (enriched.get('lyrics_analysis') or {}).get('language') if isinstance(enriched.get('lyrics_analysis'), dict) else None,
                            1 if ((enriched.get('lyrics_analysis') or {}).get('explicit_content') is True) else 0,
                            (enriched.get('context') or {}).get('era') if isinstance(enriched.get('context'), dict) else None,
                            enriched.get('year_estimate') or None,
                            json.dumps(enriched.get('tags') or []),
                            json.dumps(enriched.get('quality_score') or enriched.get('quality_metrics') or {}),
                            json.dumps(enriched.get('context_tags') or {}),
                        ),
                    )
                    conn.commit(); conn.close()
                    ai_saved += 1
                    print(f"   🤖✅ OpenAI enrichment saved (track_id={track_id})")
                else:
                    raise RuntimeError('OpenAI not available')
            except Exception as e:
                print(f"   ❌ OpenAI enrichment not executed: {e}")
                # Enrichment is mandatory: rollback this track and its HAMMS row
                import sqlite3
                conn = sqlite3.connect(str(db.db_path))
                try:
                    conn.execute('DELETE FROM hamms_advanced WHERE track_id = ?', (track_id,))
                    conn.execute('DELETE FROM tracks WHERE id = ?', (track_id,))
                    conn.commit()
                finally:
                    conn.close()
                imported -= 1
                hamms_saved -= 1
                print(f"   ⛔ Track removed due to missing AI enrichment (track_id={track_id})")
                continue

        except Exception as e:
            print(f"   ❌ Error processing {fp}: {e}")

    # Summary
    total_tracks = db.conn.execute('SELECT COUNT(*) FROM tracks').fetchone()[0]
    with_hamms = db.conn.execute('SELECT COUNT(*) FROM hamms_advanced WHERE vector_12d IS NOT NULL').fetchone()[0]
    print("\n✨ Import complete")
    print(f"   Imported tracks: {imported}")
    print(f"   HAMMS saved: {hamms_saved}")
    print(f"   AI enrichments saved: {ai_saved}")
    print(f"   DB totals -> tracks: {total_tracks}, hamms vectors: {with_hamms}")

    hamms.close()
    db.conn.close()


if __name__ == '__main__':
    main()
