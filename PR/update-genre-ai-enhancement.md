# PR: IA de Género — Modo Estricto, Normalización y Escritura de Tags

## Resumen
Este PR convierte la detección/mejora de metadatos por IA en un componente obligatorio durante la importación, elimina fallbacks silenciosos, normaliza géneros (especial foco en Disco/Dance vs Pop), y escribe género/subgénero/mood directamente en el archivo de audio. Además corrige UI/UX (spinner, toasts), añade acciones de lote, y garantiza el esquema de BD requerido por el Viewer.

## Cambios principales
- IA obligatoria en importación (sin fallback):
  - Si falla OpenAI o falta `OPENAI_API_KEY` → diálogo crítico y tarjeta queda en "AI failed"; el usuario debe resolver.
  - Archivo: `src/music_player.py` (`_on_background_analysis_finished`, `add_audio_files`, `run_openai_enrichment_async`).
- Escritura de tags (siempre sobrescribe el género del archivo):
  - `GENRE`/`TCON`/`©gen`, `SUBGENRE` y `MOOD` (freeform en MP4). Archivo: `src/utils/tag_writer.py`.
- Normalización de género (consistencia y taxonomía controlada):
  - Prompt actualizado y normalización al persistir: `Pop Disco`→`Disco`, `Dance Pop`→`Dance`, `rnb/rhythm and blues`→`R&B`, `Soft rock`→`Soft Rock`.
  - Reglas Disco vs Pop para late-70s/early-80s (110–135 BPM, 4/4, boogie/strings). Archivo: `src/ai_analysis/metadata_enrichment_openai.py`.
- Acciones UI añadidas:
  - Tarjeta: "Re-run AI Metadata Enrichment" (reintento por pista).
  - Menú Tools: "Re-run AI Enrichment (Library)" (lote con progreso y resumen).
- Sin rellenos automáticos ni carátulas por defecto:
  - Eliminado parseo Título/Artista desde filename y carátula externa/generada. Archivos: `src/music_player.py`, `src/metadata_extractor.py`.
- Esquema BD garantizado (al iniciar DB nueva):
  - `tracks` con `date_added` y campos usados por la UI, `ai_analysis` con columnas de enriquecimiento. Archivo: `src/database.py`.
- UX/Estabilidad:
  - Spinner animado en estado "AI enriching…".
  - Fix de `QTimer` en toasts (evita callback sobre QLabel destruido).
  - Splash circular (no rectangular).
  - Strict en otras áreas: Next Compatible sin secuencial de respaldo; VU meter no simula sin audio probe; analytics de género usa solo `ai_analysis`.

## Archivos tocados
- `src/ai_analysis/metadata_enrichment_openai.py` (prompt + normalización + persistencia)
- `src/music_player.py` (flujo importación, escritura de tags, UI estados, batch enrichment, strict next/ VU)
- `src/utils/tag_writer.py` (nuevo)
- `src/metadata_extractor.py` (sin carátulas fallback)
- `src/database.py` (creación garantizada de `tracks` y `ai_analysis` + migraciones idempotentes)
- `src/analytics/metrics.py` (distribución por AI estricta)
- `src/main.py` (splash circular)
- `src/app.py` (preflight estricto informativo)

## Detalles de Normalización
- Taxonomía controlada para `genre.primary` (House, Techno, Trance, Dance, Disco, Post-disco, Boogie, Funk, Soul, R&B, Pop, Rock, Soft Rock, New Wave, Synthpop, Reggaeton, Latin, Afrobeat, Jazz, Classical, etc.).
- Reglas:
  - `Pop Disco` / `Disco Pop` → primary `Disco` (subgénero puede reflejar híbrido).
  - `Dance Pop` → primary `Dance`.
  - `rnb` / `rhythm and blues` → `R&B`.
  - `soft rock` / `softrock` → `Soft Rock`.
  - Si subgénero contiene `post-disco`/`boogie`/`disco` → forzar primary `Disco`.

## Esquema BD
- `tracks`: incluye `date_added`, `comment`, `label`, `play_count`, `rating`, `last_modified`, y campos de features (`danceability`, `valence`, `acousticness`, `instrumentalness`, `tempo_stability`).
- `ai_analysis` (creación garantizada): `track_id` (PK/FOREIGN KEY), `genre`, `subgenre`, `mood`, `era`, `year_estimate`, `tags`, `quality_metrics`, `context_tags`, `language`, `explicit`, `structure`, `energy_profile`, `similar_tracks`, `ai_version`, `analysis_date`.

## Cómo probar
1) Arranque limpio y dependencias:
```
rm -f music_library.db music_library.db-wal music_library.db-shm
source venv/bin/activate
python -m pip install -r requirements.txt
```
2) Ejecutar con IA (sin caché):
```
OPENAI_API_KEY=TU_API AI_CACHE_RESULTS=0 ENV=dev PYTHONPATH=src python src/main.py
```
3) Importar un par de temas:
- Ver "AI enriching…" → "AI updated"; si falla, diálogo crítico con causa.
- Ver en Metadata Viewer: "AI Genre/Subgenre/Mood" poblados.
- Ver tag de género sobrescrito en archivo (editor de tags externo).
4) Lote (opcional): Tools → "Re-run AI Enrichment (Library)" (ver progreso y conteo ok/fail).

## Criterios de Aceptación
- Importación falla visiblemente si falta IA (sin continuar en silencio).
- Género primario se ajusta a la taxonomía y normas (Disco vs Pop conforme a BPM/era/rasgos musicales).
- Tags en archivo: `GENRE` actualizado; `SUBGENRE` y `MOOD` escritos; no se tocan campos MixedInKey (`INITIALKEY`, `ENERGY`, `COMMENT`).
- Viewer sin errores de esquema con DB nueva.
- Acciones de reintento disponibles (tarjeta y Tools) y muestran estado.

## Riesgos y Mitigaciones
- Dependencia de red/OPENAI_API_KEY: bloqueamos acciones y guiamos al usuario con mensajes claros.
- Clasificaciones híbridas: normalización + reglas en prompt y persistencia reducen drift; se puede extender mapeo fácilmente.
- Escritura de tags en archivos de solo lectura: mostramos error; el usuario debe mover/ajustar permisos.

## Métricas/QA sugeridas
- Spot-check de 20 temas late-70s/80s: tasa de `Disco/Post-disco/Boogie` correcta ≥ 90%.
- Verificación de escritura de tags en MP3/FLAC/M4A.
- Ensayo de reintento en lote (≥10 pistas) con conexiones inestables: UI no queda colgada y muestra conteos correctos.

## Deshacer (rollback)
- Revertir `src/ai_analysis/metadata_enrichment_openai.py`, `src/music_player.py`, `src/utils/tag_writer.py`, `src/metadata_extractor.py`, `src/database.py`, `src/analytics/metrics.py`, `src/main.py`, `src/app.py` a la versión previa.
- Borrar `music_library.db*` para restaurar esquema anterior si fuera necesario.

## Trabajo futuro (no bloqueante)
- Banner de estado IA persistente (API key/paquete/DB/red) con botón "Revalidar" y tooltips.
- Herramienta de auditoría de normalización (reportar inconsistencias y proponer fixes).
- Afinar taxonomía (p.ej., Italo‑Disco, Hi‑NRG) y reglas por década/país.

***

> Nota: este PR respeta la regla de oro del proyecto: modo estricto, sin fallbacks. Si algo falla, se informa al usuario y se bloquea la acción.

