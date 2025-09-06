"""
Agent Orchestrator - Coordinates multiple specialized agents for comprehensive analysis
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, asdict

from .report_processor import ReportProcessor, Issue, ReportSummary
from .issue_resolver import IssueResolver, FixResult
from .security_agent import SecurityAgent, SecurityVulnerability
from .performance_agent import PerformanceAgent, PerformanceIssue
from .ui_agent import UIAgent, UIIssue


@dataclass
class AgentReport:
    """Consolidated report from all agents"""
    timestamp: str
    reports_analyzed: List[str]
    total_issues: int
    issues_by_type: Dict[str, int]
    issues_by_severity: Dict[str, int]
    fixes_applied: int
    fixes_successful: int
    security_vulnerabilities: int
    performance_issues: int
    ui_issues: int
    recommendations: List[str]


class AgentOrchestrator:
    """Orchestrates multiple specialized agents for comprehensive code analysis"""
    
    def __init__(self, reports_dir: str = "analysis/reports/"):
        self.reports_dir = Path(reports_dir)
        
        # Initialize all agents
        self.report_processor = ReportProcessor(str(reports_dir))
        self.issue_resolver = IssueResolver(str(reports_dir))
        self.security_agent = SecurityAgent()
        self.performance_agent = PerformanceAgent()
        self.ui_agent = UIAgent()
        
        self.results = {}
    
    def run_comprehensive_analysis(self, fix_issues: bool = True) -> AgentReport:
        """Run comprehensive analysis using all agents"""
        print("🤖 Starting comprehensive analysis with all agents...")
        
        # Phase 1: Process existing reports
        print("📋 Phase 1: Processing existing analysis reports...")
        report_results = self._process_reports()
        
        # Phase 2: Security analysis
        print("🔒 Phase 2: Running security analysis...")
        security_results = self._run_security_analysis()
        
        # Phase 3: Performance analysis
        print("⚡ Phase 3: Running performance analysis...")
        performance_results = self._run_performance_analysis()
        
        # Phase 4: UI analysis
        print("🎨 Phase 4: Running UI/UX analysis...")
        ui_results = self._run_ui_analysis()
        
        # Phase 5: Issue resolution (if requested)
        fix_results = {}
        if fix_issues:
            print("🔧 Phase 5: Applying automated fixes...")
            fix_results = self._apply_fixes()
        
        # Phase 6: Generate consolidated report
        print("📊 Phase 6: Generating consolidated report...")
        return self._generate_consolidated_report(
            report_results, security_results, performance_results, 
            ui_results, fix_results
        )
    
    def _process_reports(self) -> Dict[str, Any]:
        """Process existing analysis reports"""
        results = {
            'reports_found': [],
            'total_issues': 0,
            'issues_by_severity': {},
            'issues_by_category': {},
            'all_issues': []
        }
        
        reports = self.report_processor.get_all_reports()
        
        for report_file in reports:
            try:
                summary, issues = self.report_processor.load_report(report_file)
                results['reports_found'].append(report_file)
                results['total_issues'] += summary.total_issues
                results['all_issues'].extend(issues)
                
                # Aggregate severity counts
                for severity in ['critical', 'high', 'medium', 'low']:
                    severity_es = {'critical': 'crítico', 'high': 'alto', 'medium': 'medio', 'low': 'bajo'}[severity]
                    if severity not in results['issues_by_severity']:
                        results['issues_by_severity'][severity] = 0
                    results['issues_by_severity'][severity] += getattr(summary, severity.replace('critical', 'critical').replace('high', 'high').replace('medium', 'medium').replace('low', 'low'), 0)
                
                # Aggregate category counts
                issues_by_category = self.report_processor.get_issues_by_category(issues)
                for category, category_issues in issues_by_category.items():
                    if category not in results['issues_by_category']:
                        results['issues_by_category'][category] = 0
                    results['issues_by_category'][category] += len(category_issues)
                    
            except Exception as e:
                print(f"Error processing {report_file}: {e}")
                continue
        
        return results
    
    def _run_security_analysis(self) -> Dict[str, Any]:
        """Run comprehensive security analysis"""
        vulnerabilities = self.security_agent.scan_project("src/")
        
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
        
        return {
            'total_vulnerabilities': len(vulnerabilities),
            'vulnerabilities': vulnerabilities,
            'by_severity': {k: len(v) for k, v in by_severity.items()},
            'by_type': {k: len(v) for k, v in by_type.items()},
            'critical_count': len([v for v in vulnerabilities if v.severity == 'crítico'])
        }
    
    def _run_performance_analysis(self) -> Dict[str, Any]:
        """Run comprehensive performance analysis"""
        performance_issues = self.performance_agent.analyze_project("src/")
        
        # Group by severity and type
        by_severity = {}
        by_type = {}
        
        for issue in performance_issues:
            if issue.severity not in by_severity:
                by_severity[issue.severity] = []
            by_severity[issue.severity].append(issue)
            
            if issue.issue_type not in by_type:
                by_type[issue.issue_type] = []
            by_type[issue.issue_type].append(issue)
        
        return {
            'total_issues': len(performance_issues),
            'issues': performance_issues,
            'by_severity': {k: len(v) for k, v in by_severity.items()},
            'by_type': {k: len(v) for k, v in by_type.items()},
            'high_impact_count': len([i for i in performance_issues if i.severity == 'alto'])
        }
    
    def _run_ui_analysis(self) -> Dict[str, Any]:
        """Run comprehensive UI/UX analysis"""
        ui_issues = self.ui_agent.analyze_project_ui("src/")
        
        # Group by severity and type
        by_severity = {}
        by_type = {}
        
        for issue in ui_issues:
            if issue.severity not in by_severity:
                by_severity[issue.severity] = []
            by_severity[issue.severity].append(issue)
            
            if issue.issue_type not in by_type:
                by_type[issue.issue_type] = []
            by_type[issue.issue_type].append(issue)
        
        return {
            'total_issues': len(ui_issues),
            'issues': ui_issues,
            'by_severity': {k: len(v) for k, v in by_severity.items()},
            'by_type': {k: len(v) for k, v in by_type.items()},
            'memory_leak_count': len([i for i in ui_issues if i.issue_type == 'memory_leak'])
        }
    
    def _apply_fixes(self) -> Dict[str, Any]:
        """Apply automated fixes using the issue resolver"""
        fix_results = self.issue_resolver.resolve_all_reports()
        
        total_fixes = 0
        successful_fixes = 0
        
        for report_file, results in fix_results.items():
            total_fixes += len(results)
            successful_fixes += sum(1 for r in results if r.success)
        
        return {
            'total_fixes_attempted': total_fixes,
            'successful_fixes': successful_fixes,
            'success_rate': (successful_fixes / total_fixes * 100) if total_fixes > 0 else 0,
            'results_by_report': fix_results
        }
    
    def _generate_consolidated_report(self, report_results: Dict, security_results: Dict, 
                                    performance_results: Dict, ui_results: Dict, 
                                    fix_results: Dict) -> AgentReport:
        """Generate consolidated report from all analysis results"""
        
        # Calculate total issues across all analyses
        total_issues = (
            report_results['total_issues'] +
            security_results['total_vulnerabilities'] +
            performance_results['total_issues'] +
            ui_results['total_issues']
        )
        
        # Aggregate issue types
        issues_by_type = {}
        issues_by_type.update(report_results.get('issues_by_category', {}))
        issues_by_type.update(security_results.get('by_type', {}))
        issues_by_type.update(performance_results.get('by_type', {}))
        issues_by_type.update(ui_results.get('by_type', {}))
        
        # Aggregate severity
        issues_by_severity = {}
        issues_by_severity.update(report_results.get('issues_by_severity', {}))
        
        # Add security severities
        for sev, count in security_results.get('by_severity', {}).items():
            if sev not in issues_by_severity:
                issues_by_severity[sev] = 0
            issues_by_severity[sev] += count
        
        # Add performance severities
        for sev, count in performance_results.get('by_severity', {}).items():
            if sev not in issues_by_severity:
                issues_by_severity[sev] = 0
            issues_by_severity[sev] += count
        
        # Add UI severities
        for sev, count in ui_results.get('by_severity', {}).items():
            if sev not in issues_by_severity:
                issues_by_severity[sev] = 0
            issues_by_severity[sev] += count
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            report_results, security_results, performance_results, ui_results
        )
        
        return AgentReport(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            reports_analyzed=report_results['reports_found'],
            total_issues=total_issues,
            issues_by_type=issues_by_type,
            issues_by_severity=issues_by_severity,
            fixes_applied=fix_results.get('total_fixes_attempted', 0),
            fixes_successful=fix_results.get('successful_fixes', 0),
            security_vulnerabilities=security_results['total_vulnerabilities'],
            performance_issues=performance_results['total_issues'],
            ui_issues=ui_results['total_issues'],
            recommendations=recommendations
        )
    
    def _generate_recommendations(self, report_results: Dict, security_results: Dict,
                                performance_results: Dict, ui_results: Dict) -> List[str]:
        """Generate prioritized recommendations based on all analysis results"""
        recommendations = []
        
        # Security recommendations (highest priority)
        if security_results['critical_count'] > 0:
            recommendations.append(
                f"🚨 URGENT: Fix {security_results['critical_count']} critical security vulnerabilities immediately"
            )
        
        if security_results['total_vulnerabilities'] > 0:
            recommendations.append(
                f"🔒 Security: Address {security_results['total_vulnerabilities']} security issues found"
            )
        
        # Performance recommendations
        if performance_results['high_impact_count'] > 0:
            recommendations.append(
                f"⚡ Performance: Optimize {performance_results['high_impact_count']} high-impact performance issues"
            )
        
        if 'expensive_operation' in performance_results.get('by_type', {}):
            count = performance_results['by_type']['expensive_operation']
            recommendations.append(
                f"💰 Caching: Implement caching for {count} expensive operations"
            )
        
        # UI recommendations
        if ui_results['memory_leak_count'] > 0:
            recommendations.append(
                f"🧠 Memory: Fix {ui_results['memory_leak_count']} potential Qt memory leaks"
            )
        
        # Database optimization
        if 'database_performance' in performance_results.get('by_type', {}):
            count = performance_results['by_type']['database_performance']
            recommendations.append(
                f"🗄️ Database: Review {count} database queries for optimization"
            )
        
        # Error handling
        if 'error_handling' in report_results.get('issues_by_category', {}):
            count = report_results['issues_by_category']['error_handling']
            recommendations.append(
                f"⚠️ Error Handling: Improve error handling in {count} locations"
            )
        
        return recommendations
    
    def save_report(self, report: AgentReport, output_dir: str = "analysis/") -> str:
        """Save consolidated report to files"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON report
        json_file = output_path / f"agent_report_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(report), f, indent=2, ensure_ascii=False)
        
        # Save HTML report
        html_file = output_path / f"agent_report_{timestamp}.html"
        html_content = self._generate_html_report(report)
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return str(html_file)
    
    def _generate_html_report(self, report: AgentReport) -> str:
        """Generate HTML report"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Music Analyzer Pro - Comprehensive Analysis Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; line-height: 1.6; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                          color: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }}
                .metric {{ background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 10px; 
                          display: inline-block; min-width: 150px; text-align: center; }}
                .critical {{ background: #dc3545; color: white; }}
                .high {{ background: #fd7e14; color: white; }}
                .medium {{ background: #ffc107; color: black; }}
                .low {{ background: #28a745; color: white; }}
                .recommendations {{ background: #e3f2fd; padding: 15px; border-radius: 5px; }}
                .chart-container {{ margin: 20px 0; }}
                ul {{ list-style-type: none; padding-left: 0; }}
                li {{ margin: 5px 0; padding: 8px; background: #f8f9fa; border-radius: 3px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🤖 Music Analyzer Pro - Comprehensive Analysis Report</h1>
                <p>Generated: {report.timestamp}</p>
                <p>Reports Analyzed: {', '.join(report.reports_analyzed)}</p>
            </div>
            
            <h2>📊 Summary Metrics</h2>
            <div class="metrics">
                <div class="metric">
                    <h3>{report.total_issues}</h3>
                    <p>Total Issues</p>
                </div>
                <div class="metric">
                    <h3>{report.security_vulnerabilities}</h3>
                    <p>Security Vulnerabilities</p>
                </div>
                <div class="metric">
                    <h3>{report.performance_issues}</h3>
                    <p>Performance Issues</p>
                </div>
                <div class="metric">
                    <h3>{report.ui_issues}</h3>
                    <p>UI Issues</p>
                </div>
            </div>
            
            <h2>🔧 Fixes Applied</h2>
            <div class="metrics">
                <div class="metric">
                    <h3>{report.fixes_applied}</h3>
                    <p>Fixes Attempted</p>
                </div>
                <div class="metric">
                    <h3>{report.fixes_successful}</h3>
                    <p>Fixes Successful</p>
                </div>
                <div class="metric">
                    <h3>{(report.fixes_successful / report.fixes_applied * 100) if report.fixes_applied > 0 else 0:.1f}%</h3>
                    <p>Success Rate</p>
                </div>
            </div>
            
            <h2>📈 Issues by Severity</h2>
            <div class="chart-container">
        """
        
        severity_colors = {'crítico': 'critical', 'alto': 'high', 'medio': 'medium', 'bajo': 'low'}
        for severity, count in report.issues_by_severity.items():
            color_class = severity_colors.get(severity, 'medium')
            html += f'<div class="metric {color_class}"><h3>{count}</h3><p>{severity.title()}</p></div>'
        
        html += """
            </div>
            
            <h2>🎯 Issues by Type</h2>
            <ul>
        """
        
        for issue_type, count in report.issues_by_type.items():
            html += f"<li><strong>{issue_type.replace('_', ' ').title()}</strong>: {count} issues</li>"
        
        html += """
            </ul>
            
            <h2>💡 Recommendations</h2>
            <div class="recommendations">
                <ul>
        """
        
        for rec in report.recommendations:
            html += f"<li>{rec}</li>"
        
        html += """
                </ul>
            </div>
            
            <footer style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #666;">
                <p>Generated by Music Analyzer Pro Agent System</p>
            </footer>
        </body>
        </html>
        """
        
        return html
    
    def get_status_summary(self) -> str:
        """Get a quick status summary"""
        reports = self.report_processor.get_all_reports()
        return f"📋 Found {len(reports)} analysis reports ready for processing"


if __name__ == "__main__":
    # Example usage
    orchestrator = AgentOrchestrator()
    
    print("🤖 Music Analyzer Pro Agent System")
    print("=" * 50)
    
    # Run comprehensive analysis
    report = orchestrator.run_comprehensive_analysis(fix_issues=True)
    
    # Save report
    html_file = orchestrator.save_report(report)
    
    print(f"\n✅ Analysis complete!")
    print(f"📊 Total issues found: {report.total_issues}")
    print(f"🔧 Fixes applied: {report.fixes_successful}/{report.fixes_applied}")
    print(f"📄 Report saved: {html_file}")
    
    # Print top recommendations
    print("\n💡 Top Recommendations:")
    for i, rec in enumerate(report.recommendations[:5], 1):
        print(f"{i}. {rec}")