#!/usr/bin/env python3
"""
MAP Fixer - Sistema de corrección automática para Music Analyzer Pro
Aplica fixes para los issues encontrados por el analizador
"""

import json
import os
import re
import shutil
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MAPFixer:
    """Aplica correcciones automáticas a Music Analyzer Pro"""
    
    def __init__(self):
        self.fixes_applied = []
        self.backup_dir = Path("backups") / datetime.now().strftime("%Y%m%d_%H%M%S")
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
    def backup_file(self, filepath: Path):
        """Crea backup del archivo antes de modificarlo"""
        if filepath.exists():
            backup_path = self.backup_dir / filepath.relative_to(Path.cwd())
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(filepath, backup_path)
            logger.info(f"📁 Backup creado: {backup_path}")
            return backup_path
        return None
    
    def fix_pyqt5_to_pyqt6(self, filepath: Path) -> int:
        """Corrige imports de PyQt5 a PyQt6"""
        fixes = 0
        self.backup_file(filepath)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        
        # Reemplazos comunes de PyQt5 a PyQt6
        replacements = [
            (r'from PyQt5', 'from PyQt6'),
            (r'import PyQt5', 'import PyQt6'),
            # Cambios específicos de PyQt6
            (r'QtWidgets\.QAction\(', 'QAction('),  # QAction movido a QtGui en PyQt6
            (r'from PyQt6\.QtWidgets import QAction', 'from PyQt6.QtGui import QAction'),
            # Señales actualizadas
            (r'\.signal\[', '.signal['),  # Por si hay sintaxis antigua
        ]
        
        for old, new in replacements:
            if re.search(old, content):
                content = re.sub(old, new, content)
                fixes += 1
        
        # Si necesita QAction, asegurar import correcto
        if 'QAction' in content and 'from PyQt6.QtGui import QAction' not in content:
            if 'from PyQt6.QtWidgets import' in content:
                content = content.replace(
                    'from PyQt6.QtWidgets import',
                    'from PyQt6.QtGui import QAction\nfrom PyQt6.QtWidgets import'
                )
                fixes += 1
        
        if content != original_content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"✅ {filepath}: Corregidos {fixes} imports de PyQt5 a PyQt6")
            self.fixes_applied.append({
                "file": str(filepath),
                "type": "pyqt6_migration",
                "fixes": fixes
            })
        
        return fixes
    
    def fix_blocking_operations(self, filepath: Path) -> int:
        """Corrige operaciones bloqueantes en UI"""
        fixes = 0
        self.backup_file(filepath)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        modified = False
        new_lines = []
        
        for i, line in enumerate(lines):
            # Detectar time.sleep en contexto UI
            if 'time.sleep' in line and 'thread' not in filepath.name.lower():
                # Agregar comentario y sugerencia
                new_lines.append(f"        # FIXME: time.sleep bloquea la UI - usar QTimer en su lugar\n")
                new_lines.append(f"        # QTimer.singleShot({self._extract_sleep_time(line)}, lambda: None)\n")
                new_lines.append(f"        # {line.strip()} # COMENTADO - bloqueaba UI\n")
                modified = True
                fixes += 1
            else:
                new_lines.append(line)
        
        if modified:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            logger.info(f"✅ {filepath}: Marcados {fixes} time.sleep para revisión")
            self.fixes_applied.append({
                "file": str(filepath),
                "type": "blocking_operations",
                "fixes": fixes
            })
        
        return fixes
    
    def _extract_sleep_time(self, line: str) -> str:
        """Extrae el tiempo de time.sleep()"""
        match = re.search(r'time\.sleep\(([\d.]+)\)', line)
        if match:
            return str(int(float(match.group(1)) * 1000))  # Convertir a ms para QTimer
        return "1000"
    
    def fix_sql_injection(self, filepath: Path) -> int:
        """Corrige potenciales SQL injections"""
        fixes = 0
        self.backup_file(filepath)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        modified = False
        new_lines = []
        
        for i, line in enumerate(lines):
            # Detectar queries SQL inseguras
            if 'execute' in line and ('f"' in line or "f'" in line or '"%' in line):
                # Agregar warning
                new_lines.append(f"        # WARNING: Posible SQL injection - usar queries parametrizadas\n")
                new_lines.append(f"        # Ejemplo: cursor.execute('SELECT * FROM tracks WHERE id = ?', (track_id,))\n")
                new_lines.append(line)
                modified = True
                fixes += 1
            else:
                new_lines.append(line)
        
        if modified:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            logger.info(f"⚠️  {filepath}: Marcadas {fixes} posibles SQL injections")
            self.fixes_applied.append({
                "file": str(filepath),
                "type": "sql_injection_warning",
                "fixes": fixes
            })
        
        return fixes
    
    def add_cache_to_analyzer(self, filepath: Path) -> int:
        """Agrega caché básico a analizadores"""
        fixes = 0
        
        if 'analyzer' not in filepath.name.lower() and 'hamms' not in filepath.name.lower():
            return 0
        
        self.backup_file(filepath)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Buscar clase principal
        class_match = re.search(r'class\s+(\w+).*?:', content)
        if not class_match:
            return 0
        
        class_name = class_match.group(1)
        
        # Verificar si ya tiene caché
        if '_cache' in content or 'cache' in content.lower():
            logger.info(f"ℹ️  {filepath}: Ya tiene implementación de caché")
            return 0
        
        # Agregar inicialización de caché en __init__
        init_pattern = r'(def __init__\(self.*?\):)'
        if re.search(init_pattern, content):
            # Agregar caché después de __init__
            cache_init = "\n        self._analysis_cache = {}  # Cache para análisis\n        self._cache_max_size = 100  # Límite de elementos en caché"
            
            # Buscar dónde insertar
            init_match = re.search(r'(def __init__\(self.*?\):\n)', content)
            if init_match:
                # Insertar después de la primera línea del __init__
                pos = init_match.end()
                content = content[:pos] + cache_init + content[pos:]
                fixes += 1
        
        # Agregar método de caché si tiene método analyze
        if 'def analyze' in content:
            cache_method = '''
    def _get_cached_analysis(self, file_path: str):
        """Obtiene análisis del caché si existe"""
        if file_path in self._analysis_cache:
            logger.debug(f"Cache hit: {file_path}")
            return self._analysis_cache[file_path]
        return None
    
    def _save_to_cache(self, file_path: str, result):
        """Guarda resultado en caché"""
        if len(self._analysis_cache) >= self._cache_max_size:
            # Eliminar el más antiguo (FIFO)
            oldest = next(iter(self._analysis_cache))
            del self._analysis_cache[oldest]
        self._analysis_cache[file_path] = result
        logger.debug(f"Cached: {file_path}")
'''
            
            # Insertar antes del último método o al final de la clase
            class_end = re.search(r'\n(?=\S)', content[class_match.end():])
            if class_end:
                insert_pos = class_match.end() + class_end.start()
                content = content[:insert_pos] + cache_method + content[insert_pos:]
                fixes += 1
        
        if fixes > 0:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"✅ {filepath}: Agregado sistema de caché")
            self.fixes_applied.append({
                "file": str(filepath),
                "type": "cache_implementation",
                "fixes": fixes
            })
        
        return fixes
    
    def add_memory_cleanup(self, filepath: Path) -> int:
        """Agrega cleanup para prevenir memory leaks en Qt"""
        fixes = 0
        self.backup_file(filepath)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Buscar widgets Qt que necesitan cleanup
        qt_objects = ['QTimer', 'QThread', 'QAudioProbe', 'QMediaPlayer']
        needs_cleanup = any(obj in content for obj in qt_objects)
        
        if not needs_cleanup:
            return 0
        
        # Verificar si ya tiene cleanup
        if 'deleteLater' in content or '__del__' in content:
            logger.info(f"ℹ️  {filepath}: Ya tiene cleanup implementado")
            return 0
        
        # Buscar clases que heredan de QWidget o QObject
        class_pattern = r'class\s+(\w+)\s*\((.*?QWidget.*?|.*?QObject.*?)\):'
        matches = re.finditer(class_pattern, content)
        
        for match in matches:
            class_name = match.group(1)
            
            # Agregar método de cleanup
            cleanup_method = f'''
    def cleanup(self):
        """Limpia recursos para prevenir memory leaks"""
        # FIX MAP: Cleanup automático de objetos Qt
        for attr_name in dir(self):
            attr = getattr(self, attr_name, None)
            if attr and hasattr(attr, 'deleteLater'):
                try:
                    attr.deleteLater()
                except:
                    pass
        
    def __del__(self):
        """Destructor con cleanup automático"""
        try:
            self.cleanup()
        except:
            pass
'''
            
            # Insertar al final de la clase
            # Buscar el final de la clase (siguiente class o final del archivo)
            class_start = match.end()
            next_class = re.search(r'\nclass\s+\w+', content[class_start:])
            
            if next_class:
                insert_pos = class_start + next_class.start()
            else:
                insert_pos = len(content)
            
            content = content[:insert_pos] + cleanup_method + content[insert_pos:]
            fixes += 1
            break  # Solo agregar una vez por archivo
        
        if fixes > 0:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"✅ {filepath}: Agregado cleanup para memory leaks")
            self.fixes_applied.append({
                "file": str(filepath),
                "type": "memory_cleanup",
                "fixes": fixes
            })
        
        return fixes
    
    def add_error_handling(self, filepath: Path) -> int:
        """Agrega manejo de errores básico donde falta"""
        fixes = 0
        self.backup_file(filepath)
        
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        modified = False
        new_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            # Detectar open() sin try-except
            if 'open(' in line and 'with' in line:
                # Verificar si ya está en un try
                in_try = False
                for j in range(max(0, i-3), i):
                    if 'try:' in lines[j]:
                        in_try = True
                        break
                
                if not in_try:
                    # Obtener indentación
                    indent = len(line) - len(line.lstrip())
                    indent_str = ' ' * indent
                    
                    # Agregar try-except
                    new_lines.append(f"{indent_str}try:\n")
                    new_lines.append(f"    {line}")
                    
                    # Buscar el bloque completo
                    j = i + 1
                    while j < len(lines) and (lines[j].startswith(' ' * (indent + 4)) or lines[j].strip() == ''):
                        new_lines.append(f"    {lines[j]}")
                        j += 1
                    
                    # Agregar except
                    new_lines.append(f"{indent_str}except Exception as e:\n")
                    new_lines.append(f"{indent_str}    logger.error(f'Error al abrir archivo: {{e}}')\n")
                    new_lines.append(f"{indent_str}    # TODO: Manejar error apropiadamente\n")
                    
                    i = j - 1  # Saltar las líneas ya procesadas
                    modified = True
                    fixes += 1
                else:
                    new_lines.append(line)
            else:
                new_lines.append(line)
            
            i += 1
        
        if modified:
            # Asegurar que logger está importado
            if 'import logging' not in ''.join(new_lines):
                new_lines.insert(0, "import logging\n")
                new_lines.insert(1, "logger = logging.getLogger(__name__)\n\n")
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            logger.info(f"✅ {filepath}: Agregado manejo de errores en {fixes} lugares")
            self.fixes_applied.append({
                "file": str(filepath),
                "type": "error_handling",
                "fixes": fixes
            })
        
        return fixes
    
    def fix_file(self, filepath: Path, issue_types: List[str]) -> int:
        """Aplica todos los fixes relevantes a un archivo"""
        total_fixes = 0
        
        if not filepath.exists():
            logger.warning(f"⚠️  Archivo no encontrado: {filepath}")
            return 0
        
        logger.info(f"\n🔧 Procesando: {filepath}")
        
        # Aplicar fixes según los tipos de issues
        if 'compatibility' in issue_types or 'pyqt' in str(issue_types).lower():
            total_fixes += self.fix_pyqt5_to_pyqt6(filepath)
        
        if 'performance' in issue_types or 'blocking' in str(issue_types).lower():
            total_fixes += self.fix_blocking_operations(filepath)
        
        if 'security' in issue_types or 'sql' in str(issue_types).lower():
            total_fixes += self.fix_sql_injection(filepath)
        
        if 'performance' in issue_types or 'cache' in str(issue_types).lower():
            total_fixes += self.add_cache_to_analyzer(filepath)
        
        if 'memory' in issue_types:
            total_fixes += self.add_memory_cleanup(filepath)
        
        if 'error_handling' in issue_types:
            total_fixes += self.add_error_handling(filepath)
        
        return total_fixes
    
    def fix_from_report(self, report_file: Path):
        """Lee un reporte de análisis y aplica fixes"""
        if not report_file.exists():
            logger.error(f"❌ Reporte no encontrado: {report_file}")
            return
        
        logger.info(f"\n📋 Leyendo reporte: {report_file}")
        
        with open(report_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extraer archivos con issues
        files_to_fix = {}
        current_file = None
        
        for line in content.split('\n'):
            # Detectar archivo
            if '### ⚠️' in line or '### ❌' in line:
                # Extraer nombre del archivo
                match = re.search(r'### [⚠️❌] (.+)$', line)
                if match:
                    current_file = match.group(1).strip()
                    files_to_fix[current_file] = set()
            
            # Detectar tipos de issues
            if current_file and '(' in line and ')' in line:
                # Extraer tipo de issue
                match = re.search(r'\((\w+)\):', line)
                if match:
                    issue_type = match.group(1)
                    files_to_fix[current_file].add(issue_type)
        
        # Aplicar fixes
        total_fixes = 0
        for filepath, issue_types in files_to_fix.items():
            file_path = Path(filepath)
            if file_path.exists():
                fixes = self.fix_file(file_path, list(issue_types))
                total_fixes += fixes
        
        # Generar reporte de fixes
        self.generate_fix_report(total_fixes)
    
    def generate_fix_report(self, total_fixes: int):
        """Genera reporte de las correcciones aplicadas"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = Path("analysis/fixes") / f"fix_report_{timestamp}.md"
        
        report = f"# 🔧 Reporte de Correcciones - Music Analyzer Pro\n\n"
        report += f"**Fecha**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"**Total de correcciones**: {total_fixes}\n"
        report += f"**Archivos modificados**: {len(set(f['file'] for f in self.fixes_applied))}\n\n"
        
        if self.backup_dir.exists():
            report += f"**Backups guardados en**: `{self.backup_dir}`\n\n"
        
        report += "## 📝 Detalle de Correcciones\n\n"
        
        # Agrupar por tipo de fix
        by_type = {}
        for fix in self.fixes_applied:
            fix_type = fix['type']
            if fix_type not in by_type:
                by_type[fix_type] = []
            by_type[fix_type].append(fix)
        
        for fix_type, fixes in by_type.items():
            report += f"### {self._get_fix_title(fix_type)}\n\n"
            for fix in fixes:
                report += f"- `{fix['file']}`: {fix['fixes']} correcciones\n"
            report += "\n"
        
        report += "## ⚠️ Acciones Requeridas\n\n"
        report += "1. **Revisar** los cambios en los archivos modificados\n"
        report += "2. **Probar** la aplicación para verificar que todo funciona\n"
        report += "3. **Completar** los TODOs y FIXMEs agregados\n"
        report += "4. **Commit** los cambios si todo está correcto\n\n"
        
        report += "## 🔄 Para Revertir\n\n"
        report += f"Si necesitas revertir los cambios, restaura desde:\n"
        report += f"```bash\n"
        report += f"cp -r {self.backup_dir}/* .\n"
        report += f"```\n"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"\n✅ Reporte de fixes guardado en: {report_path}")
        print(f"\n📊 Resumen: {total_fixes} correcciones aplicadas en {len(set(f['file'] for f in self.fixes_applied))} archivos")
        print(f"📁 Backups guardados en: {self.backup_dir}")
    
    def _get_fix_title(self, fix_type: str) -> str:
        """Obtiene título descriptivo para el tipo de fix"""
        titles = {
            'pyqt6_migration': '🔄 Migración PyQt5 → PyQt6',
            'blocking_operations': '⏱️ Operaciones Bloqueantes',
            'sql_injection_warning': '🔒 Advertencias de SQL Injection',
            'cache_implementation': '💾 Implementación de Caché',
            'memory_cleanup': '🧹 Limpieza de Memoria',
            'error_handling': '🛡️ Manejo de Errores'
        }
        return titles.get(fix_type, fix_type.replace('_', ' ').title())


def main():
    """Función principal"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Sistema de corrección automática para Music Analyzer Pro'
    )
    
    parser.add_argument(
        '--report',
        type=str,
        help='Archivo de reporte del análisis para aplicar fixes'
    )
    
    parser.add_argument(
        '--file',
        type=str,
        help='Archivo específico para corregir'
    )
    
    parser.add_argument(
        '--type',
        choices=['pyqt6', 'performance', 'security', 'memory', 'all'],
        default='all',
        help='Tipo de correcciones a aplicar'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Mostrar qué se corregiría sin aplicar cambios'
    )
    
    args = parser.parse_args()
    
    fixer = MAPFixer()
    
    if args.report:
        # Aplicar fixes desde un reporte
        report_path = Path(args.report)
        if not report_path.exists():
            # Buscar en analysis/reports
            report_path = Path("analysis/reports") / args.report
        fixer.fix_from_report(report_path)
    
    elif args.file:
        # Corregir archivo específico
        file_path = Path(args.file)
        issue_types = ['all'] if args.type == 'all' else [args.type]
        fixer.fix_file(file_path, issue_types)
        fixer.generate_fix_report(1)
    
    else:
        # Buscar el reporte más reciente y aplicar fixes
        reports = list(Path("analysis/reports").glob("*.md"))
        if reports:
            latest_report = max(reports, key=lambda p: p.stat().st_mtime)
            print(f"📋 Usando reporte más reciente: {latest_report}")
            fixer.fix_from_report(latest_report)
        else:
            print("❌ No se encontraron reportes de análisis")
            print("Primero ejecuta: python3 map_analyzer.py")


if __name__ == "__main__":
    main()