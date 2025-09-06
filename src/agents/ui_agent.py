"""
UI Agent - Specialized agent for UI/UX improvements and PyQt6 optimization
"""

import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Set
from dataclasses import dataclass

from .report_processor import Issue
from .issue_resolver import FixResult


@dataclass
class UIIssue:
    """Represents a UI/UX issue"""
    file_path: str
    line_number: int
    issue_type: str
    severity: str
    description: str
    impact: str
    fix_suggestion: str
    component_type: Optional[str] = None


@dataclass
class UIOptimization:
    """UI optimization recommendation"""
    component: str
    optimization_type: str
    description: str
    implementation: str
    expected_benefit: str


class UIAgent:
    """Specialized agent for UI/UX optimization and PyQt6 best practices"""
    
    # Memory leak patterns in Qt
    QT_MEMORY_PATTERNS = [
        r'Q\w+\([^)]*\)(?!\s*\.deleteLater)',        # Qt objects without deleteLater
        r'self\.\w+\s*=\s*Q\w+\([^)]*\)',           # Qt object assignment
        r'Q\w+\(\s*self\s*\)',                      # Qt objects with parent=self
    ]
    
    # Performance anti-patterns in UI
    UI_PERFORMANCE_PATTERNS = [
        r'for\s+.*\s+in\s+.*:\s*.*\.addItem',       # Loop adding items one by one
        r'\.setText\([^)]*\+[^)]*\)',               # String concatenation in setText
        r'\.repaint\(\)',                           # Manual repaint calls
        r'\.update\(\)',                           # Excessive update calls
        r'\.processEvents\(\)',                    # Blocking processEvents
    ]
    
    # Accessibility issues
    ACCESSIBILITY_PATTERNS = [
        r'QWidget\([^)]*\)(?!.*setAccessible)',     # Widget without accessibility
        r'QPushButton\([^)]*\)(?!.*setToolTip)',   # Button without tooltip
        r'QLineEdit\([^)]*\)(?!.*setPlaceholder)', # Input without placeholder
    ]
    
    # Layout issues
    LAYOUT_PATTERNS = [
        r'\.move\(\d+,\s*\d+\)',                   # Absolute positioning
        r'\.resize\(\d+,\s*\d+\)',                 # Fixed sizing
        r'\.setFixedSize\(\d+,\s*\d+\)',          # Fixed size constraints
    ]
    
    def __init__(self):
        self.ui_issues = []
        
    def analyze_ui_file(self, file_path: str) -> List[UIIssue]:
        """Analyze a UI file for various issues"""
        issues = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.splitlines()
        except (FileNotFoundError, UnicodeDecodeError):
            return issues
        
        # Only analyze files that seem to contain UI code
        if not self._is_ui_file(content):
            return issues
        
        # Check different types of UI issues
        issues.extend(self._check_memory_leaks(file_path, lines))
        issues.extend(self._check_performance_issues(file_path, lines))
        issues.extend(self._check_accessibility_issues(file_path, lines))
        issues.extend(self._check_layout_issues(file_path, lines))
        issues.extend(self._check_threading_issues(file_path, lines))
        issues.extend(self._check_event_handling(file_path, lines))
        
        return issues
    
    def _is_ui_file(self, content: str) -> bool:
        """Check if file contains UI code"""
        ui_indicators = [
            'from PyQt6', 'from PyQt5', 'import PyQt',
            'QWidget', 'QMainWindow', 'QDialog',
            'QVBoxLayout', 'QHBoxLayout', 'QGridLayout',
            'QPushButton', 'QLabel', 'QLineEdit'
        ]
        
        return any(indicator in content for indicator in ui_indicators)
    
    def _check_memory_leaks(self, file_path: str, lines: List[str]) -> List[UIIssue]:
        """Check for Qt memory leak patterns"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for Qt objects that might not be properly cleaned up
            if re.search(r'self\.\w+\s*=\s*Q\w+\([^)]*\)', line):
                # Look ahead to see if there's a deleteLater call
                context_lines = lines[line_num:min(line_num+10, len(lines))]
                context = '\n'.join(context_lines)
                
                if not re.search(r'\.deleteLater\(\)', context):
                    var_match = re.search(r'self\.(\w+)\s*=', line)
                    var_name = var_match.group(1) if var_match else "object"
                    
                    issues.append(UIIssue(
                        file_path=file_path,
                        line_number=line_num,
                        issue_type="memory_leak",
                        severity="medio",
                        description=f"Posible memory leak en objeto Qt: {var_name}",
                        impact="Uso creciente de memoria, posible crash",
                        fix_suggestion=f"Asegurar cleanup con {var_name}.deleteLater()",
                        component_type=self._extract_qt_class(line)
                    ))
        
        return issues
    
    def _check_performance_issues(self, file_path: str, lines: List[str]) -> List[UIIssue]:
        """Check for UI performance issues"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for inefficient item addition
            if re.search(r'\.addItem\(', line):
                # Look for surrounding loop
                context_start = max(0, line_num-5)
                context_lines = lines[context_start:line_num+1]
                
                if any('for ' in l for l in context_lines):
                    issues.append(UIIssue(
                        file_path=file_path,
                        line_number=line_num,
                        issue_type="performance",
                        severity="medio",
                        description="Adición de items en loop - considerar batch",
                        impact="UI lenta, posible bloqueo del hilo principal",
                        fix_suggestion="Usar addItems() o bloquear señales temporalmente",
                        component_type="list_widget"
                    ))
            
            # Check for excessive repaints
            elif '.repaint()' in line or '.update()' in line:
                issues.append(UIIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="performance",
                    severity="bajo",
                    description="Repaint/update manual - puede ser innecesario",
                    impact="Uso excesivo de CPU para redibujado",
                    fix_suggestion="Permitir que Qt maneje repaints automáticamente",
                    component_type="widget"
                ))
            
            # Check for processEvents usage
            elif '.processEvents()' in line:
                issues.append(UIIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="performance",
                    severity="alto",
                    description="Uso de processEvents() - anti-patrón",
                    impact="Bloqueo potencial, comportamiento impredecible",
                    fix_suggestion="Usar QTimer, QThread o async/await",
                    component_type="event_loop"
                ))
        
        return issues
    
    def _check_accessibility_issues(self, file_path: str, lines: List[str]) -> List[UIIssue]:
        """Check for accessibility issues"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for buttons without tooltips
            if 'QPushButton(' in line:
                context_lines = lines[line_num:min(line_num+5, len(lines))]
                context = '\n'.join(context_lines)
                
                if not re.search(r'\.setToolTip\(', context):
                    issues.append(UIIssue(
                        file_path=file_path,
                        line_number=line_num,
                        issue_type="accessibility",
                        severity="bajo",
                        description="Button sin tooltip - considerar accesibilidad",
                        impact="Experiencia reducida para usuarios con discapacidades",
                        fix_suggestion="Agregar setToolTip() con descripción útil",
                        component_type="button"
                    ))
            
            # Check for inputs without placeholders
            elif 'QLineEdit(' in line:
                context_lines = lines[line_num:min(line_num+5, len(lines))]
                context = '\n'.join(context_lines)
                
                if not re.search(r'\.setPlaceholderText\(', context):
                    issues.append(UIIssue(
                        file_path=file_path,
                        line_number=line_num,
                        issue_type="accessibility",
                        severity="bajo",
                        description="Input sin placeholder text",
                        impact="UX menos intuitiva",
                        fix_suggestion="Agregar setPlaceholderText() con hint útil",
                        component_type="input"
                    ))
        
        return issues
    
    def _check_layout_issues(self, file_path: str, lines: List[str]) -> List[UIIssue]:
        """Check for layout and responsiveness issues"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for absolute positioning
            if re.search(r'\.move\(\d+,\s*\d+\)', line):
                issues.append(UIIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="layout",
                    severity="medio",
                    description="Posicionamiento absoluto - no responsive",
                    impact="UI no se adapta a diferentes tamaños de pantalla",
                    fix_suggestion="Usar layouts (QVBoxLayout, QHBoxLayout, QGridLayout)",
                    component_type="positioning"
                ))
            
            # Check for fixed sizes
            elif re.search(r'\.setFixedSize\(\d+,\s*\d+\)', line):
                issues.append(UIIssue(
                    file_path=file_path,
                    line_number=line_num,
                    issue_type="layout",
                    severity="bajo",
                    description="Tamaño fijo - limita flexibilidad",
                    impact="UI no se adapta bien a diferentes resoluciones",
                    fix_suggestion="Usar sizeHint() o políticas de tamaño flexibles",
                    component_type="sizing"
                ))
        
        return issues
    
    def _check_threading_issues(self, file_path: str, lines: List[str]) -> List[UIIssue]:
        """Check for threading-related UI issues"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for long-running operations in UI thread
            expensive_ops = [
                'time.sleep', 'requests.get', 'requests.post',
                'json.load', 'pickle.load', 'open(', 'sqlite3.'
            ]
            
            if any(op in line for op in expensive_ops):
                # Check if we're in a UI context (look for Qt widgets nearby)
                context_lines = lines[max(0, line_num-10):line_num+10]
                context = '\n'.join(context_lines)
                
                if any(qt_widget in context for qt_widget in ['QWidget', 'QPushButton', 'QLabel']):
                    issues.append(UIIssue(
                        file_path=file_path,
                        line_number=line_num,
                        issue_type="threading",
                        severity="alto",
                        description="Operación lenta en hilo principal de UI",
                        impact="UI bloqueada, experiencia pobre del usuario",
                        fix_suggestion="Mover operación a QThread o usar QTimer",
                        component_type="threading"
                    ))
        
        return issues
    
    def _check_event_handling(self, file_path: str, lines: List[str]) -> List[UIIssue]:
        """Check for event handling issues"""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Check for missing event.accept() or event.ignore()
            if 'Event(' in line or 'event' in line.lower():
                if 'def ' in line and ('event' in line or 'Event' in line):
                    # This is an event handler method
                    context_lines = lines[line_num:min(line_num+20, len(lines))]
                    context = '\n'.join(context_lines)
                    
                    if not re.search(r'event\.(accept|ignore)\(\)', context):
                        issues.append(UIIssue(
                            file_path=file_path,
                            line_number=line_num,
                            issue_type="event_handling",
                            severity="bajo",
                            description="Event handler sin accept/ignore explícito",
                            impact="Comportamiento de eventos impredecible",
                            fix_suggestion="Agregar event.accept() o event.ignore()",
                            component_type="event_handler"
                        ))
        
        return issues
    
    def _extract_qt_class(self, line: str) -> Optional[str]:
        """Extract Qt class name from line"""
        match = re.search(r'(Q\w+)\(', line)
        return match.group(1) if match else None
    
    def fix_memory_leak(self, file_path: str, line_number: int) -> FixResult:
        """Fix Qt memory leak by adding proper cleanup"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            return FixResult(False, f"Error reading file: {e}", [])
        
        if line_number > len(lines):
            return FixResult(False, "Line number out of range", [])
        
        line_idx = line_number - 1
        original_line = lines[line_idx]
        
        # Extract variable name
        var_match = re.search(r'self\.(\w+)\s*=', original_line)
        if not var_match:
            return FixResult(False, "Could not extract variable name", [])
        
        var_name = var_match.group(1)
        
        # Find appropriate place to add cleanup (look for closeEvent or similar)
        cleanup_added = False
        changes = []
        
        # Look for existing closeEvent method
        for i, line in enumerate(lines):
            if 'def closeEvent(' in line:
                # Add cleanup before the end of closeEvent
                j = i + 1
                while j < len(lines) and not lines[j].strip().startswith('def '):
                    if 'super().closeEvent(' in lines[j] or lines[j].strip() == '':
                        # Insert before super call or at end
                        indent = "        "  # Standard method indentation
                        cleanup_line = f"{indent}if hasattr(self, '{var_name}'):\n"
                        cleanup_line += f"{indent}    self.{var_name}.deleteLater()\n"
                        lines.insert(j, cleanup_line)
                        cleanup_added = True
                        changes.append(f"Added cleanup for {var_name} in closeEvent")
                        break
                    j += 1
                break
        
        # If no closeEvent found, add one
        if not cleanup_added:
            # Find end of class
            class_indent = None
            insert_idx = None
            
            for i, line in enumerate(lines):
                if line.strip().startswith('class ') and 'Widget' in line:
                    class_indent = len(line) - len(line.lstrip())
                elif class_indent is not None and line.strip() and len(line) - len(line.lstrip()) <= class_indent:
                    insert_idx = i
                    break
            
            if insert_idx:
                indent = " " * (class_indent + 4)
                close_event = f"\n{indent}def closeEvent(self, event):\n"
                close_event += f"{indent}    if hasattr(self, '{var_name}'):\n" 
                close_event += f"{indent}        self.{var_name}.deleteLater()\n"
                close_event += f"{indent}    super().closeEvent(event)\n"
                
                lines.insert(insert_idx, close_event)
                changes.append(f"Added closeEvent method with cleanup for {var_name}")
                cleanup_added = True
        
        if cleanup_added:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                return FixResult(
                    True,
                    f"Added memory leak fix for {var_name}",
                    changes
                )
            except Exception as e:
                return FixResult(False, f"Error writing file: {e}", [])
        
        return FixResult(False, "Could not add cleanup code", [])
    
    def optimize_performance(self, file_path: str, line_number: int, issue_type: str) -> FixResult:
        """Optimize UI performance issues"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            return FixResult(False, f"Error reading file: {e}", [])
        
        if line_number > len(lines):
            return FixResult(False, "Line number out of range", [])
        
        line_idx = line_number - 1
        original_line = lines[line_idx]
        changes = []
        
        if issue_type == "batch_items" and '.addItem(' in original_line:
            # Add comment about batching
            indent = len(original_line) - len(original_line.lstrip())
            comment = " " * indent + "# TODO: Consider using addItems() for batch operations\n"
            lines.insert(line_idx, comment)
            changes.append("Added batch operation comment")
        
        elif issue_type == "process_events" and '.processEvents()' in original_line:
            # Comment out processEvents and suggest alternative
            lines[line_idx] = "        # " + original_line.strip() + " # TODO: Replace with QTimer or QThread\n"
            changes.append("Commented out processEvents() call")
        
        if changes:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                return FixResult(
                    True,
                    f"Applied UI performance optimization on line {line_number}",
                    changes
                )
            except Exception as e:
                return FixResult(False, f"Error writing file: {e}", [])
        
        return FixResult(False, "No optimization pattern recognized", [])
    
    def generate_ui_report(self, issues: List[UIIssue]) -> str:
        """Generate comprehensive UI analysis report"""
        if not issues:
            return "🎨 No UI issues detected."
        
        # Group by type and severity
        by_type = {}
        by_severity = {}
        
        for issue in issues:
            if issue.issue_type not in by_type:
                by_type[issue.issue_type] = []
            by_type[issue.issue_type].append(issue)
            
            if issue.severity not in by_severity:
                by_severity[issue.severity] = []
            by_severity[issue.severity].append(issue)
        
        report = "# 🎨 UI/UX Analysis Report\n\n"
        report += f"**Total UI Issues**: {len(issues)}\n\n"
        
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
        report += "## 🎯 Issue Categories\n\n"
        
        type_emojis = {
            'memory_leak': '🧠',
            'performance': '⚡',
            'accessibility': '♿',
            'layout': '📐',
            'threading': '🧵',
            'event_handling': '🎬'
        }
        
        for issue_type, type_issues in by_type.items():
            emoji = type_emojis.get(issue_type, '🔧')
            type_name = issue_type.replace('_', ' ').title()
            report += f"### {emoji} {type_name}\n"
            report += f"**Count**: {len(type_issues)}\n\n"
            
            for issue in type_issues[:3]:  # Show first 3 of each type
                severity_emoji = severity_emojis.get(issue.severity, '⚪')
                report += f"- {severity_emoji} **{Path(issue.file_path).name}:{issue.line_number}**\n"
                report += f"  - *Issue*: {issue.description}\n"
                report += f"  - *Impact*: {issue.impact}\n"
                report += f"  - *Fix*: {issue.fix_suggestion}\n"
                if issue.component_type:
                    report += f"  - *Component*: {issue.component_type}\n"
                report += "\n"
            
            if len(type_issues) > 3:
                report += f"  ... and {len(type_issues) - 3} more\n\n"
        
        # High priority issues
        high_priority = [i for i in issues if i.severity == 'alto']
        if high_priority:
            report += "## 🚨 High Priority UI Issues\n\n"
            for issue in high_priority:
                report += f"### {Path(issue.file_path).name}:{issue.line_number}\n"
                report += f"**Issue**: {issue.description}\n"
                report += f"**Impact**: {issue.impact}\n"
                report += f"**Solution**: {issue.fix_suggestion}\n\n"
        
        # Best practices recommendations
        report += "## 💡 UI Best Practices\n\n"
        report += "1. **Memory Management**: Always call `deleteLater()` on Qt objects\n"
        report += "2. **Threading**: Keep UI operations on main thread, use QThread for heavy work\n"
        report += "3. **Performance**: Batch UI updates, avoid excessive repaints\n"
        report += "4. **Accessibility**: Provide tooltips, placeholders, and proper focus handling\n"
        report += "5. **Responsiveness**: Use layouts instead of absolute positioning\n"
        report += "6. **Event Handling**: Properly accept/ignore events\n\n"
        
        return report
    
    def analyze_project_ui(self, project_path: str = "src/") -> List[UIIssue]:
        """Analyze entire project for UI issues"""
        all_issues = []
        
        project_dir = Path(project_path)
        if not project_dir.exists():
            return all_issues
        
        # Analyze all Python files
        for py_file in project_dir.rglob("*.py"):
            try:
                issues = self.analyze_ui_file(str(py_file))
                all_issues.extend(issues)
            except Exception as e:
                print(f"Error analyzing {py_file}: {e}")
                continue
        
        return all_issues


if __name__ == "__main__":
    # Example usage
    agent = UIAgent()
    
    # Analyze project UI
    issues = agent.analyze_project_ui("src/")
    
    print(f"Found {len(issues)} UI issues")
    
    # Generate report
    report = agent.generate_ui_report(issues)
    print(report)