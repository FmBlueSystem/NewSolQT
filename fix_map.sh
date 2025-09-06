#!/bin/bash

# Music Analyzer Pro - Sistema Completo de Análisis y Corrección
# Este script analiza el código y aplica correcciones automáticas

echo "🎵 Music Analyzer Pro - Análisis y Corrección"
echo "============================================="
echo ""

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

# Función para mostrar el menú principal
show_menu() {
    echo ""
    echo "============================================="
    echo -e "${CYAN}🎯 MENÚ PRINCIPAL${NC}"
    echo "============================================="
    echo "1) 🔍 Analizar código (detectar problemas)"
    echo "2) 🔧 Aplicar correcciones automáticas"
    echo "3) 🚀 Análisis + Corrección (completo)"
    echo "4) 📊 Ver reportes existentes"
    echo "5) 🔄 Restaurar desde backup"
    echo "6) 📚 Ver documentación de fixes"
    echo "7) 🎯 Fix rápido para problema específico"
    echo "8) ❌ Salir"
    echo ""
}

# Función para analizar
analyze_code() {
    echo ""
    echo -e "${BLUE}🔍 ANÁLISIS DE CÓDIGO${NC}"
    echo "---------------------"
    echo "1) Análisis completo"
    echo "2) Solo componentes CORE"
    echo "3) Solo UI"
    echo "4) Solo IA"
    echo "5) Solo Audio"
    echo "6) Solo Playlists"
    echo ""
    read -p "Selecciona tipo de análisis (1-6): " analysis_type
    
    case $analysis_type in
        1) python3 map_analyzer.py ;;
        2) python3 map_analyzer.py --group core ;;
        3) python3 map_analyzer.py --group ui ;;
        4) python3 map_analyzer.py --group ai ;;
        5) python3 map_analyzer.py --group audio ;;
        6) python3 map_analyzer.py --group playlist ;;
        *) echo -e "${RED}Opción inválida${NC}" ;;
    esac
    
    echo ""
    echo -e "${GREEN}✅ Análisis completado${NC}"
    echo "Reportes guardados en: analysis/reports/"
}

# Función para aplicar fixes
apply_fixes() {
    echo ""
    echo -e "${MAGENTA}🔧 APLICAR CORRECCIONES${NC}"
    echo "----------------------"
    
    # Buscar reportes disponibles
    if [ ! -d "analysis/reports" ] || [ -z "$(ls -A analysis/reports 2>/dev/null)" ]; then
        echo -e "${RED}No hay reportes de análisis disponibles${NC}"
        echo "Ejecuta primero un análisis (opción 1)"
        return
    fi
    
    echo "Reportes disponibles:"
    ls -1 analysis/reports/*.md 2>/dev/null | nl
    echo ""
    read -p "Selecciona el número del reporte (o 0 para el más reciente): " report_num
    
    if [ "$report_num" = "0" ]; then
        echo "Aplicando fixes del reporte más reciente..."
        python3 map_fixer.py
    else
        report_file=$(ls -1 analysis/reports/*.md 2>/dev/null | sed -n "${report_num}p")
        if [ -f "$report_file" ]; then
            echo "Aplicando fixes de: $report_file"
            python3 map_fixer.py --report "$report_file"
        else
            echo -e "${RED}Reporte no válido${NC}"
        fi
    fi
    
    echo ""
    echo -e "${GREEN}✅ Correcciones aplicadas${NC}"
    echo -e "${YELLOW}⚠️  IMPORTANTE: Revisa los cambios antes de hacer commit${NC}"
}

# Análisis + Corrección completo
full_process() {
    echo ""
    echo -e "${CYAN}🚀 PROCESO COMPLETO: Análisis + Corrección${NC}"
    echo "==========================================="
    
    # Paso 1: Análisis
    echo ""
    echo -e "${BLUE}Paso 1: Analizando código...${NC}"
    python3 map_analyzer.py
    
    # Verificar si hay issues
    if [ -f "analysis/reports/core_analysis.md" ]; then
        issues=$(grep -c "Issues:" analysis/reports/core_analysis.md 2>/dev/null || echo "0")
        
        if [ "$issues" -gt "0" ]; then
            echo ""
            echo -e "${YELLOW}Se encontraron issues. Aplicando correcciones...${NC}"
            
            # Paso 2: Aplicar fixes
            echo ""
            echo -e "${MAGENTA}Paso 2: Aplicando correcciones automáticas...${NC}"
            python3 map_fixer.py
            
            echo ""
            echo -e "${GREEN}✅ Proceso completado${NC}"
        else
            echo ""
            echo -e "${GREEN}✅ No se encontraron issues${NC}"
        fi
    fi
}

# Ver reportes
view_reports() {
    echo ""
    echo -e "${BLUE}📊 REPORTES DISPONIBLES${NC}"
    echo "----------------------"
    
    if [ -d "analysis/reports" ]; then
        echo "Reportes de análisis:"
        ls -lh analysis/reports/*.md 2>/dev/null | awk '{print $9, "-", $5}'
    fi
    
    if [ -d "analysis/fixes" ]; then
        echo ""
        echo "Reportes de correcciones:"
        ls -lh analysis/fixes/*.md 2>/dev/null | awk '{print $9, "-", $5}'
    fi
    
    echo ""
    read -p "¿Deseas ver algún reporte? (s/n): " view
    if [ "$view" = "s" ]; then
        echo "Ingresa la ruta del reporte:"
        read report_path
        if [ -f "$report_path" ]; then
            less "$report_path"
        else
            echo -e "${RED}Archivo no encontrado${NC}"
        fi
    fi
}

# Restaurar desde backup
restore_backup() {
    echo ""
    echo -e "${YELLOW}🔄 RESTAURAR DESDE BACKUP${NC}"
    echo "------------------------"
    
    if [ ! -d "backups" ]; then
        echo -e "${RED}No hay backups disponibles${NC}"
        return
    fi
    
    echo "Backups disponibles:"
    ls -1 backups/ | nl
    echo ""
    read -p "Selecciona el número del backup: " backup_num
    
    backup_dir=$(ls -1 backups/ | sed -n "${backup_num}p")
    if [ -d "backups/$backup_dir" ]; then
        echo -e "${YELLOW}⚠️  Esto sobrescribirá los archivos actuales${NC}"
        read -p "¿Estás seguro? (s/n): " confirm
        if [ "$confirm" = "s" ]; then
            cp -r "backups/$backup_dir/"* .
            echo -e "${GREEN}✅ Archivos restaurados desde: backups/$backup_dir${NC}"
        fi
    else
        echo -e "${RED}Backup no válido${NC}"
    fi
}

# Documentación de fixes
show_fix_docs() {
    echo ""
    echo -e "${CYAN}📚 TIPOS DE CORRECCIONES AUTOMÁTICAS${NC}"
    echo "===================================="
    echo ""
    echo -e "${GREEN}1. Migración PyQt5 → PyQt6${NC}"
    echo "   - Cambia imports de PyQt5 a PyQt6"
    echo "   - Ajusta QAction y otras clases movidas"
    echo ""
    echo -e "${GREEN}2. Operaciones Bloqueantes${NC}"
    echo "   - Marca time.sleep() para reemplazo con QTimer"
    echo "   - Identifica operaciones pesadas en UI thread"
    echo ""
    echo -e "${GREEN}3. SQL Injection${NC}"
    echo "   - Agrega warnings en queries inseguras"
    echo "   - Sugiere usar queries parametrizadas"
    echo ""
    echo -e "${GREEN}4. Memory Leaks${NC}"
    echo "   - Agrega métodos cleanup() y __del__()"
    echo "   - Implementa deleteLater() para objetos Qt"
    echo ""
    echo -e "${GREEN}5. Caché en Analizadores${NC}"
    echo "   - Agrega sistema de caché básico"
    echo "   - Previene re-análisis innecesarios"
    echo ""
    echo -e "${GREEN}6. Manejo de Errores${NC}"
    echo "   - Envuelve file operations en try-except"
    echo "   - Agrega logging de errores"
    echo ""
    read -p "Presiona Enter para continuar..."
}

# Fix rápido
quick_fix() {
    echo ""
    echo -e "${MAGENTA}🎯 FIX RÁPIDO${NC}"
    echo "------------"
    echo "1) Convertir todos los PyQt5 a PyQt6"
    echo "2) Agregar caché a analizadores"
    echo "3) Fix memory leaks en UI"
    echo "4) Agregar manejo de errores"
    echo "5) Fix SQL injections"
    echo ""
    read -p "Selecciona el tipo de fix (1-5): " fix_type
    
    case $fix_type in
        1)
            echo "Convirtiendo PyQt5 a PyQt6..."
            find src -name "*.py" -exec grep -l "PyQt5" {} \; | while read file; do
                python3 map_fixer.py --file "$file" --type pyqt6
            done
            ;;
        2)
            echo "Agregando caché a analizadores..."
            for file in src/*analyzer*.py src/hamms_analyzer.py; do
                if [ -f "$file" ]; then
                    python3 map_fixer.py --file "$file" --type performance
                fi
            done
            ;;
        3)
            echo "Fixing memory leaks en UI..."
            find src/ui -name "*.py" | while read file; do
                python3 map_fixer.py --file "$file" --type memory
            done
            ;;
        4)
            echo "Agregando manejo de errores..."
            find src -name "*.py" | while read file; do
                python3 map_fixer.py --file "$file" --type error_handling
            done
            ;;
        5)
            echo "Revisando SQL injections..."
            python3 map_fixer.py --file src/database.py --type security
            ;;
        *)
            echo -e "${RED}Opción inválida${NC}"
            ;;
    esac
}

# Loop principal
while true; do
    show_menu
    read -p "Selecciona una opción (1-8): " choice
    
    case $choice in
        1) analyze_code ;;
        2) apply_fixes ;;
        3) full_process ;;
        4) view_reports ;;
        5) restore_backup ;;
        6) show_fix_docs ;;
        7) quick_fix ;;
        8) 
            echo ""
            echo -e "${GREEN}👋 ¡Hasta luego!${NC}"
            exit 0
            ;;
        *)
            echo -e "${RED}Opción inválida${NC}"
            ;;
    esac
    
    echo ""
    read -p "Presiona Enter para continuar..."
done