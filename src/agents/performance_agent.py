"""
Performance Agent - Specialized agent for performance optimization
"""

import re
import ast
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass
from collections import defaultdict

from .report_processor import Issue
from .issue_resolver import FixResult


@dataclass
class PerformanceIssue:
    """Represents a performance issue"""
    file_path: str
    line_number: int
    issue_type: str
    severity: str
    description: str
    impact: str
    fix_suggestion: str
    estimated_improvement: Optional[str] = None


@dataclass
class CacheImplementation:
    """Cache implementation details"""
    cache_type: str  # 'lru', 'simple', 'timed'
    max_size: Optional[int] = None
    ttl_seconds: Optional[int] = None


class PerformanceAgent:
    """Specialized agent for performance optimization"""
    
    # Expensive operation patterns
    EXPENSIVE_OPERATIONS = [
        r'librosa\.\w+\(',           # Librosa audio processing
        r'soundfile\.\w+\(',         # Soundfile operations  
        r'numpy\.fft\.',             # FFT operations
        r'scipy\.\w+\.',             # SciPy operations
        r'cv2\.\w+\(',              # OpenCV operations
        r'PIL\.\w+\.',              # PIL/Pillow operations
        r'requests\.(get|post)\(',   # HTTP requests
        r'sqlite3\.\w+\(',          # Database operations
        r'json\.loads?\(',          # JSON parsing
        r'pickle\.loads?\(',        # Pickle operations
    ]
    
    # Loop patterns that might benefit from optimization
    INEFFICIENT_LOOP_PATTERNS = [
        r'for.*in.*range\(len\(',    # for i in range(len(x))
        r'while.*len\(',             # while len(x) > 0
        r'for.*in.*\.keys\(\):',     # for key in dict.keys()
    ]
    
    # Memory inefficient patterns
    MEMORY_INEFFICIENT_PATTERNS = [
        r'\[\s*.*\s*for.*in.*\]',    # List comprehension that could be generator
        r'\.readlines\(\)',          # Reading all lines at once
        r'\.read\(\)',              # Reading entire file
        r'\+\s*\[',                 # List concatenation with +
    ]
    
    def __init__(self):
        self.performance_issues = []
        self.cache_candidates = []
        
    def analyze_file(self, file_path: str) -> List[PerformanceIssue]:
        """Analyze a file for performance issues"""
        issues = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.splitlines()
        except (FileNotFoundError, UnicodeDecodeError):
            return issues
        
        # Analyze different types of performance issues
        issues.extend(self._check_expensive_operations(file_path, lines))
        issues.extend(self._check_inefficient_loops(file_path, lines))
        issues.extend(self._check_memory_inefficiency(file_path, lines))
        issues.extend(self._check_database_performance(file_path, lines))
        issues.extend(self._check_io_performance(file_path, lines))
        
        return issues
    
    def _check_expensive_operations(self, file_path: str, lines: List[str]) -> List[PerformanceIssue]:
        """Check for expensive operations that should be cached"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            for pattern in self.EXPENSIVE_OPERATIONS:
                if re.search(pattern, line):
                    # Check if already cached (look for cache decorators or cache logic)
                    context_lines = lines[max(0, line_num-3):line_num+3]
                    context = '\n'.join(context_lines)
                    
                    if not self._has_caching(context):
                        operation = re.search(pattern, line).group(0)
                        
                        issues.append(PerformanceIssue(
                            file_path=file_path,
                            line_number=line_num,
                            issue_type="expensive_operation",
                            severity="medio",
                            description=f"Operación costosa sin cache: {operation}",
                            impact="Retraso en respuesta, uso excesivo de CPU",
                            fix_suggestion="Implementar cache para evitar re-cálculos",
                            estimated_improvement="50-90% reducción en tiempo de procesamiento"
                        ))
                    break
        
        return issues
    
    def _check_inefficient_loops(self, file_path: str, lines: List[str]) -> List[PerformanceIssue]:
        """Check for inefficient loop patterns"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            for pattern in self.INEFFICIENT_LOOP_PATTERNS:
                if re.search(pattern, line):
                    if 'range(len(' in line:
                        issues.append(PerformanceIssue(
                            file_path=file_path,
                            line_number=line_num,
                            issue_type="inefficient_loop",
                            severity="bajo",
                            description="Uso de range(len()) en lugar de enumerate",
                            impact="Código menos legible y ligeramente menos eficiente",
                            fix_suggestion="Usar enumerate() en lugar de range(len())",
                            estimated_improvement="5-10% mejora en legibilidad"
                        ))
                    elif '.keys():' in line:
                        issues.append(PerformanceIssue(
                            file_path=file_path,
                            line_number=line_num,
                            issue_type="inefficient_loop",
                            severity="bajo",
                            description="Iteración innecesaria sobre dict.keys()",
                            impact="Operaciones de diccionario adicionales",
                            fix_suggestion="Iterar directamente sobre el diccionario",
                            estimated_improvement="10-15% mejora en velocidad de loop"
                        ))
                    break
        
        return issues
    
    def _check_memory_inefficiency(self, file_path: str, lines: List[str]) -> List[PerformanceIssue]:
        """Check for memory inefficient patterns"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            if '.readlines()' in line:
                issues.append(PerformanceIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="memory_inefficient",
                    severity="medio",
                    description="Lectura de archivo completo en memoria",
                    impact="Alto uso de memoria para archivos grandes",
                    fix_suggestion="Usar iteración línea por línea o generadores",
                    estimated_improvement="Reducción significativa de memoria"
                ))
            
            elif re.search(r'\+\s*\[.*\]', line):
                issues.append(PerformanceIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="memory_inefficient", 
                    severity="bajo",
                    description="Concatenación de listas con operador +",
                    impact="Creación de nuevas listas en cada operación",
                    fix_suggestion="Usar list.extend() o list comprehension",
                    estimated_improvement="20-30% mejora en velocidad"
                ))
        
        return issues
    
    def _check_database_performance(self, file_path: str, lines: List[str]) -> List[PerformanceIssue]:
        """Check for database performance issues"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for N+1 queries pattern
            if 'cursor.execute(' in line and 'for ' in lines[max(0, line_num-3):line_num]:
                issues.append(PerformanceIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="database_performance",
                    severity="alto",
                    description="Posible problema N+1 en consultas de base de datos",
                    impact="Múltiples consultas innecesarias a la base de datos",
                    fix_suggestion="Usar JOIN o consultas batch",
                    estimated_improvement="50-95% reducción en consultas DB"
                ))
            
            # Check for missing indexes (heuristic)
            elif 'SELECT' in line.upper() and 'WHERE' in line.upper():
                issues.append(PerformanceIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="database_performance",
                    severity="medio",
                    description="Consulta con WHERE - verificar índices",
                    impact="Consultas lentas sin índices apropiados",
                    fix_suggestion="Verificar que existen índices en columnas de filtro",
                    estimated_improvement="10-100x mejora en velocidad de consulta"
                ))
        
        return issues
    
    def _check_io_performance(self, file_path: str, lines: List[str]) -> List[PerformanceIssue]:
        """Check for I/O performance issues"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for multiple file opens/closes
            if 'open(' in line:
                # Look for similar opens in nearby lines
                nearby_opens = [i for i, l in enumerate(lines[max(0, line_num-5):line_num+5], 
                                                     max(0, line_num-5)) if 'open(' in l]
                
                if len(nearby_opens) > 1:
                    issues.append(PerformanceIssue(
                        file_path=file_path,
                        line_number=line_num,
                        issue_type="io_performance",
                        severity="medio",
                        description="Múltiples operaciones de archivo cercanas",
                        impact="Overhead de I/O innecesario",
                        fix_suggestion="Consolidar operaciones de archivo o usar context manager",
                        estimated_improvement="20-40% reducción en operaciones I/O"
                    ))
        
        return issues
    
    def _has_caching(self, context: str) -> bool:
        """Check if context shows caching implementation"""
        cache_indicators = [
            '@cache', '@lru_cache', '@functools.lru_cache',
            'cache.get', 'cache.set', '_cache',
            'if.*in.*cache', r'cache\[', 'cached_'
        ]
        
        for indicator in cache_indicators:
            if re.search(indicator, context, re.IGNORECASE):
                return True
        return False
    
    def implement_cache(self, file_path: str, line_number: int, cache_type: str = "lru") -> FixResult:
        """Implement caching for expensive operations"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            return FixResult(False, f"Error reading file: {e}", [])
        
        if line_number > len(lines):
            return FixResult(False, "Line number out of range", [])
        
        line_idx = line_number - 1
        
        # Find the function that contains this line
        func_start = self._find_function_start(lines, line_idx)
        if func_start is None:
            return FixResult(False, "Could not find containing function", [])
        
        changes = []
        
        # Add import for functools at top of file
        has_functools_import = any('from functools import' in line or 'import functools' in line 
                                 for line in lines[:20])
        
        if not has_functools_import:
            # Find good place for import
            import_idx = 0
            for i, line in enumerate(lines):
                if line.startswith('import ') or line.startswith('from '):
                    import_idx = i + 1
                elif line.strip() and not line.startswith('#'):
                    break
            
            lines.insert(import_idx, 'from functools import lru_cache\n')
            changes.append("Added functools import")
            line_idx += 1  # Adjust for inserted line
            func_start += 1
        
        # Add cache decorator to function
        func_line = lines[func_start].strip()
        indent = len(lines[func_start]) - len(lines[func_start].lstrip())
        
        if cache_type == "lru":
            decorator = " " * indent + "@lru_cache(maxsize=128)\n"
        else:
            decorator = " " * indent + "@lru_cache()\n"
        
        lines.insert(func_start, decorator)
        changes.append(f"Added @lru_cache decorator to function")
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            
            return FixResult(
                True,
                f"Successfully added caching to function on line {line_number}",
                changes
            )
        except Exception as e:
            return FixResult(False, f"Error writing file: {e}", [])
    
    def _find_function_start(self, lines: List[str], line_idx: int) -> Optional[int]:
        """Find the start of the function containing the given line"""
        for i in range(line_idx, -1, -1):
            line = lines[i].strip()
            if line.startswith('def ') and line.endswith(':'):
                return i
        return None
    
    def optimize_loop(self, file_path: str, line_number: int) -> FixResult:
        """Optimize inefficient loop patterns"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            return FixResult(False, f"Error reading file: {e}", [])
        
        if line_number > len(lines):
            return FixResult(False, "Line number out of range", [])
        
        line_idx = line_number - 1
        original_line = lines[line_idx]
        fixed_line = original_line
        changes = []
        
        # Fix range(len()) pattern
        if 'range(len(' in original_line:
            # Extract variable name
            match = re.search(r'for\s+(\w+)\s+in\s+range\(len\((\w+)\)\)', original_line)
            if match:
                index_var, list_var = match.groups()
                indent = len(original_line) - len(original_line.lstrip())
                fixed_line = f"{' ' * indent}for {index_var}, item in enumerate({list_var}):\n"
                changes.append("Converted range(len()) to enumerate()")
        
        # Fix dict.keys() pattern
        elif '.keys():' in original_line:
            fixed_line = original_line.replace('.keys():', ':')
            changes.append("Removed unnecessary .keys() call")
        
        if fixed_line != original_line:
            lines[line_idx] = fixed_line
            
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                return FixResult(
                    True,
                    f"Optimized loop on line {line_number}",
                    changes
                )
            except Exception as e:
                return FixResult(False, f"Error writing file: {e}", [])
        
        return FixResult(False, "No optimization pattern recognized", [])
    
    def generate_performance_report(self, issues: List[PerformanceIssue]) -> str:
        """Generate comprehensive performance report"""
        if not issues:
            return "⚡ No performance issues detected."
        
        # Group by type and severity
        by_type = defaultdict(list)
        by_severity = defaultdict(list)
        
        for issue in issues:
            by_type[issue.issue_type].append(issue)
            by_severity[issue.severity].append(issue)
        
        report = "# ⚡ Performance Analysis Report\n\n"
        report += f"**Total Performance Issues**: {len(issues)}\n\n"
        
        # Severity breakdown
        report += "## 📊 Severity Breakdown\n\n"
        severity_order = ['alto', 'medio', 'bajo']
        severity_emojis = {'alto': '🟠', 'medio': '🟡', 'bajo': '🟢'}
        
        for severity in severity_order:
            if severity in by_severity:
                count = len(by_severity[severity])
                emoji = severity_emojis.get(severity, '⚪')
                report += f"- {emoji} **{severity.title()}**: {count}\n"
        
        report += "\n"
        
        # Issue type breakdown
        report += "## 🎯 Issue Types\n\n"
        
        type_names = {
            'expensive_operation': '💰 Expensive Operations',
            'inefficient_loop': '🔄 Inefficient Loops', 
            'memory_inefficient': '🧠 Memory Inefficiency',
            'database_performance': '🗄️ Database Performance',
            'io_performance': '📁 I/O Performance'
        }
        
        for issue_type, type_issues in by_type.items():
            type_name = type_names.get(issue_type, issue_type.replace('_', ' ').title())
            report += f"### {type_name}\n"
            report += f"**Count**: {len(type_issues)}\n\n"
            
            for issue in type_issues[:3]:  # Show first 3 of each type
                severity_emoji = severity_emojis.get(issue.severity, '⚪')
                report += f"- {severity_emoji} **{Path(issue.file_path).name}:{issue.line_number}**\n"
                report += f"  - *Issue*: {issue.description}\n"
                report += f"  - *Impact*: {issue.impact}\n"
                report += f"  - *Fix*: {issue.fix_suggestion}\n"
                if issue.estimated_improvement:
                    report += f"  - *Improvement*: {issue.estimated_improvement}\n"
                report += "\n"
            
            if len(type_issues) > 3:
                report += f"  ... and {len(type_issues) - 3} more\n\n"
        
        # Top priority optimizations
        high_impact = [i for i in issues if i.severity == 'alto']
        if high_impact:
            report += "## 🚀 High Priority Optimizations\n\n"
            for issue in high_impact:
                report += f"### {Path(issue.file_path).name}:{issue.line_number}\n"
                report += f"**Issue**: {issue.description}\n"
                report += f"**Impact**: {issue.impact}\n"
                report += f"**Solution**: {issue.fix_suggestion}\n"
                if issue.estimated_improvement:
                    report += f"**Expected Improvement**: {issue.estimated_improvement}\n"
                report += "\n"
        
        # Recommendations summary
        report += "## 💡 Optimization Recommendations\n\n"
        report += "1. **Implement Caching**: Add `@lru_cache` decorators to expensive operations\n"
        report += "2. **Optimize Loops**: Use `enumerate()` instead of `range(len())`\n" 
        report += "3. **Database Optimization**: Review queries for proper indexing\n"
        report += "4. **Memory Management**: Use generators for large data processing\n"
        report += "5. **I/O Consolidation**: Batch file operations where possible\n\n"
        
        return report
    
    def analyze_project(self, project_path: str = "src/") -> List[PerformanceIssue]:
        """Analyze entire project for performance issues"""
        all_issues = []
        
        project_dir = Path(project_path)
        if not project_dir.exists():
            return all_issues
        
        # Analyze all Python files
        for py_file in project_dir.rglob("*.py"):
            try:
                issues = self.analyze_file(str(py_file))
                all_issues.extend(issues)
            except Exception as e:
                print(f"Error analyzing {py_file}: {e}")
                continue
        
        return all_issues


if __name__ == "__main__":
    # Example usage
    agent = PerformanceAgent()
    
    # Analyze project
    issues = agent.analyze_project("src/")
    
    print(f"Found {len(issues)} performance issues")
    
    # Generate report
    report = agent.generate_performance_report(issues)
    print(report)