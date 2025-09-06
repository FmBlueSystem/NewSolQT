#!/bin/bash

# Script de análisis para Music Analyzer Pro
# No requiere Claude CLI - Usa analizador Python nativo

echo "🎵 Music Analyzer Pro - Sistema de Análisis"
echo "==========================================="
echo ""

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 no encontrado${NC}"
    echo "Por favor instala Python 3.8 o superior"
    exit 1
else
    PYTHON_VERSION=$(python3 --version 2>&1 | grep -Po '(?<=Python )\d+\.\d+')
    echo -e "${GREEN}✅ Python $PYTHON_VERSION encontrado${NC}"
fi

# Crear estructura de directorios
echo "📂 Preparando estructura de análisis..."
mkdir -p analysis/reports analysis/fixes 2>/dev/null

# Verificar archivos críticos de MAP
echo ""
echo "🎵 Verificando componentes de Music Analyzer Pro..."

check_file() {
    if [ -f "$1" ]; then
        echo -e "  ${GREEN}✅ $2${NC}"
        return 0
    else
        echo -e "  ${YELLOW}⚠️  $2 no encontrado${NC}"
        return 1
    fi
}

echo -e "${BLUE}Core Components:${NC}"
check_file "src/app.py" "Aplicación principal"
check_file "src/main.py" "Entry point"
check_file "src/database.py" "Base de datos"
check_file "src/hamms_analyzer.py" "Analizador HAMMS"

echo -e "\n${BLUE}UI Components:${NC}"
check_file "src/music_player.py" "Reproductor"
check_file "src/metadata_viewer.py" "Visor de metadatos"

echo -e "\n${BLUE}AI Components:${NC}"
check_file "src/ai_analysis/ai_analyzer.py" "Analizador IA"

# Menú de opciones
echo ""
echo "==========================================="
echo "🎯 Opciones de Análisis"
echo "==========================================="
echo "1) Análisis completo de MAP"
echo "2) Analizar componentes CORE"
echo "3) Analizar componentes de AUDIO"
echo "4) Analizar componentes de UI"
echo "5) Analizar componentes de IA"
echo "6) Analizar generación de PLAYLISTS"
echo "7) Ver reportes existentes"
echo "8) Salir"
echo ""
read -p "Selecciona una opción (1-8): " choice

case $choice in
    1)
        echo ""
        echo "🚀 Iniciando análisis completo..."
        echo "Esto analizará todos los módulos de MAP"
        python3 map_analyzer.py
        ;;
    
    2)
        echo ""
        echo "🎹 Analizando componentes CORE..."
        python3 map_analyzer.py --group core
        ;;
    
    3)
        echo ""
        echo "🎵 Analizando componentes de AUDIO..."
        python3 map_analyzer.py --group audio
        ;;
    
    4)
        echo ""
        echo "🖥️ Analizando componentes de UI..."
        python3 map_analyzer.py --group ui
        ;;
    
    5)
        echo ""
        echo "🤖 Analizando componentes de IA..."
        python3 map_analyzer.py --group ai
        ;;
    
    6)
        echo ""
        echo "🎼 Analizando generación de PLAYLISTS..."
        python3 map_analyzer.py --group playlist
        ;;
    
    7)
        echo ""
        echo "📊 Reportes disponibles:"
        python3 map_analyzer.py --report-only
        
        echo ""
        read -p "¿Deseas ver algún reporte? (s/n): " view_report
        if [ "$view_report" = "s" ] || [ "$view_report" = "S" ]; then
            echo "Reportes disponibles:"
            ls -1 analysis/reports/*.md 2>/dev/null | nl
            read -p "Selecciona el número del reporte: " report_num
            report_file=$(ls -1 analysis/reports/*.md 2>/dev/null | sed -n "${report_num}p")
            if [ -f "$report_file" ]; then
                less "$report_file"
            else
                echo "Reporte no encontrado"
            fi
        fi
        ;;
    
    8)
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

# Mostrar resumen si se generó análisis
if [ "$choice" -ge 1 ] && [ "$choice" -le 6 ]; then
    echo ""
    echo "==========================================="
    echo "📊 Análisis Completado"
    echo "==========================================="
    
    # Buscar el reporte más reciente
    LATEST_REPORT=$(ls -t analysis/FINAL_REPORT_*.md 2>/dev/null | head -1)
    if [ -f "$LATEST_REPORT" ]; then
        echo ""
        echo "📝 Resumen del análisis:"
        # Extraer líneas de resumen del reporte
        grep -A 5 "Resumen Ejecutivo" "$LATEST_REPORT" | tail -5
    fi
    
    echo ""
    echo "📁 Reportes guardados en: analysis/reports/"
    echo ""
    echo "💡 Tips:"
    echo "  - Revisa los reportes detallados por grupo"
    echo "  - Prioriza los issues críticos (🔴) y altos (🟠)"
    echo "  - Los issues de seguridad requieren atención inmediata"
fi