---BEGIN_PR_TITLE---
fix(hamms): integrate MixedInKey data validation and normalization pipeline
---END_PR_TITLE---

---BEGIN_PR_BODY---
### Resumen
Implementación de pipeline de validación y normalización para datos pre-analizados de MixedInKey, asegurando que HAMMS respete el análisis profesional existente y solo calcule cuando sea necesario.

### Contexto y Motivación
- **Problema actual:** La app recalcula BPM/Key/Energy aunque los archivos ya tienen análisis profesional de MixedInKey, causando inconsistencias y pérdida de tiempo (30s por track innecesarios).
- **Valor de negocio:** Respetar inversión del usuario en MixedInKey ($58 USD), usar datos profesionales precisos, reducir tiempo de importación de 30s a <1s por track con MixedInKey.

### Alcance
**Incluye (IN):**
- Detección de tags MixedInKey en archivos (INITIALKEY, ENERGYLEVEL, BPM)
- Normalización de métricas MixedInKey a formato HAMMS
- Validación de rangos y conversión Camelot→Musical
- Skip de cálculo cuando MixedInKey presente
- Mapeo correcto de escalas (Energy 1-10 → 0.0-1.0)

**Excluye (OUT):**
- Modificación de archivos originales
- Recálculo de datos MixedInKey existentes
- Cambios en UI/frontend
- Modificación del análisis de IA

### Cambios Técnicos
- **Módulos/archivos clave:**
  - `src/audio_analyzer_mixedinkey.py` - Detector de MixedInKey
  - `src/hamms_analyzer.py` - Método `normalize_mixedinkey_data()`
  - `src/metadata_extractor.py` - Extracción de tags MixedInKey
  - `src/database.py` - Campo `analysis_source` en tabla tracks

- **Esquemas modificados:**
  - Tabla `tracks`: nuevo campo `analysis_source` (VARCHAR 50) - valores: 'mixedinkey', 'hamms', 'manual'
  - Tabla `hamms_advanced`: campo `source_confidence` (REAL) - 0.95 para MixedInKey, 0.7 para calculado

- **Conversiones implementadas:**
  ```python
  # MixedInKey → HAMMS
  BPM: float(tag) → validar 60-200 → ajustar half/double time
  INITIALKEY: "8A" → {'camelot': '8A', 'key': 'Am'}
  ENERGYLEVEL: int(1-10) → float(0.1-1.0)
  ```

### Criterios de Aceptación
- [ ] Detección correcta de tags MixedInKey en 100% archivos pre-analizados
- [ ] Tiempo importación <1s para archivos con MixedInKey (vs 30s sin)
- [ ] Conversión correcta Camelot→Musical (24 keys del wheel)
- [ ] Energy normalizado mantiene proporcionalidad (7/10 → 0.7)
- [ ] BPM half-time/double-time detectado y corregido automáticamente

### Pruebas
- **Unitarias:**
  - `test_mixedinkey_detection.py` - Detecta tags en MP3/FLAC
  - `test_camelot_conversion.py` - Mapeo bidireccional completo
  - `test_energy_normalization.py` - Escala 1-10 → 0.0-1.0

- **Integración:**
  - `test_mixedinkey_pipeline.py` - Flujo completo MixedInKey→HAMMS→DB
  
- **Datos de prueba:**
  ```python
  # Archivo CON MixedInKey
  "Break Machine - Street Dance.flac"
  # Expected: BPM=115.71, Key=5A, Energy=7
  
  # Archivo SIN MixedInKey  
  "Madonna - Get Together.flac"
  # Expected: Calcular con librosa (>10s)
  ```

### Impactos
**Seguridad:** Sin impacto. Solo lectura de tags, sin modificación de archivos.

**Performance:** 
- CON MixedInKey: <1s por track (30x más rápido)
- SIN MixedInKey: 10-30s por track (sin cambio)
- Ahorro en biblioteca 10k tracks: ~83 horas → 2.7 horas

**Compatibilidad:** Retrocompatible. Tracks ya analizados mantienen sus datos. Flag `analysis_source` identifica origen.

**A11y/i18n:** Sin impacto. Camelot Wheel es estándar internacional DJ.

### Riesgos y Rollback
- **Riesgos:**
  - Tags MixedInKey corruptos o en formato inesperado
  - Conflicto si usuario tiene múltiples análisis (MixedInKey + rekordbox)
  - Half-time/double-time mal detectado (Drum & Bass vs Dubstep)

- **Plan de rollback:**
  1. Revertir a branch anterior: `git checkout main`
  2. Flag `SKIP_MIXEDINKEY=true` para forzar recálculo
  3. Query para identificar affected: `SELECT * FROM tracks WHERE analysis_source='mixedinkey'`

### Documentación
- Actualizar:
  - `README.md` - Sección "Integración con MixedInKey"
  - `docs/analysis_pipeline.md` - Flujo actualizado
  - `HAMMS_SPECIFICATION.md` - Tabla de conversiones

- **Release notes:** Sí - "Integración nativa con MixedInKey: importación 30x más rápida para archivos pre-analizados"

### Checklist de Calidad
- [ ] Tests pasan con archivos CON y SIN MixedInKey
- [ ] Validación manual: 10 tracks con MixedInKey conocido
- [ ] Sin modificación de archivos originales (checksums verificados)
- [ ] Logs muestran "Using MixedInKey data" cuando aplica
- [ ] Performance: <1s con MixedInKey, >10s sin él
---END_PR_BODY---

---BEGIN_REVIEW_META---
**Revisores:** @freddymolina, @team-audio, @mixedinkey-expert
**Etiquetas:** tipo:fix, area:analysis, priority:high, performance:improvement
**Tickets:** MAP-2025, HAMMS-001, MIK-INTEGRATION
**Branch:** fix/mixedinkey-integration
---END_REVIEW_META---

---BEGIN_SCOPE_VALIDATION---
**Dictamen:** Claro

El alcance está perfectamente definido:
- Problema específico: datos MixedInKey no siendo utilizados
- Solución clara: detectar, validar y normalizar
- Métricas medibles: tiempo de importación <1s vs 30s
- Sin modificación de archivos originales

**Sugerencias:**
- Considerar cache de conversiones Camelot frecuentes
- Agregar métrica de cuántos tracks usan MixedInKey vs calculado
- Documentar formato exacto de tags para debugging
---END_SCOPE_VALIDATION---

---BEGIN_LOCAL_COMMANDS---
# Validaciones locales sugeridas:
git status
git diff --stat

# Verificar detección de MixedInKey:
python validate_mixedinkey.py

# Test con archivo CON MixedInKey (debe ser instantáneo):
python -c "
from src.audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
from src.metadata_extractor import MetadataExtractor
import time

file_path = '/path/to/file_with_mixedinkey.mp3'
metadata = MetadataExtractor.extract_metadata(file_path)
print(f'MixedInKey detected: {metadata.get(\"INITIALKEY\") is not None}')

analyzer = MixedInKeyAwareAnalyzer()
start = time.time()
result = analyzer.analyze_file(file_path, metadata)
elapsed = time.time() - start
print(f'Analysis time: {elapsed:.2f}s')
print(f'BPM: {result.get(\"bpm\")}')
print(f'Key: {result.get(\"key\")}')
print(f'Energy: {result.get(\"energy_level\")}')
assert elapsed < 1.0, 'Should use MixedInKey data instantly'
"

# Test con archivo SIN MixedInKey (debe calcular):
python -c "
from src.audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
import time

file_path = '/path/to/file_without_mixedinkey.mp3'
analyzer = MixedInKeyAwareAnalyzer()
start = time.time()
result = analyzer.analyze_file(file_path, {})
elapsed = time.time() - start
print(f'Calculation time: {elapsed:.2f}s')
assert elapsed > 5.0, 'Should calculate with librosa'
"

# Verificar conversión Camelot:
python -c "
from src.hamms_analyzer import HAMMSAnalyzer
analyzer = HAMMSAnalyzer()
test_keys = ['1A', '1B', '8A', '8B', '12A', '12B']
for camelot in test_keys:
    musical = analyzer.CAMELOT_TO_KEY.get(camelot)
    print(f'{camelot} → {musical}')
"

# Ejecutar tests específicos:
pytest tests/test_mixedinkey_detection.py -v
pytest tests/test_hamms_normalization.py -v

# Verificar que NO se modifican archivos:
md5sum /path/to/test/files/*.mp3 > before.txt
python import_with_mixedinkey.py
md5sum /path/to/test/files/*.mp3 > after.txt
diff before.txt after.txt  # Debe estar vacío

# Generar reporte de performance:
python benchmark_mixedinkey.py --tracks 100

# Crear el PR con GitHub CLI:
gh pr create --title "fix(hamms): integrate MixedInKey data validation and normalization pipeline" \
  --body-file PR/mixedinkey-integration.md \
  --base main --head fix/mixedinkey-integration \
  --reviewer freddymolina --label "tipo:fix" --label "performance:improvement"
---END_LOCAL_COMMANDS---

---BEGIN_CONVERSION_TABLE---
## 📊 Tabla de Conversión MixedInKey → HAMMS

| **Campo** | **MixedInKey** | **HAMMS** | **Fórmula** | **Ejemplo** |
|-----------|----------------|-----------|-------------|-------------|
| **BPM** | Decimal string | Float | `float(tag)` | "128.50" → 128.5 |
| **Key** | Camelot (INITIALKEY) | Musical + Camelot | `CAMELOT_TO_KEY[tag]` | "8A" → {'key': 'Am', 'camelot': '8A'} |
| **Energy** | Integer 1-10 | Float 0.0-1.0 | `int(tag) / 10.0` | "7" → 0.7 |
| **Comment** | "8A - Energy 7" | Parse components | `regex split` | "8A - Energy 7" → {camelot: '8A', energy: 7} |

### Camelot Wheel Completo
```python
CAMELOT_WHEEL = {
    '1A': 'Abm',  '1B': 'B',
    '2A': 'Ebm',  '2B': 'Gb',
    '3A': 'Bbm',  '3B': 'Db',
    '4A': 'Fm',   '4B': 'Ab',
    '5A': 'Cm',   '5B': 'Eb',
    '6A': 'Gm',   '6B': 'Bb',
    '7A': 'Dm',   '7B': 'F',
    '8A': 'Am',   '8B': 'C',
    '9A': 'Em',   '9B': 'G',
    '10A': 'Bm',  '10B': 'D',
    '11A': 'F#m', '11B': 'A',
    '12A': 'C#m', '12B': 'E'
}
```

### Validación de BPM (Half-time/Double-time)
```python
def validate_bpm(bpm: float, genre_hint: str = None) -> float:
    """Ajusta BPM para half-time o double-time"""
    if bpm < 60:  # Muy lento, probablemente half-time
        return bpm * 2
    elif bpm > 200:  # Muy rápido, probablemente double-time
        return bpm / 2
    elif 70 <= bpm <= 90 and genre_hint == "Drum & Bass":
        return bpm * 2  # D&B often written in half-time
    elif 160 <= bpm <= 180 and genre_hint == "Dubstep":
        return bpm / 2  # Dubstep often written in double-time
    return bpm
```
---END_CONVERSION_TABLE---