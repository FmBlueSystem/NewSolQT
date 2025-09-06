#!/usr/bin/env python3
"""
Orquestador de Análisis y Reparación de Aplicaciones
Diseñado para trabajar con Claude CLI de manera eficiente
"""

import subprocess
import json
import time
import argparse
import sys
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

class AppAnalysisOrchestrator:
    """Orquesta el análisis y reparación modular de aplicaciones"""
    
    def __init__(self, app_path: str, config_path: str = ".claude-cli-config.yaml"):
        self.app_path = Path(app_path).resolve()
        self.config_path = Path(config_path)
        self.analysis_dir = Path("analysis")
        self.setup_directories()
        self.load_config()
        
    def setup_directories(self):
        """Crea la estructura de directorios necesaria"""
        dirs = [
            self.analysis_dir,
            self.analysis_dir / "reports",
            self.analysis_dir / "fixes",
            Path("prompts")
        ]
        for dir_path in dirs:
            dir_path.mkdir(exist_ok=True, parents=True)
            
    def load_config(self):
        """Carga configuración desde archivo YAML"""
        if self.config_path.exists():
            import yaml
            with open(self.config_path) as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self.get_default_config()
            self.save_config()
    
    def get_default_config(self) -> Dict:
        """Retorna configuración por defecto"""
        return {
            "analysis": {
                "max_context_size": 8000,
                "chunk_strategy": "modular",
                "pause_between_calls": 10,
                "max_issues_per_module": 10,
                "ignored_patterns": [
                    "node_modules/*",
                    "*.min.js",
                    "dist/*",
                    "build/*",
                    ".git/*",
                    "__pycache__/*"
                ],
                "focus_patterns": [
                    "src/**/*.{js,ts,jsx,tsx,py,java,cpp,c,go,rs}",
                    "lib/**/*.{js,ts,py}",
                    "app/**/*.{js,ts,jsx,tsx,py}"
                ],
                "module_detection": {
                    "by_folder": True,
                    "by_feature": True,
                    "max_size_per_module": 1000
                }
            }
        }
    
    def save_config(self):
        """Guarda la configuración actual"""
        import yaml
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)
    
    def map_application_structure(self) -> bool:
        """Primera fase: Mapea la estructura de la aplicación"""
        logger.info("🗺️  Mapeando estructura de la aplicación...")
        
        cmd = [
            "claude-cli", "run",
            "--prompt", "prompts/analyzer.md",
            "--context", str(self.app_path),
            "--task", "map-structure",
            "--output", str(self.analysis_dir / "app-structure.md")
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                logger.info("✅ Estructura mapeada exitosamente")
                self.parse_modules_from_structure()
                return True
            else:
                logger.error(f"❌ Error mapeando estructura: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            logger.error("⏰ Timeout al mapear estructura")
            return False
    
    def parse_modules_from_structure(self):
        """Extrae lista de módulos del mapeo de estructura"""
        structure_file = self.analysis_dir / "app-structure.md"
        if not structure_file.exists():
            logger.error("No se encontró archivo de estructura")
            return
        
        # Aquí implementarías la lógica para extraer módulos
        # Por ahora, un ejemplo simplificado:
        modules = self.detect_modules_automatically()
        
        modules_data = {
            "modules": modules,
            "total": len(modules),
            "created_at": datetime.now().isoformat()
        }
        
        with open(self.analysis_dir / "modules.json", 'w') as f:
            json.dump(modules_data, f, indent=2)
    
    def detect_modules_automatically(self) -> List[str]:
        """Detecta módulos automáticamente basándose en la estructura del proyecto"""
        modules = []
        
        # Buscar directorios principales que podrían ser módulos
        for pattern in ['src/*', 'app/*', 'lib/*', 'modules/*', 'components/*']:
            for path in self.app_path.glob(pattern):
                if path.is_dir() and not any(ignore in str(path) for ignore in self.config['analysis']['ignored_patterns']):
                    modules.append(path.name)
        
        # Si no se encuentran módulos, usar archivos principales
        if not modules:
            for ext in ['.py', '.js', '.ts', '.java']:
                for file in self.app_path.glob(f'*{ext}'):
                    if file.is_file():
                        modules.append(file.stem)
        
        return modules[:20]  # Limitar a 20 módulos inicialmente
    
    def get_modules(self) -> List[str]:
        """Obtiene lista de módulos a analizar"""
        modules_file = self.analysis_dir / "modules.json"
        
        if not modules_file.exists():
            if not self.map_application_structure():
                logger.error("No se pudo mapear la aplicación")
                return []
        
        with open(modules_file) as f:
            data = json.load(f)
            return data.get("modules", [])
    
    def analyze_module(self, module_name: str) -> bool:
        """Analiza un módulo específico"""
        logger.info(f"🔍 Analizando módulo: {module_name}")
        
        report_file = self.analysis_dir / f"reports/{module_name}.json"
        
        cmd = [
            "claude-cli", "run",
            "--prompt", "prompts/analyzer.md",
            "--context", str(self.app_path),
            "--module", module_name,
            "--max-tokens", "4000",
            "--timeout", "300",
            "--output", str(report_file)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                logger.info(f"✅ Módulo {module_name} analizado")
                self.process_analysis_report(module_name)
                return True
            else:
                logger.error(f"❌ Error analizando {module_name}: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.warning(f"⏰ Timeout analizando {module_name}")
            return False
        finally:
            # Pausa entre análisis
            time.sleep(self.config['analysis']['pause_between_calls'])
    
    def process_analysis_report(self, module_name: str):
        """Procesa el reporte de análisis y genera resumen"""
        report_file = self.analysis_dir / f"reports/{module_name}.json"
        
        if not report_file.exists():
            return
        
        try:
            with open(report_file) as f:
                report = json.load(f)
            
            # Generar resumen markdown
            summary = self.generate_module_summary(module_name, report)
            
            summary_file = self.analysis_dir / f"reports/{module_name}.md"
            with open(summary_file, 'w') as f:
                f.write(summary)
                
        except json.JSONDecodeError:
            logger.error(f"Error parseando reporte de {module_name}")
    
    def generate_module_summary(self, module_name: str, report: Dict) -> str:
        """Genera un resumen markdown del análisis del módulo"""
        summary = f"# Análisis del Módulo: {module_name}\n\n"
        summary += f"**Fecha**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        # Contar issues por severidad
        issues_by_severity = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        
        if "issues" in report:
            for issue in report["issues"]:
                severity = issue.get("severity", "low")
                issues_by_severity[severity] += 1
        
        summary += "## Resumen de Issues\n\n"
        summary += f"- 🔴 Critical: {issues_by_severity['critical']}\n"
        summary += f"- 🟠 High: {issues_by_severity['high']}\n"
        summary += f"- 🟡 Medium: {issues_by_severity['medium']}\n"
        summary += f"- 🟢 Low: {issues_by_severity['low']}\n\n"
        
        if "issues" in report and report["issues"]:
            summary += "## Detalle de Issues\n\n"
            for i, issue in enumerate(report["issues"], 1):
                summary += f"### Issue #{i}: {issue.get('function', 'Unknown')}\n"
                summary += f"- **Severidad**: {issue.get('severity', 'unknown')}\n"
                summary += f"- **Archivo**: `{issue.get('file', 'unknown')}`\n"
                summary += f"- **Línea**: {issue.get('line', 'N/A')}\n"
                summary += f"- **Problema**: {issue.get('issue', 'Sin descripción')}\n"
                summary += f"- **Solución Sugerida**: {issue.get('suggested_fix', 'N/A')}\n\n"
        
        return summary
    
    def fix_module_issues(self, module_name: str, max_fixes: int = 3) -> bool:
        """Corrige issues de un módulo"""
        report_file = self.analysis_dir / f"reports/{module_name}.json"
        
        if not report_file.exists():
            logger.info(f"No hay issues para {module_name}")
            return True
        
        logger.info(f"🔧 Corrigiendo issues en: {module_name}")
        
        cmd = [
            "claude-cli", "run",
            "--prompt", "prompts/fixer.md",
            "--context", str(self.app_path),
            "--module", module_name,
            "--report", str(report_file),
            "--max-fixes", str(max_fixes)
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            
            if result.returncode == 0:
                logger.info(f"✅ Issues corregidos en {module_name}")
                self.save_fix_log(module_name, result.stdout)
                return True
            else:
                logger.error(f"❌ Error corrigiendo {module_name}: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.warning(f"⏰ Timeout corrigiendo {module_name}")
            return False
        finally:
            time.sleep(self.config['analysis']['pause_between_calls'])
    
    def save_fix_log(self, module_name: str, output: str):
        """Guarda log de correcciones aplicadas"""
        fix_log_file = self.analysis_dir / f"fixes/{module_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        with open(fix_log_file, 'w') as f:
            f.write(output)
    
    def save_progress(self, current_index: int, modules: List[str]):
        """Guarda el progreso actual"""
        progress = {
            "total_modules": len(modules),
            "completed": current_index,
            "remaining": len(modules) - current_index,
            "last_module": modules[current_index - 1] if current_index > 0 else None,
            "timestamp": datetime.now().isoformat(),
            "percentage": round((current_index / len(modules)) * 100, 2)
        }
        
        with open(self.analysis_dir / "progress.json", 'w') as f:
            json.dump(progress, f, indent=2)
        
        logger.info(f"💾 Progreso guardado: {progress['percentage']}% completado")
    
    def load_progress(self) -> Optional[Dict]:
        """Carga el progreso guardado"""
        progress_file = self.analysis_dir / "progress.json"
        if progress_file.exists():
            with open(progress_file) as f:
                return json.load(f)
        return None
    
    def generate_final_report(self):
        """Genera un reporte final consolidado"""
        logger.info("📊 Generando reporte final...")
        
        report = {
            "app_path": str(self.app_path),
            "analysis_date": datetime.now().isoformat(),
            "modules_analyzed": [],
            "total_issues": 0,
            "issues_by_severity": {"critical": 0, "high": 0, "medium": 0, "low": 0},
            "fixed_issues": 0
        }
        
        # Recopilar información de todos los módulos
        for report_file in (self.analysis_dir / "reports").glob("*.json"):
            try:
                with open(report_file) as f:
                    module_report = json.load(f)
                    
                module_name = report_file.stem
                report["modules_analyzed"].append(module_name)
                
                if "issues" in module_report:
                    report["total_issues"] += len(module_report["issues"])
                    for issue in module_report["issues"]:
                        severity = issue.get("severity", "low")
                        report["issues_by_severity"][severity] += 1
                        
            except json.JSONDecodeError:
                continue
        
        # Generar reporte markdown
        final_report = self.format_final_report(report)
        
        report_file = self.analysis_dir / f"FINAL_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        with open(report_file, 'w') as f:
            f.write(final_report)
        
        logger.info(f"✅ Reporte final generado: {report_file}")
        
        # También guardar versión JSON
        json_report_file = self.analysis_dir / f"FINAL_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(json_report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        return report_file
    
    def format_final_report(self, report: Dict) -> str:
        """Formatea el reporte final en markdown"""
        md = f"# 📊 Reporte Final de Análisis\n\n"
        md += f"**Aplicación**: `{report['app_path']}`\n"
        md += f"**Fecha de Análisis**: {report['analysis_date']}\n\n"
        
        md += "## 📈 Resumen Ejecutivo\n\n"
        md += f"- **Módulos Analizados**: {len(report['modules_analyzed'])}\n"
        md += f"- **Total de Issues**: {report['total_issues']}\n"
        md += f"- **Issues Corregidos**: {report['fixed_issues']}\n\n"
        
        md += "## 🎯 Issues por Severidad\n\n"
        md += f"- 🔴 **Critical**: {report['issues_by_severity']['critical']}\n"
        md += f"- 🟠 **High**: {report['issues_by_severity']['high']}\n"
        md += f"- 🟡 **Medium**: {report['issues_by_severity']['medium']}\n"
        md += f"- 🟢 **Low**: {report['issues_by_severity']['low']}\n\n"
        
        md += "## 📦 Módulos Analizados\n\n"
        for module in report['modules_analyzed']:
            md += f"- ✅ {module}\n"
        
        md += "\n## 🔍 Detalles por Módulo\n\n"
        md += "Ver reportes individuales en `analysis/reports/`\n\n"
        
        md += "## 📝 Recomendaciones\n\n"
        if report['issues_by_severity']['critical'] > 0:
            md += "- ⚠️ **URGENTE**: Resolver issues críticos inmediatamente\n"
        if report['issues_by_severity']['high'] > 5:
            md += "- 🔴 Priorizar corrección de issues de alta severidad\n"
        if report['total_issues'] > 50:
            md += "- 📋 Considerar refactorización de módulos con muchos issues\n"
        
        return md
    
    def run(self, resume: bool = False, only_module: Optional[str] = None):
        """Proceso principal de análisis y reparación"""
        logger.info("🚀 Iniciando orquestador de análisis...")
        
        modules = self.get_modules()
        
        if not modules:
            logger.error("No se encontraron módulos para analizar")
            return
        
        if only_module:
            if only_module in modules:
                modules = [only_module]
            else:
                logger.error(f"Módulo '{only_module}' no encontrado")
                return
        
        start_index = 0
        if resume:
            progress = self.load_progress()
            if progress:
                start_index = progress['completed']
                logger.info(f"Resumiendo desde módulo {start_index + 1}")
        
        logger.info(f"📦 Total de módulos a procesar: {len(modules)}")
        
        for i in range(start_index, len(modules)):
            module = modules[i]
            logger.info(f"\n{'='*50}")
            logger.info(f"Procesando módulo {i+1}/{len(modules)}: {module}")
            logger.info(f"{'='*50}\n")
            
            # Analizar módulo
            if self.analyze_module(module):
                # Corregir issues si los hay
                self.fix_module_issues(module)
            
            # Guardar progreso
            self.save_progress(i + 1, modules)
            
            # Checkpoint cada 5 módulos
            if (i + 1) % 5 == 0:
                logger.info("💾 Checkpoint alcanzado. Puedes detener y continuar después.")
                logger.info(f"Progreso: {((i + 1) / len(modules)) * 100:.1f}%")
        
        # Generar reporte final
        self.generate_final_report()
        logger.info("✅ Análisis completado!")

def main():
    """Función principal con interfaz de línea de comandos"""
    parser = argparse.ArgumentParser(
        description='Orquestador de Análisis y Reparación de Aplicaciones'
    )
    
    parser.add_argument(
        'app_path',
        help='Ruta a la aplicación a analizar'
    )
    
    parser.add_argument(
        '--resume',
        action='store_true',
        help='Continuar desde el último checkpoint'
    )
    
    parser.add_argument(
        '--only',
        metavar='MODULE',
        help='Analizar solo un módulo específico'
    )
    
    parser.add_argument(
        '--report',
        action='store_true',
        help='Solo generar reporte final sin análisis'
    )
    
    parser.add_argument(
        '--config',
        default='.claude-cli-config.yaml',
        help='Archivo de configuración'
    )
    
    args = parser.parse_args()
    
    # Verificar que la ruta existe
    if not Path(args.app_path).exists():
        logger.error(f"La ruta '{args.app_path}' no existe")
        sys.exit(1)
    
    # Crear orquestador
    orchestrator = AppAnalysisOrchestrator(args.app_path, args.config)
    
    # Ejecutar según los argumentos
    if args.report:
        orchestrator.generate_final_report()
    else:
        orchestrator.run(resume=args.resume, only_module=args.only)

if __name__ == "__main__":
    main()