"""
Agent Integration Module - Connects agents with the main UI
"""

from PyQt6.QtCore import QThread, pyqtSignal, QTimer, QObject
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar
import asyncio
import logging
from typing import Optional, Dict, Any
from pathlib import Path

try:
    from agents.orchestrator import AgentOrchestrator, TaskPriority  # type: ignore
    _AGENTS_AVAILABLE = True
except Exception:
    AgentOrchestrator = None  # type: ignore
    TaskPriority = None  # type: ignore
    _AGENTS_AVAILABLE = False

logger = logging.getLogger(__name__)


class AgentWorker(QThread):
    """Background worker for agent operations"""
    
    # Signals
    analysis_complete = pyqtSignal(str, dict)  # file_path, results
    progress_update = pyqtSignal(int, int, str)  # current, total, message
    error_occurred = pyqtSignal(str)
    
    def __init__(self, orchestrator: AgentOrchestrator):
        super().__init__()
        self.orchestrator = orchestrator
        self.pending_files = []
        self._running = True
    
    def add_file(self, file_path: str):
        """Add file for analysis"""
        self.pending_files.append(file_path)
    
    def run(self):
        """Process pending files"""
        while self._running:
            if self.pending_files:
                file_path = self.pending_files.pop(0)
                self._analyze_file(file_path)
            else:
                self.msleep(100)  # Sleep for 100ms
    
    def _analyze_file(self, file_path: str):
        """Analyze single file"""
        try:
            # Submit to orchestrator
            task_id = self.orchestrator.submit_audio_analysis(
                file_path=file_path,
                priority=TaskPriority.HIGH,
                callback=lambda result, error=None: self._handle_result(file_path, result, error)
            )
            
            # Wait for completion (with timeout)
            result = self.orchestrator.get_result(task_id, timeout=10)
            
            if result:
                self.analysis_complete.emit(file_path, {
                    'bpm': result.bpm,
                    'key': result.key,
                    'energy': result.energy,
                    'danceability': result.danceability,
                    'valence': result.valence,
                    'segments': len(result.segments)
                })
                
        except Exception as e:
            logger.error(f"Analysis failed for {file_path}: {e}")
            self.error_occurred.emit(str(e))
    
    def _handle_result(self, file_path: str, result, error):
        """Handle analysis result"""
        if error:
            self.error_occurred.emit(f"Analysis failed: {error}")
        elif result:
            logger.info(f"Analysis complete for {Path(file_path).name}")
    
    def stop(self):
        """Stop worker"""
        self._running = False


class AgentIntegration(QObject):
    """Integration layer between agents and main application"""
    
    # Signals
    agents_ready = pyqtSignal()
    analysis_started = pyqtSignal(str)
    analysis_completed = pyqtSignal(str, dict)
    batch_progress = pyqtSignal(int, int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.orchestrator = None
        self.worker = None
        self.is_initialized = False
        
    async def initialize(self, db_path: str):
        """Initialize agent system"""
        try:
            if not _AGENTS_AVAILABLE:
                logger.info("Agent system unavailable (optional deps missing). Skipping initialization.")
                self.is_initialized = False
                return
            config = {
                'db_path': db_path,
                'audio_workers': 3,
                'orchestrator_workers': 2,
                'db_cache_size': 500
            }
            
            self.orchestrator = AgentOrchestrator(config)
            await self.orchestrator.start()
            
            # Create worker thread
            self.worker = AgentWorker(self.orchestrator)
            self.worker.analysis_complete.connect(self._on_analysis_complete)
            self.worker.error_occurred.connect(self._on_error)
            self.worker.start()
            
            self.is_initialized = True
            self.agents_ready.emit()
            
            logger.info("Agent integration initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize agents: {e}")
    
    def analyze_file(self, file_path: str):
        """Analyze single audio file"""
        if not self.is_initialized:
            logger.warning("Agents not initialized")
            return
        
        self.analysis_started.emit(file_path)
        
        if self.worker:
            self.worker.add_file(file_path)
    
    def batch_analyze(self, file_paths: list):
        """Analyze multiple files"""
        if not self.is_initialized:
            logger.warning("Agents not initialized")
            return
        
        def progress_callback(current, total, filename):
            self.batch_progress.emit(current, total)
        
        task_id = self.orchestrator.batch_audio_analysis(
            file_paths=file_paths,
            priority=TaskPriority.LOW,
            callback=lambda results, error=None: self._handle_batch_results(results, error)
        )
        
        logger.info(f"Batch analysis started for {len(file_paths)} files")
    
    def _on_analysis_complete(self, file_path: str, results: dict):
        """Handle completed analysis"""
        self.analysis_completed.emit(file_path, results)
    
    def _on_error(self, error_msg: str):
        """Handle errors"""
        logger.error(f"Agent error: {error_msg}")
    
    def _handle_batch_results(self, results, error):
        """Handle batch analysis results"""
        if error:
            logger.error(f"Batch analysis failed: {error}")
        elif results:
            logger.info(f"Batch analysis complete: {len(results)} files processed")
    
    def get_recommendations(self, current_track: dict, limit: int = 10):
        """Get track recommendations"""
        if not self.orchestrator:
            return []
        
        # Use audio agent for recommendations
        audio_agent = self.orchestrator.agents.get('audio')
        if audio_agent and current_track:
            # This would need the full AudioFeatures object
            # Simplified for now
            pass
        
        return []
    
    def apply_ui_theme(self, widget: QWidget, theme_name: str):
        """Apply UI theme using UI agent"""
        if not self.orchestrator:
            return
        
        ui_agent = self.orchestrator.agents.get('ui')
        if ui_agent:
            ui_agent.apply_theme(widget, theme_name)
    
    def animate_widget(self, widget: QWidget, animation_type: str, **kwargs):
        """Animate widget using UI agent"""
        if not self.orchestrator:
            return
        
        ui_agent = self.orchestrator.agents.get('ui')
        if ui_agent:
            if animation_type == 'fade_in':
                ui_agent.animate_fade_in(widget)
            elif animation_type == 'pulse':
                ui_agent.create_pulse_animation(widget)
            # Add more animation types as needed
    
    def optimize_database(self):
        """Trigger database optimization"""
        if not self.orchestrator:
            return
        
        self.orchestrator.submit_task({
            'id': f'db_optimize_{asyncio.get_event_loop().time()}',
            'agent_type': 'database',
            'action': 'optimize_schema',
            'params': {},
            'priority': TaskPriority.BACKGROUND
        })
    
    def get_statistics(self) -> dict:
        """Get agent system statistics"""
        if self.orchestrator:
            return self.orchestrator.get_statistics()
        return {}
    
    def cleanup(self):
        """Clean up resources"""
        if self.worker:
            self.worker.stop()
            self.worker.wait()
        
        if self.orchestrator:
            self.orchestrator.stop()


class AgentStatusWidget(QWidget):
    """Widget to display agent system status"""
    
    def __init__(self, agent_integration: AgentIntegration, parent=None):
        super().__init__(parent)
        self.agent_integration = agent_integration
        self.init_ui()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(5000)  # Update every 5 seconds
    
    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("🤖 Agent System Status")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)
        
        # Status labels
        self.status_label = QLabel("Initializing...")
        self.queue_label = QLabel("Queue: 0")
        self.cache_label = QLabel("Cache: 0")
        self.performance_label = QLabel("Performance: --")
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.queue_label)
        layout.addWidget(self.cache_label)
        layout.addWidget(self.performance_label)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.optimize_btn = QPushButton("Optimize DB")
        self.optimize_btn.clicked.connect(self.agent_integration.optimize_database)
        button_layout.addWidget(self.optimize_btn)
        
        self.stats_btn = QPushButton("View Stats")
        self.stats_btn.clicked.connect(self.show_statistics)
        button_layout.addWidget(self.stats_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Connect signals
        self.agent_integration.agents_ready.connect(self.on_agents_ready)
        self.agent_integration.analysis_completed.connect(self.on_analysis_complete)
    
    def on_agents_ready(self):
        """Handle agents ready"""
        self.status_label.setText("✅ Agents Ready")
        self.status_label.setStyleSheet("color: green;")
    
    def on_analysis_complete(self, file_path: str, results: dict):
        """Handle analysis completion"""
        filename = Path(file_path).name
        self.performance_label.setText(f"Last: {filename[:20]}... BPM:{results.get('bpm', 0):.1f}")
    
    def update_status(self):
        """Update status display"""
        stats = self.agent_integration.get_statistics()
        
        if stats:
            self.queue_label.setText(f"Queue: {stats.get('queue_size', 0)}")
            self.cache_label.setText(f"Cache: {stats.get('cached_results', 0)}")
            
            # Calculate average performance
            perf_metrics = stats.get('performance_metrics', {})
            if perf_metrics:
                total_time = sum(m.get('avg_time', 0) for m in perf_metrics.values())
                avg_time = total_time / len(perf_metrics) if perf_metrics else 0
                self.performance_label.setText(f"Avg Time: {avg_time:.2f}s")
    
    def show_statistics(self):
        """Show detailed statistics"""
        stats = self.agent_integration.get_statistics()
        
        # Create dialog to show stats
        from PyQt6.QtWidgets import QMessageBox
        
        msg = QMessageBox()
        msg.setWindowTitle("Agent System Statistics")
        msg.setText(f"""
        Active Agents: {', '.join(stats.get('agents', []))}
        Queue Size: {stats.get('queue_size', 0)}
        Running Tasks: {stats.get('running_tasks', 0)}
        Cached Results: {stats.get('cached_results', 0)}
        Task History: {stats.get('task_history', 0)}
        Worker Threads: {stats.get('worker_threads', 0)}
        """)
        msg.exec()
