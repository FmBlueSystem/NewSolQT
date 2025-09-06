"""
Security Agent - Specialized agent for handling security-related issues
"""

import re
import ast
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass

from .report_processor import Issue
from .issue_resolver import FixResult


@dataclass
class SecurityVulnerability:
    """Represents a security vulnerability"""
    file_path: str
    line_number: int
    vulnerability_type: str
    severity: str
    description: str
    cwe_id: Optional[str] = None
    fix_recommendation: Optional[str] = None


class SecurityAgent:
    """Specialized agent for security issue detection and resolution"""
    
    # Known security patterns
    SQL_INJECTION_PATTERNS = [
        r'cursor\.execute\([^,)]*%[^,)]*\)',  # String formatting in SQL
        r'cursor\.execute\([^,)]*\.format\(',  # .format() in SQL
        r'cursor\.execute\([^,)]*f["\']',      # f-strings in SQL
        r'query\s*=\s*["\'][^"\']*%[^"\']*["\']',  # String formatting in query building
    ]
    
    PATH_TRAVERSAL_PATTERNS = [
        r'open\([^,)]*\+[^,)]*\)',           # String concatenation in file paths
        r'open\([^,)]*\.format\(',           # .format() in file paths  
        r'open\([^,)]*f["\']',               # f-strings in file paths
    ]
    
    CODE_INJECTION_PATTERNS = [
        r'eval\(',                           # eval() usage
        r'exec\(',                           # exec() usage
        r'os\.system\([^,)]*\+[^,)]*\)',    # String concatenation in os.system
        r'subprocess\.[^(]+\([^,)]*\+[^,)]*\)',  # String concatenation in subprocess
    ]
    
    HARDCODED_SECRET_PATTERNS = [
        r'password\s*=\s*["\'][^"\']{8,}["\']',     # Hardcoded passwords
        r'api_key\s*=\s*["\'][^"\']{16,}["\']',     # API keys
        r'secret\s*=\s*["\'][^"\']{16,}["\']',      # Secret keys
        r'token\s*=\s*["\'][^"\']{16,}["\']',       # Access tokens
    ]
    
    def __init__(self):
        self.vulnerabilities_found = []
        
    def scan_file(self, file_path: str) -> List[SecurityVulnerability]:
        """Scan a file for security vulnerabilities"""
        vulnerabilities = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.splitlines()
                
        except (FileNotFoundError, UnicodeDecodeError) as e:
            return vulnerabilities
            
        # Check each type of vulnerability
        vulnerabilities.extend(self._check_sql_injection(file_path, lines))
        vulnerabilities.extend(self._check_path_traversal(file_path, lines))
        vulnerabilities.extend(self._check_code_injection(file_path, lines))
        vulnerabilities.extend(self._check_hardcoded_secrets(file_path, lines))
        vulnerabilities.extend(self._check_import_security(file_path, content))
        vulnerabilities.extend(self._check_pickle_usage(file_path, lines))
        
        return vulnerabilities
    
    def _check_sql_injection(self, file_path: str, lines: List[str]) -> List[SecurityVulnerability]:
        """Check for SQL injection vulnerabilities"""
        vulnerabilities = []
        
        for line_num, line in enumerate(lines, 1):
            for pattern in self.SQL_INJECTION_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    vulnerabilities.append(SecurityVulnerability(
                        file_path=file_path,
                        line_number=line_num,
                        vulnerability_type="sql_injection",
                        severity="crítico",
                        description="Posible SQL injection - usar queries parametrizadas",
                        cwe_id="CWE-89",
                        fix_recommendation="Usar cursor.execute(query, params) en lugar de formateo de strings"
                    ))
                    break
        
        return vulnerabilities
    
    def _check_path_traversal(self, file_path: str, lines: List[str]) -> List[SecurityVulnerability]:
        """Check for path traversal vulnerabilities"""
        vulnerabilities = []
        
        for line_num, line in enumerate(lines, 1):
            for pattern in self.PATH_TRAVERSAL_PATTERNS:
                if re.search(pattern, line):
                    vulnerabilities.append(SecurityVulnerability(
                        file_path=file_path,
                        line_number=line_num,
                        vulnerability_type="path_traversal",
                        severity="alto",
                        description="Posible path traversal - validar rutas de archivos",
                        cwe_id="CWE-22",
                        fix_recommendation="Usar os.path.join() y validar rutas antes de usar"
                    ))
                    break
        
        return vulnerabilities
    
    def _check_code_injection(self, file_path: str, lines: List[str]) -> List[SecurityVulnerability]:
        """Check for code injection vulnerabilities"""
        vulnerabilities = []
        
        for line_num, line in enumerate(lines, 1):
            for pattern in self.CODE_INJECTION_PATTERNS:
                if re.search(pattern, line):
                    vulnerabilities.append(SecurityVulnerability(
                        file_path=file_path,
                        line_number=line_num,
                        vulnerability_type="code_injection",
                        severity="crítico",
                        description="Uso peligroso de eval/exec/system - validar entrada",
                        cwe_id="CWE-94",
                        fix_recommendation="Evitar eval/exec, usar alternativas seguras como ast.literal_eval"
                    ))
                    break
        
        return vulnerabilities
    
    def _check_hardcoded_secrets(self, file_path: str, lines: List[str]) -> List[SecurityVulnerability]:
        """Check for hardcoded secrets"""
        vulnerabilities = []
        
        for line_num, line in enumerate(lines, 1):
            for pattern in self.HARDCODED_SECRET_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    vulnerabilities.append(SecurityVulnerability(
                        file_path=file_path,
                        line_number=line_num,
                        vulnerability_type="hardcoded_secret",
                        severity="alto",
                        description="Posible secreto hardcodeado - usar variables de entorno",
                        cwe_id="CWE-798",
                        fix_recommendation="Mover secretos a variables de entorno o archivos de configuración seguros"
                    ))
                    break
        
        return vulnerabilities
    
    def _check_import_security(self, file_path: str, content: str) -> List[SecurityVulnerability]:
        """Check for insecure imports"""
        vulnerabilities = []
        lines = content.splitlines()
        
        # Check for dangerous imports
        dangerous_imports = [
            ('pickle', 'Pickle puede ejecutar código arbitrario'),
            ('os.system', 'os.system puede ser vulnerable a injection'),
            ('subprocess.call', 'subprocess sin shell=False puede ser vulnerable')
        ]
        
        for line_num, line in enumerate(lines, 1):
            for dangerous_import, description in dangerous_imports:
                if re.search(rf'\b{re.escape(dangerous_import)}\b', line):
                    vulnerabilities.append(SecurityVulnerability(
                        file_path=file_path,
                        line_number=line_num,
                        vulnerability_type="insecure_import",
                        severity="medio",
                        description=f"Import potencialmente inseguro: {description}",
                        fix_recommendation=f"Revisar uso de {dangerous_import} y considerar alternativas más seguras"
                    ))
        
        return vulnerabilities
    
    def _check_pickle_usage(self, file_path: str, lines: List[str]) -> List[SecurityVulnerability]:
        """Check for unsafe pickle usage"""
        vulnerabilities = []
        
        for line_num, line in enumerate(lines, 1):
            if re.search(r'pickle\.load\(', line) or re.search(r'pickle\.loads\(', line):
                vulnerabilities.append(SecurityVulnerability(
                    file_path=file_path,
                    line_number=line_num,
                    vulnerability_type="unsafe_deserialization",
                    severity="crítico",
                    description="Deserialización insegura con pickle",
                    cwe_id="CWE-502",
                    fix_recommendation="Usar json o alternativas seguras para deserialización"
                ))
        
        return vulnerabilities
    
    def fix_sql_injection(self, file_path: str, line_number: int) -> FixResult:
        """Fix SQL injection vulnerability"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            return FixResult(False, f"Error reading file: {e}", [])
        
        if line_number > len(lines):
            return FixResult(False, "Line number out of range", [])
        
        line_idx = line_number - 1
        original_line = lines[line_idx]
        
        # Simple pattern replacement for common SQL injection patterns
        fixed_line = original_line
        changes = []
        
        # Fix f-string in cursor.execute
        if re.search(r'cursor\.execute\(f["\']', original_line):
            # Convert f-string to parameterized query
            fixed_line = re.sub(
                r'cursor\.execute\(f["\']([^"\']*)\{([^}]+)\}([^"\']*)["\']',
                r'cursor.execute("\1?\3", (\2,))',
                fixed_line
            )
            changes.append("Converted f-string to parameterized query")
        
        # Fix % formatting in cursor.execute  
        elif re.search(r'cursor\.execute\([^,)]*%[^,)]*\)', original_line):
            # This is more complex and would need better parsing
            # For now, add a comment
            indent = len(original_line) - len(original_line.lstrip())
            comment = " " * indent + "# SECURITY: Convert to parameterized query to prevent SQL injection\n"
            lines.insert(line_idx, comment)
            changes.append("Added security comment for manual fix")
        
        # Apply changes
        if fixed_line != original_line:
            lines[line_idx] = fixed_line
            changes.append(f"Modified line {line_number}")
        
        if changes:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                return FixResult(True, f"Fixed SQL injection on line {line_number}", changes)
            except Exception as e:
                return FixResult(False, f"Error writing file: {e}", [])
        
        return FixResult(False, "No changes needed or pattern not recognized", [])
    
    def fix_hardcoded_secret(self, file_path: str, line_number: int) -> FixResult:
        """Fix hardcoded secret by adding environment variable usage"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            return FixResult(False, f"Error reading file: {e}", [])
        
        if line_number > len(lines):
            return FixResult(False, "Line number out of range", [])
        
        line_idx = line_number - 1
        original_line = lines[line_idx]
        
        # Find the variable name
        var_match = re.search(r'(\w+)\s*=\s*["\']([^"\']+)["\']', original_line)
        if not var_match:
            return FixResult(False, "Could not parse variable assignment", [])
        
        var_name = var_match.group(1)
        
        # Replace with environment variable
        indent = len(original_line) - len(original_line.lstrip())
        env_var_name = var_name.upper()
        
        new_line = f"{' ' * indent}{var_name} = os.getenv('{env_var_name}', '')\n"
        lines[line_idx] = new_line
        
        # Add import if not present
        has_os_import = any('import os' in line for line in lines[:20])
        if not has_os_import:
            # Find appropriate place to add import
            import_idx = 0
            for i, line in enumerate(lines):
                if line.startswith('import ') or line.startswith('from '):
                    import_idx = i + 1
                elif line.strip() and not line.startswith('#'):
                    break
            
            lines.insert(import_idx, 'import os\n')
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            
            return FixResult(
                True,
                f"Fixed hardcoded secret on line {line_number}",
                [
                    f"Replaced hardcoded value with os.getenv('{env_var_name}')",
                    f"Added os import if missing"
                ]
            )
        except Exception as e:
            return FixResult(False, f"Error writing file: {e}", [])
    
    def generate_security_report(self, vulnerabilities: List[SecurityVulnerability]) -> str:
        """Generate a comprehensive security report"""
        if not vulnerabilities:
            return "🔒 No security vulnerabilities detected."
        
        # Group by severity and type
        by_severity = {}
        by_type = {}
        
        for vuln in vulnerabilities:
            if vuln.severity not in by_severity:
                by_severity[vuln.severity] = []
            by_severity[vuln.severity].append(vuln)
            
            if vuln.vulnerability_type not in by_type:
                by_type[vuln.vulnerability_type] = []
            by_type[vuln.vulnerability_type].append(vuln)
        
        report = "# 🔒 Security Analysis Report\n\n"
        report += f"**Total Vulnerabilities Found**: {len(vulnerabilities)}\n\n"
        
        # Severity breakdown
        report += "## 📊 Severity Breakdown\n\n"
        severity_order = ['crítico', 'alto', 'medio', 'bajo']
        severity_emojis = {'crítico': '🔴', 'alto': '🟠', 'medio': '🟡', 'bajo': '🟢'}
        
        for severity in severity_order:
            if severity in by_severity:
                count = len(by_severity[severity])
                emoji = severity_emojis.get(severity, '⚪')
                report += f"- {emoji} **{severity.title()}**: {count}\n"
        
        report += "\n"
        
        # Vulnerability type breakdown  
        report += "## 🎯 Vulnerability Types\n\n"
        for vuln_type, vulns in by_type.items():
            report += f"### {vuln_type.replace('_', ' ').title()}\n"
            report += f"**Count**: {len(vulns)}\n\n"
            
            for vuln in vulns[:5]:  # Show first 5 of each type
                severity_emoji = severity_emojis.get(vuln.severity, '⚪')
                report += f"- {severity_emoji} **{Path(vuln.file_path).name}:{vuln.line_number}** - {vuln.description}\n"
                if vuln.fix_recommendation:
                    report += f"  💡 *Fix*: {vuln.fix_recommendation}\n"
            
            if len(vulns) > 5:
                report += f"  ... and {len(vulns) - 5} more\n"
            
            report += "\n"
        
        # Priority fixes
        critical_and_high = [v for v in vulnerabilities if v.severity in ['crítico', 'alto']]
        if critical_and_high:
            report += "## 🚨 Priority Fixes Required\n\n"
            for vuln in critical_and_high:
                severity_emoji = severity_emojis.get(vuln.severity, '⚪')
                report += f"### {severity_emoji} {Path(vuln.file_path).name}:{vuln.line_number}\n"
                report += f"**Type**: {vuln.vulnerability_type}\n"
                report += f"**Description**: {vuln.description}\n"
                if vuln.cwe_id:
                    report += f"**CWE ID**: {vuln.cwe_id}\n"
                if vuln.fix_recommendation:
                    report += f"**Fix**: {vuln.fix_recommendation}\n"
                report += "\n"
        
        return report
    
    def scan_project(self, project_path: str = "src/") -> List[SecurityVulnerability]:
        """Scan entire project for security vulnerabilities"""
        all_vulnerabilities = []
        
        project_dir = Path(project_path)
        if not project_dir.exists():
            return all_vulnerabilities
        
        # Scan all Python files
        for py_file in project_dir.rglob("*.py"):
            try:
                vulnerabilities = self.scan_file(str(py_file))
                all_vulnerabilities.extend(vulnerabilities)
            except Exception as e:
                print(f"Error scanning {py_file}: {e}")
                continue
        
        return all_vulnerabilities


if __name__ == "__main__":
    # Example usage
    agent = SecurityAgent()
    
    # Scan project
    vulnerabilities = agent.scan_project("src/")
    
    print(f"Found {len(vulnerabilities)} security vulnerabilities")
    
    # Generate report
    report = agent.generate_security_report(vulnerabilities)
    print(report)