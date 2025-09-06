# Sistema de Análisis y Reparación - Music Analyzer Pro

## 🎵 Sobre Music Analyzer Pro

Music Analyzer Pro (MAP) es una aplicación avanzada de análisis musical que combina:
- Análisis armónico con algoritmo HAMMS
- Integración con Mixed In Key
- Enriquecimiento con IA (OpenAI)
- Generación inteligente de playlists
- Interfaz moderna con PyQt6

## 🎯 Objetivo del Sistema de Análisis

Este sistema está diseñado específicamente para analizar y mejorar el código de MAP de manera incremental, identificando y corrigiendo issues sin interrumpir el desarrollo activo.

## 🚀 Instalación Rápida

```bash
# 1. Instalar Claude CLI
npm install -g @anthropic-ai/claude-cli

# 2. Instalar dependencias de Python
pip install pyyaml

# 3. Configurar Claude CLI
claude-cli auth login

# 4. Verificar instalación
python orchestrator.py --help
```

## 📖 Uso para Music Analyzer Pro

### Análisis completo inicial:
```bash
python orchestrator.py /Users/freddymolina/Desktop/New\ MAP
```

### Analizar módulos específicos de MAP:

#### Core Components:
```bash
python orchestrator.py . --only hamms_analyzer
python orchestrator.py . --only database
python orchestrator.py . --only music_player
```

#### UI Components:
```bash
python orchestrator.py . --only vu_meter
python orchestrator.py . --only metadata_viewer
python orchestrator.py . --only playlist_wizard
```

#### AI Analysis:
```bash
python orchestrator.py . --only ai_analyzer
python orchestrator.py . --only metadata_enrichment_openai
python orchestrator.py . --only genre_classifier
```

### Continuar análisis interrumpido:
```bash
python orchestrator.py . --resume
```

### Generar reporte de estado:
```bash
python orchestrator.py . --report
```

## 📊 Módulos de MAP Analizados

El sistema analiza automáticamente estos componentes de MAP:

### 🎹 Core (Prioridad Alta)
- `app.py` - Aplicación principal
- `main.py` - Entry point
- `database.py` - Gestión de biblioteca musical
- `hamms_analyzer.py` - Análisis armónico HAMMS

### 🎵 Análisis de Audio
- `audio_analyzer_unified.py` - Analizador unificado
- `audio_analyzer_mixedinkey.py` - Integración MIK
- `src/audio/loudness_analyzer.py` - Análisis LUFS

### 🤖 Inteligencia Artificial
- `src/ai_analysis/ai_analyzer.py` - Análisis principal IA
- `src/ai_analysis/metadata_enrichment_openai.py` - Enriquecimiento OpenAI
- `src/ai_analysis/genre_classifier.py` - Clasificación de géneros
- `src/ai_analysis/mood_analyzer.py` - Análisis de mood

### 🖥️ Interfaz de Usuario
- `src/ui/vu_meter.py` - VU Meter en tiempo real
- `metadata_viewer.py` - Visor de metadatos
- `music_player.py` - Reproductor de audio
- `src/ui/playlist_wizard.py` - Asistente de playlists

### 🎼 Generación de Playlists
- `src/playlist_generation/harmonic_engine.py` - Motor armónico
- `src/playlist_generation/smart_playlist_generator.py` - Generador inteligente

## 🔍 Issues Comunes en MAP

El analizador busca específicamente estos problemas:

### Performance
- ⚠️ Operaciones bloqueantes en UI thread
- ⚠️ Análisis sin caché
- ⚠️ Queries SQL no optimizadas
- ⚠️ Memory leaks en widgets Qt

### Funcionalidad
- ❌ Reproducción de audio interrumpida
- ❌ Análisis HAMMS incorrecto
- ❌ VU Meter no sincronizado
- ❌ Pérdida de metadatos

### Compatibilidad
- ❌ Uso de PyQt5 en lugar de PyQt6
- ❌ Dependencias faltantes
- ❌ Incompatibilidad con formatos de audio

## 📈 Monitoreo del Análisis

### Ver progreso en tiempo real:
```bash
tail -f analysis/orchestrator.log
```

### Verificar estado actual:
```bash
cat analysis/progress.json | python -m json.tool
```

### Ver issues encontrados:
```bash
ls -la analysis/reports/*.md
```

## 🛠️ Configuración Personalizada

El archivo `.claude-cli-config.yaml` está preconfigurado para MAP con:
- Ignorar archivos de audio y bases de datos
- Enfocar en archivos Python relevantes
- Límites optimizados para el tamaño del proyecto

## 🐛 Solución de Problemas Específicos de MAP

### "El análisis tarda mucho"
```bash
# Analizar solo módulos críticos primero
python orchestrator.py . --only hamms_analyzer
python orchestrator.py . --only database
```

### "Quiero revisar solo la UI"
```bash
# Analizar todos los módulos de UI
for module in vu_meter metadata_viewer music_player playlist_wizard; do
    python orchestrator.py . --only $module
done
```

### "Necesito verificar la integración con IA"
```bash
# Analizar módulos de IA
python orchestrator.py . --only ai_analyzer
python orchestrator.py . --only metadata_enrichment_openai
```

## 📊 Reportes Generados

Después del análisis encontrarás:

```
analysis/
├── app-structure.md          # Estructura de MAP
├── modules.json              # Lista de módulos detectados
├── progress.json             # Progreso del análisis
├── reports/
│   ├── hamms_analyzer.md    # Reporte del analizador HAMMS
│   ├── database.md          # Issues de base de datos
│   ├── vu_meter.md         # Problemas del VU meter
│   └── ...                 # Otros módulos
├── fixes/
│   └── hamms_analyzer_*.log # Logs de correcciones
└── FINAL_REPORT_*.md        # Reporte consolidado
```

## 🚀 Workflow Recomendado para MAP

1. **Análisis inicial de componentes core:**
   ```bash
   python orchestrator.py . --only hamms_analyzer
   python orchestrator.py . --only database
   ```

2. **Revisar reportes generados:**
   ```bash
   cat analysis/reports/hamms_analyzer.md
   cat analysis/reports/database.md
   ```

3. **Aplicar fixes automáticos (si hay issues):**
   Los fixes se aplican automáticamente después del análisis

4. **Verificar la aplicación:**
   ```bash
   python src/main.py  # Iniciar MAP y verificar funcionamiento
   ```

5. **Generar reporte final:**
   ```bash
   python orchestrator.py . --report
   ```

## 💡 Tips para MAP

- Ejecuta el análisis cuando no estés desarrollando activamente
- Prioriza módulos críticos (HAMMS, database, player)
- Revisa manualmente fixes en módulos de UI antes de commit
- Mantén backups de la base de datos antes de fixes masivos

## 📄 Licencia

Este sistema de análisis es parte de Music Analyzer Pro.

---

**Nota**: Este sistema está específicamente configurado para Music Analyzer Pro. Los prompts y configuraciones están optimizados para analizar código Python/PyQt6 con énfasis en análisis musical y procesamiento de audio.