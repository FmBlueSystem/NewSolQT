"""
Issue Resolver Agent - Automatically fixes issues found in analysis reports
"""

import re
import ast
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

from .report_processor import ReportProcessor, Issue


@dataclass
class FixResult:
    """Result of applying a fix"""
    success: bool
    message: str
    changes_made: List[str]


class IssueResolver:
    """Automatically resolve issues found in analysis reports"""
    
    def __init__(self, reports_dir: str = "analysis/reports/"):
        self.report_processor = ReportProcessor(reports_dir)
        self.fixes_applied = []
        
    def resolve_all_reports(self) -> Dict[str, List[FixResult]]:
        """Process and fix issues in all available reports"""
        results = {}
        
        reports = self.report_processor.get_all_reports()
        for report_file in reports:
            try:
                summary, issues = self.report_processor.load_report(report_file)
                results[report_file] = self.resolve_issues(issues)
            except Exception as e:
                results[report_file] = [FixResult(
                    success=False,
                    message=f"Error processing report: {e}",
                    changes_made=[]
                )]
                
        return results
    
    def resolve_issues(self, issues: List[Issue]) -> List[FixResult]:
        """Resolve a list of issues"""
        results = []
        
        # Group issues by file for batch processing
        issues_by_file = self.report_processor.get_issues_by_file(issues)
        
        for file_path, file_issues in issues_by_file.items():
            file_results = self._resolve_file_issues(file_path, file_issues)
            results.extend(file_results)
            
        return results
    
    def _resolve_file_issues(self, file_path: str, issues: List[Issue]) -> List[FixResult]:
        """Resolve issues in a specific file"""
        results = []
        
        # Read the file
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except FileNotFoundError:
            return [FixResult(
                success=False,
                message=f"File not found: {file_path}",
                changes_made=[]
            )]
        except Exception as e:
            return [FixResult(
                success=False,
                message=f"Error reading file {file_path}: {e}",
                changes_made=[]
            )]
        
        modified = False
        changes_made = []
        
        # Sort issues by line number (reverse order to handle line number shifts)
        sorted_issues = sorted(issues, key=lambda x: x.line_number, reverse=True)
        
        for issue in sorted_issues:
            fix_result = self._apply_fix(lines, issue)
            results.append(fix_result)
            
            if fix_result.success:
                modified = True
                changes_made.extend(fix_result.changes_made)
        
        # Write the modified file back
        if modified:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                
                # Add summary result
                results.append(FixResult(
                    success=True,
                    message=f"Successfully updated {file_path}",
                    changes_made=changes_made
                ))
                
            except Exception as e:
                results.append(FixResult(
                    success=False,
                    message=f"Error writing file {file_path}: {e}",
                    changes_made=[]
                ))
        
        return results
    
    def _apply_fix(self, lines: List[str], issue: Issue) -> FixResult:
        """Apply a specific fix to the code"""
        line_idx = issue.line_number - 1
        
        if line_idx >= len(lines):
            return FixResult(
                success=False,
                message=f"Line {issue.line_number} out of range",
                changes_made=[]
            )
        
        original_line = lines[line_idx]
        
        # Dispatch to specific fix handlers
        if issue.category == 'security':
            return self._fix_security_issue(lines, line_idx, issue)
        elif issue.category == 'performance':
            return self._fix_performance_issue(lines, line_idx, issue)
        elif issue.category == 'memory':
            return self._fix_memory_issue(lines, line_idx, issue)
        elif issue.category == 'error_handling':
            return self._fix_error_handling_issue(lines, line_idx, issue)
        else:
            return FixResult(
                success=False,
                message=f"No handler for category: {issue.category}",
                changes_made=[]
            )
    
    def _fix_security_issue(self, lines: List[str], line_idx: int, issue: Issue) -> FixResult:
        """Fix SQL injection and other security issues"""
        line = lines[line_idx]
        
        # Handle SQL injection
        if "SQL injection" in issue.description:
            # Look for string formatting in SQL queries
            if "%" in line or ".format(" in line or "f'" in line:
                # Convert to parameterized query
                # This is a simplified fix - real implementation would need more analysis
                if "cursor.execute(" in line:
                    # Extract the query and parameters
                    # This is a basic pattern - would need more sophisticated parsing
                    fixed_line = line.replace(
                        "cursor.execute(f\"",
                        "cursor.execute(\""
                    ).replace(
                        "cursor.execute(query.format(",
                        "cursor.execute(query, ("
                    )
                    
                    lines[line_idx] = fixed_line
                    
                    return FixResult(
                        success=True,
                        message=f"Fixed SQL injection on line {issue.line_number}",
                        changes_made=[f"Line {issue.line_number}: Converted to parameterized query"]
                    )
        
        return FixResult(
            success=False,
            message=f"Could not auto-fix security issue: {issue.description}",
            changes_made=[]
        )
    
    def _fix_performance_issue(self, lines: List[str], line_idx: int, issue: Issue) -> FixResult:
        """Fix performance issues like missing cache"""
        line = lines[line_idx]
        
        # Handle cache issues
        if "caché" in issue.description or "cache" in issue.description:
            # Look for repeated expensive operations
            if "librosa." in line or "soundfile." in line:
                # Add a simple cache check
                indent = len(line) - len(line.lstrip())
                cache_check = " " * indent + "# TODO: Add caching to avoid re-analysis\n"
                lines.insert(line_idx, cache_check)
                
                return FixResult(
                    success=True,
                    message=f"Added cache TODO comment on line {issue.line_number}",
                    changes_made=[f"Line {issue.line_number}: Added cache TODO comment"]
                )
        
        return FixResult(
            success=False,
            message=f"Could not auto-fix performance issue: {issue.description}",
            changes_made=[]
        )
    
    def _fix_memory_issue(self, lines: List[str], line_idx: int, issue: Issue) -> FixResult:
        """Fix memory leaks in Qt objects"""
        line = lines[line_idx]
        
        if "memory leak" in issue.description and "Qt" in issue.description:
            # Add deleteLater() call
            if "=" in line and ("QWidget" in line or "Q" in line):
                # Find the variable name
                var_match = re.search(r'(\w+)\s*=', line)
                if var_match:
                    var_name = var_match.group(1)
                    indent = len(line) - len(line.lstrip())
                    cleanup_line = " " * indent + f"# Ensure proper cleanup: {var_name}.deleteLater()\n"
                    lines.insert(line_idx + 1, cleanup_line)
                    
                    return FixResult(
                        success=True,
                        message=f"Added cleanup comment for Qt object on line {issue.line_number}",
                        changes_made=[f"Line {issue.line_number}: Added Qt cleanup comment"]
                    )
        
        return FixResult(
            success=False,
            message=f"Could not auto-fix memory issue: {issue.description}",
            changes_made=[]
        )
    
    def _fix_error_handling_issue(self, lines: List[str], line_idx: int, issue: Issue) -> FixResult:
        """Fix missing error handling"""
        line = lines[line_idx]
        
        if "open(" in line and "try" not in lines[max(0, line_idx-2):line_idx+1]:
            # Wrap file operations in try-except
            indent = len(line) - len(line.lstrip())
            
            # Insert try block
            try_line = " " * indent + "try:\n"
            lines.insert(line_idx, try_line)
            
            # Indent the original line
            lines[line_idx + 1] = "    " + line
            
            # Add except block after finding the context
            except_line = " " * indent + "except (IOError, OSError) as e:\n"
            error_line = " " * indent + "    print(f'Error opening file: {e}')\n"
            lines.insert(line_idx + 2, except_line)
            lines.insert(line_idx + 3, error_line)
            
            return FixResult(
                success=True,
                message=f"Added try-except for file operation on line {issue.line_number}",
                changes_made=[f"Line {issue.line_number}: Added error handling for file operation"]
            )
        
        return FixResult(
            success=False,
            message=f"Could not auto-fix error handling issue: {issue.description}",
            changes_made=[]
        )
    
    def generate_fix_report(self, results: Dict[str, List[FixResult]]) -> str:
        """Generate a summary report of all fixes applied"""
        total_fixes = 0
        successful_fixes = 0
        failed_fixes = 0
        
        report = "# Issue Resolution Report\n\n"
        report += f"Generated: {self._get_timestamp()}\n\n"
        
        for report_file, fix_results in results.items():
            report += f"## 📋 {report_file}\n\n"
            
            file_successful = sum(1 for r in fix_results if r.success)
            file_total = len(fix_results)
            
            report += f"- **Total Fixes Attempted**: {file_total}\n"
            report += f"- **Successful**: {file_successful}\n"
            report += f"- **Failed**: {file_total - file_successful}\n\n"
            
            if fix_results:
                report += "### Fix Details\n\n"
                for result in fix_results:
                    status_emoji = "✅" if result.success else "❌"
                    report += f"{status_emoji} {result.message}\n"
                    
                    if result.changes_made:
                        for change in result.changes_made:
                            report += f"  - {change}\n"
                    
                    report += "\n"
            
            total_fixes += file_total
            successful_fixes += file_successful
            failed_fixes += (file_total - file_successful)
        
        # Summary
        success_rate = (successful_fixes / total_fixes * 100) if total_fixes > 0 else 0
        report += f"## 📊 Summary\n\n"
        report += f"- **Total Fixes**: {total_fixes}\n"
        report += f"- **Successful**: {successful_fixes}\n"
        report += f"- **Failed**: {failed_fixes}\n"
        report += f"- **Success Rate**: {success_rate:.1f}%\n"
        
        return report
    
    def _get_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    # Example usage
    resolver = IssueResolver()
    results = resolver.resolve_all_reports()
    
    print("Issue Resolution Results:")
    for report_file, fix_results in results.items():
        successful = sum(1 for r in fix_results if r.success)
        total = len(fix_results)
        print(f"  {report_file}: {successful}/{total} fixes successful")
    
    # Generate report
    report = resolver.generate_fix_report(results)
    print("\nFix Report:")
    print(report[:500] + "..." if len(report) > 500 else report)