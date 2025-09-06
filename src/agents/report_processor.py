"""
Report Processor Agent - Analyzes and processes analysis reports
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass


@dataclass
class Issue:
    """Represents a code issue from analysis reports"""
    file_path: str
    line_number: int
    severity: str
    category: str
    description: str
    suggestion: str
    
    @property
    def severity_emoji(self) -> str:
        """Get emoji for severity level"""
        return {
            'crítico': '🔴',
            'alto': '🟠', 
            'medio': '🟡',
            'bajo': '🟢'
        }.get(self.severity.lower(), '⚪')


@dataclass 
class ReportSummary:
    """Summary of analysis report"""
    group: str
    date: str
    total_issues: int
    critical: int
    high: int
    medium: int
    low: int
    files_analyzed: int
    files_with_issues: int


class ReportProcessor:
    """Process and analyze markdown reports from analysis/reports/"""
    
    def __init__(self, reports_dir: str = "analysis/reports/"):
        self.reports_dir = Path(reports_dir)
        
    def load_report(self, report_file: str) -> Tuple[ReportSummary, List[Issue]]:
        """Load and parse a markdown report"""
        report_path = self.reports_dir / report_file
        
        if not report_path.exists():
            raise FileNotFoundError(f"Report not found: {report_path}")
            
        with open(report_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        summary = self._parse_summary(content)
        issues = self._parse_issues(content)
        
        return summary, issues
    
    def _parse_summary(self, content: str) -> ReportSummary:
        """Parse report summary section"""
        # Extract group
        group_match = re.search(r'\*\*Grupo\*\*:\s*(\w+)', content)
        group = group_match.group(1) if group_match else "unknown"
        
        # Extract date
        date_match = re.search(r'\*\*Fecha\*\*:\s*([^\n]+)', content)
        date = date_match.group(1) if date_match else ""
        
        # Extract issue counts
        total_match = re.search(r'\*\*Total de Issues\*\*:\s*(\d+)', content)
        critical_match = re.search(r'\*\*Críticos\*\*:\s*(\d+)', content)
        high_match = re.search(r'\*\*Altos\*\*:\s*(\d+)', content)
        medium_match = re.search(r'\*\*Medios\*\*:\s*(\d+)', content)
        low_match = re.search(r'\*\*Bajos\*\*:\s*(\d+)', content)
        
        # Count files
        files_analyzed = len(re.findall(r'###\s*[✅⚠️❌].*', content))
        files_with_issues = len(re.findall(r'###\s*⚠️.*', content))
        
        return ReportSummary(
            group=group,
            date=date,
            total_issues=int(total_match.group(1)) if total_match else 0,
            critical=int(critical_match.group(1)) if critical_match else 0,
            high=int(high_match.group(1)) if high_match else 0,
            medium=int(medium_match.group(1)) if medium_match else 0,
            low=int(low_match.group(1)) if low_match else 0,
            files_analyzed=files_analyzed,
            files_with_issues=files_with_issues
        )
    
    def _parse_issues(self, content: str) -> List[Issue]:
        """Parse individual issues from report"""
        issues = []
        
        # Find all file sections
        file_sections = re.findall(
            r'### ⚠️ ([^\n]+)\n\*\*Líneas\*\*:[^\n]+\n\n((?:- [🔴🟠🟡🟢].*?\n(?:  - \*Sugerencia\*:.*?\n)?)*)',
            content,
            re.MULTILINE | re.DOTALL
        )
        
        for file_path, issues_text in file_sections:
            # Parse individual issues
            issue_matches = re.findall(
                r'- ([🔴🟠🟡🟢]) \*\*Línea (\d+)\*\* \(([^)]+)\): ([^\n]+)\n  - \*Sugerencia\*: ([^\n]+)',
                issues_text
            )
            
            for emoji, line_num, category, description, suggestion in issue_matches:
                severity = self._emoji_to_severity(emoji)
                
                issues.append(Issue(
                    file_path=file_path.strip(),
                    line_number=int(line_num),
                    severity=severity,
                    category=category,
                    description=description,
                    suggestion=suggestion
                ))
        
        return issues
    
    def _emoji_to_severity(self, emoji: str) -> str:
        """Convert emoji to severity level"""
        return {
            '🔴': 'crítico',
            '🟠': 'alto',
            '🟡': 'medio', 
            '🟢': 'bajo'
        }.get(emoji, 'unknown')
    
    def get_all_reports(self) -> List[str]:
        """Get list of all available reports"""
        if not self.reports_dir.exists():
            return []
            
        return [f.name for f in self.reports_dir.glob("*.md")]
    
    def get_issues_by_severity(self, issues: List[Issue]) -> Dict[str, List[Issue]]:
        """Group issues by severity"""
        grouped = {}
        for issue in issues:
            if issue.severity not in grouped:
                grouped[issue.severity] = []
            grouped[issue.severity].append(issue)
        return grouped
    
    def get_issues_by_category(self, issues: List[Issue]) -> Dict[str, List[Issue]]:
        """Group issues by category"""
        grouped = {}
        for issue in issues:
            if issue.category not in grouped:
                grouped[issue.category] = []
            grouped[issue.category].append(issue)
        return grouped
    
    def get_issues_by_file(self, issues: List[Issue]) -> Dict[str, List[Issue]]:
        """Group issues by file"""
        grouped = {}
        for issue in issues:
            if issue.file_path not in grouped:
                grouped[issue.file_path] = []
            grouped[issue.file_path].append(issue)
        return grouped
    
    def export_json(self, summary: ReportSummary, issues: List[Issue], output_path: str):
        """Export report data to JSON"""
        data = {
            'summary': {
                'group': summary.group,
                'date': summary.date,
                'total_issues': summary.total_issues,
                'severity_breakdown': {
                    'critical': summary.critical,
                    'high': summary.high,
                    'medium': summary.medium,
                    'low': summary.low
                },
                'files_analyzed': summary.files_analyzed,
                'files_with_issues': summary.files_with_issues
            },
            'issues': [
                {
                    'file_path': issue.file_path,
                    'line_number': issue.line_number,
                    'severity': issue.severity,
                    'category': issue.category,
                    'description': issue.description,
                    'suggestion': issue.suggestion
                }
                for issue in issues
            ]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def generate_consolidated_report(self) -> str:
        """Generate consolidated HTML report from all analysis reports"""
        all_reports = self.get_all_reports()
        consolidated_data = []
        
        for report_file in all_reports:
            try:
                summary, issues = self.load_report(report_file)
                consolidated_data.append({
                    'report_file': report_file,
                    'summary': summary,
                    'issues': issues
                })
            except Exception as e:
                print(f"Error processing {report_file}: {e}")
                continue
        
        return self._generate_html_report(consolidated_data)
    
    def _generate_html_report(self, data: List[Dict]) -> str:
        """Generate HTML report from consolidated data"""
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Music Analyzer Pro - Consolidated Analysis Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .summary { background: #f5f5f5; padding: 15px; border-radius: 5px; margin-bottom: 20px; }
                .issue { margin: 10px 0; padding: 10px; border-left: 4px solid #ccc; }
                .critical { border-color: #dc3545; }
                .high { border-color: #fd7e14; }
                .medium { border-color: #ffc107; }
                .low { border-color: #28a745; }
                .file-path { font-weight: bold; color: #007bff; }
                .line-number { background: #e9ecef; padding: 2px 6px; border-radius: 3px; }
            </style>
        </head>
        <body>
            <h1>Music Analyzer Pro - Consolidated Analysis Report</h1>
            <p>Generated on: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """</p>
        """
        
        for report_data in data:
            summary = report_data['summary']
            issues = report_data['issues']
            
            html += f"""
            <div class="summary">
                <h2>📋 {summary.group.title()} Analysis ({report_data['report_file']})</h2>
                <p><strong>Date:</strong> {summary.date}</p>
                <p><strong>Total Issues:</strong> {summary.total_issues}</p>
                <p><strong>Files Analyzed:</strong> {summary.files_analyzed}</p>
                <p><strong>Files with Issues:</strong> {summary.files_with_issues}</p>
                <div style="display: flex; gap: 15px;">
                    <span>🔴 Critical: {summary.critical}</span>
                    <span>🟠 High: {summary.high}</span>
                    <span>🟡 Medium: {summary.medium}</span>
                    <span>🟢 Low: {summary.low}</span>
                </div>
            </div>
            
            <h3>Issues by File</h3>
            """
            
            issues_by_file = self.get_issues_by_file(issues)
            for file_path, file_issues in issues_by_file.items():
                html += f'<h4 class="file-path">📄 {file_path}</h4>'
                
                for issue in file_issues:
                    html += f'''
                    <div class="issue {issue.severity}">
                        <div>
                            {issue.severity_emoji} 
                            <span class="line-number">Line {issue.line_number}</span>
                            <strong>({issue.category})</strong> {issue.description}
                        </div>
                        <div style="margin-top: 5px; font-style: italic; color: #666;">
                            💡 {issue.suggestion}
                        </div>
                    </div>
                    '''
        
        html += """
        </body>
        </html>
        """
        
        return html


if __name__ == "__main__":
    # Example usage
    processor = ReportProcessor()
    reports = processor.get_all_reports()
    
    print(f"Found {len(reports)} reports:")
    for report in reports:
        print(f"  - {report}")
        
    # Process first report
    if reports:
        summary, issues = processor.load_report(reports[0])
        print(f"\nReport Summary:")
        print(f"  Group: {summary.group}")
        print(f"  Total Issues: {summary.total_issues}")
        print(f"  Files with Issues: {summary.files_with_issues}")
        
        print(f"\nFirst 3 issues:")
        for issue in issues[:3]:
            print(f"  {issue.severity_emoji} {issue.file_path}:{issue.line_number} - {issue.description}")