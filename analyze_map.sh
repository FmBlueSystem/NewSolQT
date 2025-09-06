#!/bin/bash

# Script de configuración y análisis rápido para Music Analyzer Pro
# Autor: MAP Analysis System
# Fecha: 2024

echo "🎵 Music Analyzer Pro - Sistema de Análisis y Reparación"
echo "========================================================="
echo ""

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Directorio actual (MAP root)
MAP_DIR="/Users/freddymolina/Desktop/New MAP"

# Verificar que estamos en el directorio correcto
if [ "$PWD" != "$MAP_DIR" ]; then
    echo -e "${YELLOW}⚠️  Cambiando al directorio de MAP...${NC}"
    cd "$MAP_DIR" || exit 1
fi

echo "📁 Directorio de trabajo: $PWD"
echo ""

# Verificar Claude CLI
echo "🔍 Verificando dependencias..."
if ! command -v claude-cli &> /dev/null; then
    echo -e "${RED}❌ Claude CLI no encontrado${NC}"
    echo "Instalando Claude CLI..."
    npm install -g @anthropic-ai/claude-cli
    
    if [ $? -ne 0 ]; then
        echo -e "${RED}Error instalando Claude CLI. Verifica que tengas npm instalado.${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✅ Claude CLI encontrado${NC}"
fi

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 no encontrado${NC}"
    exit 1
else
    PYTHON_VERSION=$(python3 --version 2>&1 | grep -Po '(?<=Python )\d+\.\d+')
    echo -e "${GREEN}✅ Python $PYTHON_VERSION encontrado${NC}"
fi

# Instalar dependencias de Python para el analizador
echo ""
echo "📦 Instalando dependencias del analizador..."
pip3 install -q pyyaml 2>/dev/null || pip install -q pyyaml 2>/dev/null

# Verificar autenticación de Claude CLI
echo ""
echo "🔐 Verificando autenticación de Claude CLI..."
claude-cli auth status 2>/dev/null
if [ $? -ne 0 ]; then
    echo -e "${YELLOW}⚠️  Claude CLI no está autenticado${NC}"
    echo "Iniciando proceso de login..."
    claude-cli auth login
fi

# Crear estructura de directorios si no existe
echo ""
echo "📂 Preparando estructura de análisis..."
mkdir -p analysis/reports analysis/fixes 2>/dev/null

# Verificar archivos críticos de MAP
echo ""
echo "🎵 Verificando componentes de Music Analyzer Pro..."

check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}  ✅ $2${NC}"
        return 0
    else
        echo -e "${RED}  ❌ $2 no encontrado${NC}"
        return 1
    fi
}

# Verificar componentes core
echo "Core Components:"
check_file "src/app.py" "Aplicación principal"
check_file "src/main.py" "Entry point"
check_file "src/database.py" "Sistema de base de datos"
check_file "src/hamms_analyzer.py" "Analizador HAMMS"

# Verificar componentes de UI
echo ""
echo "UI Components:"
check_file "src/music_player.py" "Reproductor de música"
check_file "src/metadata_viewer.py" "Visor de metadatos"
check_file "src/ui/vu_meter.py" "VU Meter"

# Verificar componentes de IA
echo ""
echo "AI Components:"
check_file "src/ai_analysis/ai_analyzer.py" "Analizador IA"
check_file "src/ai_analysis/metadata_enrichment_openai.py" "Enriquecimiento OpenAI"

# Menú de opciones
echo ""
echo "========================================="
echo "🎯 ¿Qué deseas hacer?"
echo "========================================="
echo "1) Análisis completo de MAP"
echo "2) Analizar solo componentes core (recomendado para inicio)"
echo "3) Analizar solo UI"
echo "4) Analizar solo módulos de IA"
echo "5) Analizar módulo específico"
echo "6) Continuar análisis anterior"
echo "7) Generar reporte de estado"
echo "8) Ver documentación"
echo "9) Salir"
echo ""
read -p "Selecciona una opción (1-9): " choice

case $choice in
    1)
        echo ""
        echo "🚀 Iniciando análisis completo de Music Analyzer Pro..."
        echo "Esto puede tomar varios minutos..."
        python3 orchestrator.py "$MAP_DIR"
        ;;
    
    2)
        echo ""
        echo "🎹 Analizando componentes core..."
        for module in hamms_analyzer database music_player app; do
            echo "  Analizando: $module"
            python3 orchestrator.py "$MAP_DIR" --only $module
            sleep 2
        done
        ;;
    
    3)
        echo ""
        echo "🖥️ Analizando componentes de UI..."
        for module in vu_meter metadata_viewer music_player playlist_wizard; do
            echo "  Analizando: $module"
            python3 orchestrator.py "$MAP_DIR" --only $module
            sleep 2
        done
        ;;
    
    4)
        echo ""
        echo "🤖 Analizando módulos de IA..."
        for module in ai_analyzer metadata_enrichment_openai genre_classifier mood_analyzer; do
            echo "  Analizando: $module"
            python3 orchestrator.py "$MAP_DIR" --only $module
            sleep 2
        done
        ;;
    
    5)
        echo ""
        echo "Módulos disponibles:"
        echo "  Core: app, main, database, hamms_analyzer"
        echo "  UI: vu_meter, metadata_viewer, music_player, playlist_wizard"
        echo "  Audio: audio_analyzer_unified, loudness_analyzer"
        echo "  IA: ai_analyzer, metadata_enrichment_openai, genre_classifier"
        echo "  Playlist: harmonic_engine, smart_playlist_generator"
        echo ""
        read -p "Ingresa el nombre del módulo: " module_name
        echo "Analizando módulo: $module_name"
        python3 orchestrator.py "$MAP_DIR" --only "$module_name"
        ;;
    
    6)
        echo ""
        echo "📊 Continuando análisis anterior..."
        python3 orchestrator.py "$MAP_DIR" --resume
        ;;
    
    7)
        echo ""
        echo "📊 Generando reporte de estado..."
        python3 orchestrator.py "$MAP_DIR" --report
        
        # Mostrar resumen si existe
        if [ -f "analysis/progress.json" ]; then
            echo ""
            echo "Resumen del progreso:"
            python3 -c "
import json
with open('analysis/progress.json') as f:
    data = json.load(f)
    print(f'  Módulos completados: {data.get(\"completed\", 0)}')
    print(f'  Módulos restantes: {data.get(\"remaining\", 0)}')
    print(f'  Progreso: {data.get(\"percentage\", 0)}%')
"
        fi
        ;;
    
    8)
        echo ""
        echo "📚 Abriendo documentación..."
        if [ -f "README_ANALYZER.md" ]; then
            less README_ANALYZER.md
        else
            echo "Documentación no encontrada. Verifica README_ANALYZER.md"
        fi
        ;;
    
    9)
        echo ""
        echo "👋 ¡Hasta luego!"
        exit 0
        ;;
    
    *)
        echo ""
        echo -e "${RED}Opción inválida${NC}"
        exit 1
        ;;
esac

echo ""
echo "========================================="
echo "✅ Proceso completado"
echo "========================================="

# Mostrar siguiente paso
echo ""
echo "📝 Siguientes pasos:"
echo "1. Revisa los reportes en: analysis/reports/"
echo "2. Verifica los fixes aplicados en: analysis/fixes/"
echo "3. Ejecuta MAP para verificar: python3 src/main.py"

# Si hay reportes, mostrar un resumen
if ls analysis/reports/*.md 1> /dev/null 2>&1; then
    echo ""
    echo "📊 Reportes disponibles:"
    ls -1 analysis/reports/*.md | head -5
fi

echo ""
echo "💡 Tip: Usa 'tail -f analysis/orchestrator.log' para ver el progreso en tiempo real"