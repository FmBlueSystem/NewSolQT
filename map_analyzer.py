#!/usr/bin/env python3
"""
Orquestador de Análisis para Music Analyzer Pro
Sistema de análisis modular sin dependencia de Claude CLI
"""

import subprocess
import json
import time
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import logging

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('analysis/orchestrator.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MAPAnalyzer:
    """Analizador específico para Music Analyzer Pro"""
    
    def __init__(self, app_path: str = "."):
        self.app_path = Path(app_path).resolve()
        self.analysis_dir = Path("analysis")
        self.setup_directories()
        self.modules_map = self.get_map_modules()
        
    def setup_directories(self):
        """Crea la estructura de directorios necesaria"""
        dirs = [
            self.analysis_dir,
            self.analysis_dir / "reports",
            self.analysis_dir / "fixes",
        ]
        for dir_path in dirs:
            dir_path.mkdir(exist_ok=True, parents=True)
    
    def get_map_modules(self) -> Dict[str, List[str]]:
        """Define los módulos específicos de Music Analyzer Pro"""
        return {
            "core": [
                "src/app.py",
                "src/main.py",
                "src/database.py",
                "src/hamms_analyzer.py"
            ],
            "audio": [
                "src/audio_analyzer.py",
                "src/audio_analyzer_unified.py",
                "src/audio_analyzer_mixedinkey.py",
                "src/audio/loudness_analyzer.py"
            ],
            "ui": [
                "src/music_player.py",
                "src/metadata_viewer.py",
                "src/ui/vu_meter.py",
                "src/ui/playlist_wizard.py",
                "src/ui/analytics_dashboard.py"
            ],
            "ai": [
                "src/ai_analysis/ai_analyzer.py",
                "src/ai_analysis/metadata_enrichment_openai.py",
                "src/ai_analysis/genre_classifier.py",
                "src/ai_analysis/mood_analyzer.py",
                "src/ai_analysis/lyrics_analyzer_openai.py"
            ],
            "playlist": [
                "src/playlist_generation/harmonic_engine.py",
                "src/playlist_generation/smart_playlist_generator.py",
                "src/playlist_generation/playlist_wizard.py"
            ]
        }
    
    def analyze_file(self, filepath: str) -> Dict:
        """Analiza un archivo Python buscando issues comunes"""
        issues = []
        filepath = Path(filepath)
        
        if not filepath.exists():
            return {"file": str(filepath), "exists": False, "issues": []}
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Análisis básico de código Python
            for i, line in enumerate(lines, 1):
                # Buscar imports problemáticos
                if 'from PyQt5' in line:
                    issues.append({
                        "line": i,
                        "type": "compatibility",
                        "severity": "high",
                        "message": "Usando PyQt5 en lugar de PyQt6",
                        "suggestion": "Cambiar a PyQt6"
                    })
                
                # Buscar operaciones bloqueantes en UI
                if 'time.sleep' in line and 'thread' not in filepath.name.lower():
                    issues.append({
                        "line": i,
                        "type": "performance",
                        "severity": "medium",
                        "message": "time.sleep puede bloquear la UI",
                        "suggestion": "Usar QTimer o mover a thread separado"
                    })
                
                # Buscar SQL injection potencial
                if 'execute' in line and ('f"' in line or "f'" in line or '%' in line):
                    issues.append({
                        "line": i,
                        "type": "security",
                        "severity": "critical",
                        "message": "Posible SQL injection",
                        "suggestion": "Usar queries parametrizadas"
                    })
                
                # Buscar memory leaks comunes en Qt
                if 'deleteLater' not in line and any(x in line for x in ['QTimer', 'QThread', 'QAudioProbe']):
                    if 'self.' in line:
                        issues.append({
                            "line": i,
                            "type": "memory",
                            "severity": "medium",
                            "message": "Posible memory leak en objeto Qt",
                            "suggestion": "Asegurar cleanup con deleteLater()"
                        })
                
                # Buscar manejo de excepciones faltante
                if 'open(' in line and 'try' not in lines[max(0, i-3):i]:
                    issues.append({
                        "line": i,
                        "type": "error_handling",
                        "severity": "low",
                        "message": "Archivo abierto sin manejo de excepciones",
                        "suggestion": "Envolver en try-except"
                    })
                
                # Específico para MAP - verificar caché en análisis
                if 'hamms' in filepath.name.lower() or 'analyzer' in filepath.name.lower():
                    if 'analyze' in line and 'cache' not in ''.join(lines[max(0, i-10):min(len(lines), i+10)]):
                        issues.append({
                            "line": i,
                            "type": "performance",
                            "severity": "medium",
                            "message": "Análisis sin caché detectado",
                            "suggestion": "Implementar caché para evitar re-análisis"
                        })
            
            return {
                "file": str(filepath),
                "exists": True,
                "lines": len(lines),
                "issues": issues
            }
            
        except Exception as e:
            logger.error(f"Error analizando {filepath}: {e}")
            return {
                "file": str(filepath),
                "exists": True,
                "error": str(e),
                "issues": []
            }
    
    def analyze_module_group(self, group_name: str) -> Dict:
        """Analiza un grupo de módulos"""
        logger.info(f"🔍 Analizando grupo: {group_name}")
        
        if group_name not in self.modules_map:
            logger.error(f"Grupo '{group_name}' no encontrado")
            return {}
        
        results = {
            "group": group_name,
            "files": [],
            "total_issues": 0,
            "by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0}
        }
        
        for filepath in self.modules_map[group_name]:
            file_result = self.analyze_file(self.app_path / filepath)
            results["files"].append(file_result)
            
            if "issues" in file_result:
                for issue in file_result["issues"]:
                    results["total_issues"] += 1
                    severity = issue.get("severity", "low")
                    results["by_severity"][severity] += 1
        
        return results
    
    def generate_report(self, results: Dict, output_file: str = None):
        """Genera un reporte markdown de los resultados"""
        report = f"# Análisis de Music Analyzer Pro\n\n"
        report += f"**Fecha**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"**Grupo**: {results.get('group', 'Unknown')}\n\n"
        
        report += "## Resumen\n\n"
        report += f"- **Total de Issues**: {results.get('total_issues', 0)}\n"
        report += f"- **Críticos**: {results['by_severity']['critical']}\n"
        report += f"- **Altos**: {results['by_severity']['high']}\n"
        report += f"- **Medios**: {results['by_severity']['medium']}\n"
        report += f"- **Bajos**: {results['by_severity']['low']}\n\n"
        
        report += "## Detalle por Archivo\n\n"
        
        for file_data in results.get("files", []):
            if not file_data.get("exists"):
                report += f"### ❌ {file_data['file']}\n"
                report += "Archivo no encontrado\n\n"
                continue
            
            if file_data.get("issues"):
                report += f"### ⚠️ {file_data['file']}\n"
                report += f"**Líneas**: {file_data.get('lines', 0)} | "
                report += f"**Issues**: {len(file_data['issues'])}\n\n"
                
                for issue in file_data["issues"]:
                    severity_icon = {
                        "critical": "🔴",
                        "high": "🟠",
                        "medium": "🟡",
                        "low": "🟢"
                    }.get(issue['severity'], "⚪")
                    
                    report += f"- {severity_icon} **Línea {issue['line']}** ({issue['type']}): {issue['message']}\n"
                    report += f"  - *Sugerencia*: {issue['suggestion']}\n"
            else:
                report += f"### ✅ {file_data['file']}\n"
                report += "Sin issues detectados\n\n"
        
        if output_file:
            output_path = self.analysis_dir / "reports" / output_file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report)
            logger.info(f"📝 Reporte guardado en: {output_path}")
        
        return report
    
    def analyze_all(self):
        """Analiza todos los módulos de MAP"""
        logger.info("🚀 Iniciando análisis completo de Music Analyzer Pro...")
        
        all_results = {
            "timestamp": datetime.now().isoformat(),
            "groups": {},
            "total_issues": 0,
            "summary": {"critical": 0, "high": 0, "medium": 0, "low": 0}
        }
        
        for group_name in self.modules_map.keys():
            logger.info(f"\n{'='*50}")
            logger.info(f"Analizando grupo: {group_name.upper()}")
            logger.info(f"{'='*50}")
            
            results = self.analyze_module_group(group_name)
            all_results["groups"][group_name] = results
            all_results["total_issues"] += results.get("total_issues", 0)
            
            for severity in ["critical", "high", "medium", "low"]:
                all_results["summary"][severity] += results["by_severity"][severity]
            
            # Generar reporte individual
            self.generate_report(results, f"{group_name}_analysis.md")
            
            # Pausa entre grupos
            time.sleep(2)
        
        # Generar reporte final
        self.generate_final_report(all_results)
        
        return all_results
    
    def generate_final_report(self, all_results: Dict):
        """Genera el reporte final consolidado"""
        report = "# 📊 Reporte Final - Music Analyzer Pro\n\n"
        report += f"**Fecha de Análisis**: {all_results['timestamp']}\n\n"
        
        report += "## 📈 Resumen Ejecutivo\n\n"
        report += f"- **Total de Issues**: {all_results['total_issues']}\n"
        report += f"- **Críticos**: {all_results['summary']['critical']} 🔴\n"
        report += f"- **Altos**: {all_results['summary']['high']} 🟠\n"
        report += f"- **Medios**: {all_results['summary']['medium']} 🟡\n"
        report += f"- **Bajos**: {all_results['summary']['low']} 🟢\n\n"
        
        if all_results['summary']['critical'] > 0:
            report += "### ⚠️ ATENCIÓN: Issues Críticos Detectados\n"
            report += "Se encontraron problemas de seguridad o estabilidad que requieren atención inmediata.\n\n"
        
        report += "## 📦 Análisis por Grupo\n\n"
        
        for group_name, results in all_results["groups"].items():
            icon = {
                "core": "🎹",
                "audio": "🎵",
                "ui": "🖥️",
                "ai": "🤖",
                "playlist": "🎼"
            }.get(group_name, "📁")
            
            report += f"### {icon} {group_name.upper()}\n"
            report += f"- Issues: {results['total_issues']}\n"
            report += f"- Distribución: "
            report += f"C:{results['by_severity']['critical']} | "
            report += f"H:{results['by_severity']['high']} | "
            report += f"M:{results['by_severity']['medium']} | "
            report += f"L:{results['by_severity']['low']}\n\n"
        
        report += "## 📝 Recomendaciones\n\n"
        
        if all_results['summary']['critical'] > 0:
            report += "1. **URGENTE**: Resolver issues críticos de seguridad\n"
        if all_results['summary']['high'] > 5:
            report += "2. **Alta Prioridad**: Corregir problemas de compatibilidad PyQt6\n"
        if all_results['total_issues'] > 50:
            report += "3. **Refactoring**: Considerar refactorización de módulos con muchos issues\n"
        
        report += "\n## 📄 Reportes Detallados\n\n"
        report += "Ver archivos individuales en `analysis/reports/`:\n"
        for group in all_results["groups"].keys():
            report += f"- `{group}_analysis.md`\n"
        
        # Guardar reporte final
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        final_path = self.analysis_dir / f"FINAL_REPORT_{timestamp}.md"
        with open(final_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        # También guardar JSON
        json_path = self.analysis_dir / f"FINAL_REPORT_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Reporte final guardado: {final_path}")
        print(f"\n📊 Reporte final disponible en: {final_path}")

def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Analizador de código para Music Analyzer Pro'
    )
    
    parser.add_argument(
        '--group',
        choices=['core', 'audio', 'ui', 'ai', 'playlist'],
        help='Analizar solo un grupo específico de módulos'
    )
    
    parser.add_argument(
        '--report-only',
        action='store_true',
        help='Solo mostrar reportes existentes'
    )
    
    args = parser.parse_args()
    
    analyzer = MAPAnalyzer()
    
    if args.report_only:
        reports = list(Path("analysis/reports").glob("*.md"))
        if reports:
            print("\n📊 Reportes disponibles:")
            for report in reports:
                print(f"  - {report.name}")
        else:
            print("No hay reportes disponibles aún")
    elif args.group:
        results = analyzer.analyze_module_group(args.group)
        report = analyzer.generate_report(results, f"{args.group}_analysis.md")
        print(report)
    else:
        analyzer.analyze_all()

if __name__ == "__main__":
    main()