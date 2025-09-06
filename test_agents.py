#!/usr/bin/env python3
"""
Test and demonstrate the agent system
"""

import asyncio
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.agents.orchestrator import AgentOrchestrator, TaskPriority
from src.agents.audio_analysis_agent import AudioAnalysisAgent
from src.agents.ui_enhancement_agent import UIEnhancementAgent
from src.agents.database_optimization_agent import DatabaseOptimizationAgent

import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AgentDemo:
    """Demonstrate agent capabilities"""
    
    def __init__(self):
        self.orchestrator = None
        self.test_files = []
        self._find_test_files()
    
    def _find_test_files(self):
        """Find audio files for testing"""
        audio_test_dir = Path("AudioTest")
        if audio_test_dir.exists():
            self.test_files = list(audio_test_dir.glob("*.flac"))[:3]  # First 3 files
            logger.info(f"Found {len(self.test_files)} test files")
    
    async def initialize(self):
        """Initialize orchestrator and agents"""
        config = {
            'db_path': 'music_library.db',
            'audio_workers': 2,
            'orchestrator_workers': 2,
            'db_cache_size': 500
        }
        
        self.orchestrator = AgentOrchestrator(config)
        await self.orchestrator.start()
        logger.info("✅ Agent Orchestrator initialized")
    
    async def test_audio_analysis(self):
        """Test audio analysis agent"""
        if not self.test_files:
            logger.warning("No test files found")
            return
        
        logger.info("\n🎵 Testing Audio Analysis Agent...")
        
        for file_path in self.test_files[:2]:  # Analyze first 2 files
            logger.info(f"\nAnalyzing: {file_path.name}")
            
            # Submit analysis task
            task_id = self.orchestrator.submit_audio_analysis(
                file_path=str(file_path),
                priority=TaskPriority.HIGH,
                callback=self._audio_callback
            )
            
            # Wait for result
            await asyncio.sleep(0.5)  # Give it time to process
    
    def _audio_callback(self, result, error=None):
        """Callback for audio analysis"""
        if error:
            logger.error(f"Analysis failed: {error}")
        elif result:
            logger.info(f"""
            📊 Audio Analysis Results:
            ├── BPM: {result.bpm:.1f}
            ├── Key: {result.key}
            ├── Energy: {result.energy:.2f}/10
            ├── Danceability: {result.danceability:.2%}
            ├── Valence: {result.valence:.2%}
            ├── Tempo Stability: {result.tempo_stability:.2%}
            ├── Dynamic Range: {result.dynamic_range:.1f} dB
            └── Segments: {len(result.segments)} detected
            """)
    
    async def test_database_optimization(self):
        """Test database optimization agent"""
        logger.info("\n🗄️ Testing Database Optimization Agent...")
        
        queries = [
            ("SELECT COUNT(*) FROM audio_tracks", ()),
            ("SELECT * FROM audio_tracks WHERE bpm > ? LIMIT 5", (120,)),
            ("SELECT artist, COUNT(*) as count FROM audio_tracks GROUP BY artist", ())
        ]
        
        for query, params in queries:
            task_id = self.orchestrator.submit_db_optimization(
                query=query,
                params=params,
                priority=TaskPriority.NORMAL,
                callback=lambda result, error=None: self._db_callback(query, result, error)
            )
            
            await asyncio.sleep(0.2)
    
    def _db_callback(self, query, result, error):
        """Callback for database operations"""
        if error:
            logger.error(f"Query failed: {error}")
        elif result:
            optimized_query, rows = result
            logger.info(f"""
            📋 Database Query Results:
            ├── Original: {query[:50]}...
            ├── Optimized: {optimized_query[:50]}...
            └── Rows returned: {len(rows)}
            """)
    
    async def test_batch_analysis(self):
        """Test batch audio analysis"""
        if len(self.test_files) < 2:
            logger.warning("Not enough files for batch analysis")
            return
        
        logger.info("\n📦 Testing Batch Audio Analysis...")
        
        file_paths = [str(f) for f in self.test_files]
        
        def batch_callback(results, error=None):
            if error:
                logger.error(f"Batch analysis failed: {error}")
            elif results:
                logger.info(f"\n✅ Batch Analysis Complete!")
                for path, features in results.items():
                    if features:
                        logger.info(f"  • {Path(path).name}: BPM={features.bpm:.1f}, Key={features.key}")
        
        task_id = self.orchestrator.batch_audio_analysis(
            file_paths=file_paths,
            priority=TaskPriority.LOW,
            callback=batch_callback
        )
        
        logger.info(f"Submitted batch task: {task_id}")
        await asyncio.sleep(5)  # Give time for batch processing
    
    async def show_statistics(self):
        """Show orchestrator statistics"""
        stats = self.orchestrator.get_statistics()
        
        logger.info(f"""
        📈 Orchestrator Statistics:
        ├── Active Agents: {', '.join(stats['agents'])}
        ├── Queue Size: {stats['queue_size']}
        ├── Running Tasks: {stats['running_tasks']}
        ├── Cached Results: {stats['cached_results']}
        ├── Task History: {stats['task_history']} tasks
        └── Worker Threads: {stats['worker_threads']}
        """)
        
        if stats['performance_metrics']:
            logger.info("\n⚡ Performance Metrics:")
            for key, metrics in stats['performance_metrics'].items():
                logger.info(f"""  {key}:
                  • Executions: {metrics['total_executions']}
                  • Success Rate: {metrics['successful']}/{metrics['total_executions']}
                  • Avg Time: {metrics['avg_time']:.3f}s""")
    
    async def run_demo(self):
        """Run complete demonstration"""
        try:
            # Initialize
            await self.initialize()
            
            # Run tests
            await self.test_audio_analysis()
            await self.test_database_optimization()
            await self.test_batch_analysis()
            
            # Show statistics
            await self.show_statistics()
            
            # Export report
            self.orchestrator.export_report("agent_report.json")
            logger.info("\n📄 Report exported to agent_report.json")
            
        except Exception as e:
            logger.error(f"Demo failed: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            if self.orchestrator:
                self.orchestrator.stop()
                logger.info("\n🛑 Agent Orchestrator stopped")


async def main():
    """Main entry point"""
    logger.info("""
    ╔══════════════════════════════════════════╗
    ║   Music Analyzer Pro - Agent System     ║
    ║         Demonstration & Testing          ║
    ╚══════════════════════════════════════════╝
    """)
    
    demo = AgentDemo()
    await demo.run_demo()


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())