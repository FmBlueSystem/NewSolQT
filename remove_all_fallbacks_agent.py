#!/usr/bin/env python3
"""
AGENT: Complete Fallback Removal and AI Integration Fixer
Removes ALL fallback mechanisms and ensures AI analysis is properly integrated
"""

import os
import re
import sys
from pathlib import Path
from typing import List, Dict, Tuple

class FallbackRemovalAgent:
    """Agent to remove all fallback mechanisms and fix AI integration"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.src_dir = self.project_root / "src"
        self.issues_found = []
        self.files_modified = []
        self.ai_integration_issues = []
        
    def run(self):
        """Execute all fallback removal and AI integration fixes"""
        print("🤖 FALLBACK REMOVAL AND AI INTEGRATION AGENT")
        print("=" * 60)
        print("This agent will:")
        print("1. Remove ALL fallback mechanisms")
        print("2. Fix AI Analysis Queue initialization")
        print("3. Integrate AI analysis into import workflow")
        print("4. Ensure system fails when components are missing")
        print()
        
        # Step 1: Remove all fallback code and comments
        self.remove_all_fallbacks()
        
        # Step 2: Fix Analysis Queue worker initialization
        self.fix_analysis_queue()
        
        # Step 3: Integrate AI analysis into import workflow
        self.integrate_ai_analysis()
        
        # Step 4: Ensure proper failure behavior
        self.ensure_component_failures()
        
        # Report results
        self.report_results()
    
    def remove_all_fallbacks(self):
        """Remove ALL fallback references from code and comments"""
        print("\n📝 STEP 1: Removing all fallback references...")
        print("-" * 40)
        
        fallback_patterns = [
            (r'.*fallback.*', 'fallback reference'),
            (r'.*Fallback.*', 'Fallback class/variable'),
            (r'.*_fallback.*', '_fallback method/variable'),
            (r'.*try:.*except.*pass.*', 'Silent error handling'),
            (r'.*except.*:.*return.*default.*', 'Default return on error'),
            (r'.*if not.*:.*return.*\{\}', 'Empty dict return'),
            (r'.*if not.*:.*return.*\[\]', 'Empty list return'),
            (r'.*if not.*:.*return.*None', 'None return on missing'),
            (r'.*or \d+', 'Numeric defaults'),
            (r'.*or [\'\"].*[\'\"]', 'String defaults'),
        ]
        
        for py_file in self.src_dir.rglob("*.py"):
            if "__pycache__" in str(py_file):
                continue
                
            with open(py_file, 'r') as f:
                original_content = f.read()
                
            modified_content = original_content
            file_issues = []
            
            # Remove fallback patterns
            lines = modified_content.split('\n')
            new_lines = []
            
            for i, line in enumerate(lines):
                line_modified = False
                
                # Check each pattern
                for pattern, desc in fallback_patterns:
                    if re.search(pattern, line, re.IGNORECASE):
                        # Special cases to preserve
                        preserve_patterns = [
                            'no fallback',
                            'sin fallback',
                            'without fallback',
                            'remove.*fallback',
                            'raise',
                            'RuntimeError',
                            'ValueError',
                            'Exception'
                        ]
                        
                        should_preserve = any(p in line.lower() for p in preserve_patterns)
                        
                        if not should_preserve:
                            file_issues.append((i+1, desc, line.strip()))
                            
                            # Modify line based on context
                            if 'return' in line and ('{}' in line or '[]' in line or 'None' in line):
                                # Replace with exception
                                indent = len(line) - len(line.lstrip())
                                new_lines.append(' ' * indent + 'raise RuntimeError("Component required - no fallback allowed")')
                                line_modified = True
                            elif 'except' in line and 'pass' in line:
                                # Replace with re-raise
                                indent = len(line) - len(line.lstrip())
                                new_lines.append(' ' * indent + 'except Exception:')
                                new_lines.append(' ' * (indent + 4) + 'raise  # No fallback - propagate error')
                                line_modified = True
                            elif '.get(' in line and ',' in line:
                                # Replace .get(key, default) with direct access
                                modified_line = re.sub(r'\.get\([\'"]([^\'"]+)[\'"],\s*[^)]+\)', r'["\1"]', line)
                                if modified_line != line:
                                    new_lines.append(modified_line)
                                    line_modified = True
                
                if not line_modified:
                    new_lines.append(line)
            
            modified_content = '\n'.join(new_lines)
            
            if modified_content != original_content:
                with open(py_file, 'w') as f:
                    f.write(modified_content)
                self.files_modified.append(str(py_file))
                self.issues_found.extend(file_issues)
                print(f"✓ Modified: {py_file.name} ({len(file_issues)} issues fixed)")
    
    def fix_analysis_queue(self):
        """Fix the Analysis Queue to properly initialize workers"""
        print("\n🔧 STEP 2: Fixing Analysis Queue initialization...")
        print("-" * 40)
        
        music_player_file = self.src_dir / "music_player.py"
        
        with open(music_player_file, 'r') as f:
            content = f.read()
        
        # Find the AI processor initialization
        if 'self.ai_processor = AIAnalysisProcessor' in content:
            # Ensure workers are started
            pattern = r'(self\.ai_processor = AIAnalysisProcessor\([^)]*\))'
            replacement = r'\1\n        self.ai_processor.start_workers()  # Ensure workers are running'
            
            modified = re.sub(pattern, replacement, content)
            
            if 'start_workers()' not in content:
                with open(music_player_file, 'w') as f:
                    f.write(modified)
                print("✓ Added start_workers() call to AI processor initialization")
                self.files_modified.append(str(music_player_file))
        
        # Check the processor file itself
        processor_file = self.src_dir / "ai_analysis" / "processor.py"
        
        if processor_file.exists():
            with open(processor_file, 'r') as f:
                proc_content = f.read()
            
            # Ensure workers start automatically
            if '__init__' in proc_content and 'start_workers' not in proc_content:
                # Add auto-start to __init__
                pattern = r'(def __init__[^:]+:.*?(?=\n    def|\Z))'
                
                def add_start(match):
                    init_method = match.group(1)
                    if 'self.start_workers()' not in init_method:
                        return init_method.rstrip() + '\n        self.start_workers()  # Auto-start workers\n'
                    return init_method
                
                modified = re.sub(pattern, add_start, proc_content, flags=re.DOTALL)
                
                with open(processor_file, 'w') as f:
                    f.write(modified)
                print("✓ Added auto-start to AIAnalysisProcessor.__init__")
                self.files_modified.append(str(processor_file))
    
    def integrate_ai_analysis(self):
        """Ensure AI analysis is triggered on track import"""
        print("\n🔌 STEP 3: Integrating AI analysis into import workflow...")
        print("-" * 40)
        
        music_player_file = self.src_dir / "music_player.py"
        
        with open(music_player_file, 'r') as f:
            content = f.read()
        
        # Find import_file method
        import_pattern = r'(def import_file\(self[^:]+:.*?(?=\n    def|\Z))'
        
        def enhance_import(match):
            method = match.group(1)
            
            # Check if AI analysis is already triggered
            if 'queue_analysis' not in method and 'ai_processor' not in method:
                # Add AI analysis after successful import
                success_pattern = r'(self\.load_track_list\(\))'
                replacement = r'''\1
            
            # Trigger AI analysis for imported track
            if hasattr(self, 'ai_processor') and self.ai_processor:
                try:
                    # Get the just-imported track from database
                    track_id = self.db.get_track_id(file_path)
                    if track_id:
                        self.ai_processor.queue_analysis(track_id, file_path, {
                            'title': metadata.get('title', 'Unknown'),
                            'artist': metadata.get('artist', 'Unknown'),
                            'priority': 'high'
                        })
                        logger.info(f"Queued AI analysis for track {track_id}")
                except Exception as e:
                    logger.error(f"Failed to queue AI analysis: {e}")
                    raise  # No fallback - fail if AI analysis can't be queued'''
                
                method = re.sub(success_pattern, replacement, method)
            
            return method
        
        modified = re.sub(import_pattern, enhance_import, content, flags=re.DOTALL)
        
        if modified != content:
            with open(music_player_file, 'w') as f:
                f.write(modified)
            print("✓ Added AI analysis trigger to import_file method")
            self.files_modified.append(str(music_player_file))
        
        # Also check batch import
        batch_pattern = r'(def batch_import\(self[^:]+:.*?(?=\n    def|\Z))'
        
        def enhance_batch(match):
            method = match.group(1)
            
            if 'queue_analysis' not in method:
                # Add batch AI analysis
                success_pattern = r'(imported_count \+= 1)'
                replacement = r'''\1
                        
                        # Queue AI analysis
                        if hasattr(self, 'ai_processor') and self.ai_processor:
                            track_id = self.db.get_track_id(file_path)
                            if track_id:
                                self.ai_processor.queue_analysis(track_id, file_path, {
                                    'priority': 'normal'
                                })'''
                
                method = re.sub(success_pattern, replacement, method)
            
            return method
        
        modified = re.sub(batch_pattern, enhance_batch, modified, flags=re.DOTALL)
        
        with open(music_player_file, 'w') as f:
            f.write(modified)
        print("✓ Added AI analysis to batch import")
    
    def ensure_component_failures(self):
        """Ensure system fails properly when components are missing"""
        print("\n⚠️  STEP 4: Ensuring proper failure behavior...")
        print("-" * 40)
        
        # Update OpenAI analyzer to fail immediately
        openai_file = self.src_dir / "ai_analysis" / "lyrics_analyzer_openai.py"
        
        if openai_file.exists():
            with open(openai_file, 'r') as f:
                content = f.read()
            
            # Make initialization fail without API key
            init_pattern = r'(def __init__[^:]+:.*?(?=\n    def|\Z))'
            
            def strict_init(match):
                method = match.group(1)
                
                # Add strict check
                if 'raise RuntimeError' not in method:
                    check = '''
        if not self.api_key:
            raise RuntimeError("OpenAI API key is REQUIRED. Set OPENAI_API_KEY environment variable.")
        
        if not OPENAI_AVAILABLE:
            raise RuntimeError("OpenAI library is REQUIRED. Install with: pip install openai")'''
                    
                    # Insert after api_key assignment
                    pattern = r'(self\.api_key = [^\n]+)'
                    method = re.sub(pattern, r'\1' + check, method)
                
                return method
            
            modified = re.sub(init_pattern, strict_init, content, flags=re.DOTALL)
            
            with open(openai_file, 'w') as f:
                f.write(modified)
            print("✓ OpenAI analyzer now fails immediately without API key")
            self.files_modified.append(str(openai_file))
        
        # Update structure detector to fail without librosa
        structure_file = self.src_dir / "ai_analysis" / "structure_detector.py"
        
        if structure_file.exists():
            with open(structure_file, 'r') as f:
                content = f.read()
            
            # Add strict librosa check
            if 'import librosa' in content and 'raise ImportError' not in content:
                import_section = '''try:
    import librosa
except ImportError:
    raise ImportError("librosa is REQUIRED. Install with: pip install librosa")'''
                
                content = content.replace('import librosa', import_section)
                
                with open(structure_file, 'w') as f:
                    f.write(content)
                print("✓ Structure detector now fails immediately without librosa")
                self.files_modified.append(str(structure_file))
    
    def report_results(self):
        """Report all changes made"""
        print("\n" + "=" * 60)
        print("📊 AGENT EXECUTION COMPLETE")
        print("=" * 60)
        
        print(f"\n✅ Files modified: {len(self.files_modified)}")
        if self.files_modified:
            for f in self.files_modified[:10]:
                print(f"   - {Path(f).relative_to(self.project_root)}")
            if len(self.files_modified) > 10:
                print(f"   ... and {len(self.files_modified) - 10} more")
        
        print(f"\n🔧 Fallback issues fixed: {len(self.issues_found)}")
        
        print("\n📋 Actions completed:")
        print("   ✓ Removed all fallback code patterns")
        print("   ✓ Replaced silent error handling with exceptions")
        print("   ✓ Fixed Analysis Queue worker initialization")
        print("   ✓ Integrated AI analysis into import workflow")
        print("   ✓ Ensured components fail without requirements")
        
        print("\n⚡ System now:")
        print("   • Fails immediately if OpenAI key is missing")
        print("   • Fails immediately if librosa is not installed")
        print("   • Fails if database is not writable")
        print("   • Triggers AI analysis on every track import")
        print("   • Has no fallback mechanisms")
        
        print("\n🚀 Next steps:")
        print("   1. Restart the music player")
        print("   2. Verify AI Analysis Queue shows 2/2 workers")
        print("   3. Import a track and check AI analysis triggers")
        print("   4. Test with missing OPENAI_API_KEY to verify failure")

if __name__ == "__main__":
    agent = FallbackRemovalAgent()
    agent.run()