#!/bin/bash
# Script para configurar permisos y mostrar instrucciones

echo "🎵 Configurando Music Analyzer Pro Analyzer..."
echo ""

# Hacer ejecutables los scripts
chmod +x analyze.sh
chmod +x map_analyzer.py

echo "✅ Scripts configurados correctamente"
echo ""
echo "==========================================="
echo "📚 INSTRUCCIONES DE USO"
echo "==========================================="
echo ""
echo "Para analizar Music Analyzer Pro, ejecuta:"
echo ""
echo "  ./analyze.sh"
echo ""
echo "O directamente con Python:"
echo ""
echo "  python3 map_analyzer.py           # Análisis completo"
echo "  python3 map_analyzer.py --group core    # Solo core"
echo "  python3 map_analyzer.py --group ui      # Solo UI"
echo "  python3 map_analyzer.py --group ai      # Solo IA"
echo "  python3 map_analyzer.py --group audio   # Solo audio"
echo "  python3 map_analyzer.py --group playlist # Solo playlists"
echo ""
echo "==========================================="
echo "✅ ¡Listo para usar!"
echo "==========================================="