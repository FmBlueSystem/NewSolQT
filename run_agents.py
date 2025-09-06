#!/usr/bin/env python3
"""
Music Analyzer Pro - Agent System Runner
Run comprehensive analysis using specialized agents
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from agents.agent_orchestrator import AgentOrchestrator


def main():
    """Main entry point for running agents"""
    print("🤖 Music Analyzer Pro - Comprehensive Agent Analysis")
    print("=" * 60)
    
    # Initialize orchestrator
    orchestrator = AgentOrchestrator()
    
    # Show initial status
    status = orchestrator.get_status_summary()
    print(f"{status}\n")
    
    # Ask user what to do
    print("Available options:")
    print("1. Run full analysis with automated fixes")
    print("2. Run analysis only (no fixes)")
    print("3. Process existing reports only")
    print("4. Security scan only")
    print("5. Performance analysis only")
    print("6. UI analysis only")
    
    try:
        choice = input("\nSelect option (1-6): ").strip()
        
        if choice == "1":
            print("\n🚀 Running comprehensive analysis with fixes...")
            report = orchestrator.run_comprehensive_analysis(fix_issues=True)
            
        elif choice == "2":
            print("\n🔍 Running comprehensive analysis (no fixes)...")
            report = orchestrator.run_comprehensive_analysis(fix_issues=False)
            
        elif choice == "3":
            print("\n📋 Processing existing reports...")
            # Just process reports
            report_results = orchestrator._process_reports()
            print(f"Processed {len(report_results['reports_found'])} reports")
            print(f"Found {report_results['total_issues']} total issues")
            return
            
        elif choice == "4":
            print("\n🔒 Running security analysis...")
            security_results = orchestrator._run_security_analysis()
            security_report = orchestrator.security_agent.generate_security_report(
                security_results['vulnerabilities']
            )
            print(security_report)
            return
            
        elif choice == "5":
            print("\n⚡ Running performance analysis...")
            performance_results = orchestrator._run_performance_analysis()
            performance_report = orchestrator.performance_agent.generate_performance_report(
                performance_results['issues']
            )
            print(performance_report)
            return
            
        elif choice == "6":
            print("\n🎨 Running UI analysis...")
            ui_results = orchestrator._run_ui_analysis()
            ui_report = orchestrator.ui_agent.generate_ui_report(ui_results['issues'])
            print(ui_report)
            return
            
        else:
            print("❌ Invalid choice. Exiting.")
            return
        
        # Save and display results for comprehensive analyses
        html_file = orchestrator.save_report(report)
        
        print("\n" + "=" * 60)
        print("✅ ANALYSIS COMPLETE!")
        print("=" * 60)
        
        print(f"📊 Total Issues Found: {report.total_issues}")
        print(f"🔒 Security Vulnerabilities: {report.security_vulnerabilities}")
        print(f"⚡ Performance Issues: {report.performance_issues}")
        print(f"🎨 UI Issues: {report.ui_issues}")
        
        if report.fixes_applied > 0:
            success_rate = (report.fixes_successful / report.fixes_applied * 100)
            print(f"🔧 Fixes Applied: {report.fixes_successful}/{report.fixes_applied} ({success_rate:.1f}% success rate)")
        
        print(f"\n📄 Detailed report saved: {html_file}")
        
        # Show top recommendations
        if report.recommendations:
            print("\n💡 TOP RECOMMENDATIONS:")
            for i, rec in enumerate(report.recommendations[:5], 1):
                print(f"  {i}. {rec}")
        
        # Show severity breakdown
        print(f"\n📈 ISSUES BY SEVERITY:")
        severity_emojis = {'crítico': '🔴', 'alto': '🟠', 'medio': '🟡', 'bajo': '🟢'}
        for severity, count in report.issues_by_severity.items():
            emoji = severity_emojis.get(severity, '⚪')
            print(f"  {emoji} {severity.title()}: {count}")
        
    except KeyboardInterrupt:
        print("\n\n❌ Analysis interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error during analysis: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()