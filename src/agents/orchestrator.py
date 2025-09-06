"""
Agent Orchestrator - Coordinates all agents for optimal performance
Manages agent lifecycle, task distribution, and resource optimization
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import threading
from queue import Queue, PriorityQueue, Empty
import json

from .audio_analysis_agent import AudioAnalysisAgent
from .ui_enhancement_agent import UIEnhancementAgent
from .database_optimization_agent import DatabaseOptimizationAgent

logger = logging.getLogger(__name__)


class TaskPriority(Enum):
    """Task priority levels"""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4
    BACKGROUND = 5


@dataclass
class Task:
    """Task for agent execution"""
    id: str
    agent_type: str
    action: str
    params: Dict[str, Any]
    priority: TaskPriority
    callback: Optional[Callable] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now()
    
    def __lt__(self, other):
        """For priority queue comparison"""
        return self.priority.value < other.priority.value


class AgentOrchestrator:
    """
    Master orchestrator for all agents
    Coordinates tasks, manages resources, and optimizes performance
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.agents = {}
        self.task_queue = PriorityQueue()
        self.results_cache = {}
        self.running_tasks = {}
        self.task_history = []
        self.performance_metrics = {}
        self._running = False
        self._worker_threads = []
        self._monitor_task = None
        self._initialize_agents()
        
    def _initialize_agents(self):
        """Initialize all agent instances"""
        # Audio Analysis Agent
        self.agents['audio'] = AudioAnalysisAgent(
            max_workers=self.config.get('audio_workers', 4)
        )
        
        # UI Enhancement Agent
        self.agents['ui'] = UIEnhancementAgent()
        
        # Database Optimization Agent
        if 'db_path' in self.config:
            self.agents['database'] = DatabaseOptimizationAgent(
                db_path=self.config['db_path'],
                cache_size=self.config.get('db_cache_size', 1000)
            )
        
        logger.info(f"Initialized {len(self.agents)} agents")
    
    async def start(self):
        """Start the orchestrator"""
        self._running = True
        
        # Start worker threads
        num_workers = self.config.get('orchestrator_workers', 3)
        for i in range(num_workers):
            worker = threading.Thread(
                target=self._worker_loop,
                args=(i,),
                daemon=True
            )
            worker.start()
            self._worker_threads.append(worker)
        
        # Start monitoring
        self._monitor_task = asyncio.create_task(self._monitor_performance())
        
        logger.info("Agent Orchestrator started")
    
    def stop(self):
        """Stop the orchestrator"""
        self._running = False
        
        # Cancel monitoring task properly
        try:
            if self._monitor_task and not self._monitor_task.done():
                try:
                    self._monitor_task.cancel()
                except Exception:
                    pass
                # Try to handle cancellation if loop is running
                try:
                    import asyncio
                    try:
                        loop = asyncio.get_running_loop()
                        loop.create_task(self._cancel_monitor_task())
                    except RuntimeError:
                        # No running loop; best effort cancel already done
                        pass
                except Exception:
                    pass
        except Exception as e:
            logger.debug(f"Monitor task cancellation (ignored): {e}")
        
        # Wait for workers to finish
        for worker in self._worker_threads:
            worker.join(timeout=5)
        
        # Cleanup agents
        for agent in self.agents.values():
            if hasattr(agent, 'cleanup'):
                agent.cleanup()
        
        logger.info("Agent Orchestrator stopped")
    
    async def _cancel_monitor_task(self):
        """Helper to properly cancel monitor task"""
        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
    
    def _worker_loop(self, worker_id: int):
        """Worker loop for processing tasks"""
        logger.debug(f"Worker {worker_id} started")
        
        while self._running:
            try:
                task = self.task_queue.get(timeout=1)
                self._execute_task(task)
                
            except Empty:
                continue  # Normal timeout, just continue  
            except Exception as e:
                if self._running:
                    logger.error(f"Worker {worker_id} error: {e}")
        
        logger.debug(f"Worker {worker_id} stopped")
    
    def _execute_task(self, task: Task):
        """Execute a single task"""
        start_time = datetime.now()
        
        try:
            # Mark task as running
            self.running_tasks[task.id] = task
            
            # Get appropriate agent
            agent = self.agents.get(task.agent_type)
            if not agent:
                raise ValueError(f"Unknown agent type: {task.agent_type}")
            
            # Execute action
            if hasattr(agent, task.action):
                method = getattr(agent, task.action)
                
                # Handle async methods
                if asyncio.iscoroutinefunction(method):
                    result = asyncio.run(method(**task.params))
                else:
                    result = method(**task.params)
                
                # Cache result
                self.results_cache[task.id] = result
                
                # Execute callback if provided
                if task.callback:
                    task.callback(result)
                
                # Record performance
                execution_time = (datetime.now() - start_time).total_seconds()
                self._record_performance(task, execution_time, True)
                
            else:
                raise AttributeError(f"Agent {task.agent_type} has no method {task.action}")
            
        except Exception as e:
            logger.error(f"Task {task.id} failed: {e}")
            execution_time = (datetime.now() - start_time).total_seconds()
            self._record_performance(task, execution_time, False)
            
            if task.callback:
                task.callback(None, error=str(e))
        
        finally:
            # Remove from running tasks
            self.running_tasks.pop(task.id, None)
            
            # Add to history
            self.task_history.append(task)
            if len(self.task_history) > 1000:
                self.task_history = self.task_history[-1000:]
    
    def submit_task(self, task: Task) -> str:
        """Submit a task for execution"""
        self.task_queue.put(task)
        logger.debug(f"Task {task.id} submitted with priority {task.priority.name}")
        return task.id
    
    def submit_audio_analysis(self, file_path: str, callback: Optional[Callable] = None,
                            priority: TaskPriority = TaskPriority.NORMAL) -> str:
        """Submit audio analysis task"""
        task = Task(
            id=f"audio_{datetime.now().timestamp()}",
            agent_type='audio',
            action='analyze_file',
            params={'file_path': file_path},
            priority=priority,
            callback=callback
        )
        return self.submit_task(task)
    
    def submit_ui_animation(self, widget: Any, animation_type: str,
                           params: Dict[str, Any],
                           priority: TaskPriority = TaskPriority.HIGH) -> str:
        """Submit UI animation task"""
        task = Task(
            id=f"ui_{datetime.now().timestamp()}",
            agent_type='ui',
            action=f'animate_{animation_type}',
            params={'widget': widget, **params},
            priority=priority
        )
        return self.submit_task(task)
    
    def submit_db_optimization(self, query: str, params: tuple = (),
                              callback: Optional[Callable] = None,
                              priority: TaskPriority = TaskPriority.NORMAL) -> str:
        """Submit database optimization task"""
        task = Task(
            id=f"db_{datetime.now().timestamp()}",
            agent_type='database',
            action='optimize_query',
            params={'query': query, 'params': params},
            priority=priority,
            callback=callback
        )
        return self.submit_task(task)
    
    def batch_audio_analysis(self, file_paths: List[str],
                            callback: Optional[Callable] = None,
                            priority: TaskPriority = TaskPriority.LOW) -> str:
        """Submit batch audio analysis"""
        task = Task(
            id=f"batch_audio_{datetime.now().timestamp()}",
            agent_type='audio',
            action='batch_analyze',
            params={'file_paths': file_paths},
            priority=priority,
            callback=callback
        )
        return self.submit_task(task)
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """Get status of a task"""
        if task_id in self.running_tasks:
            return {'status': 'running', 'task': self.running_tasks[task_id]}
        elif task_id in self.results_cache:
            return {'status': 'completed', 'result': self.results_cache[task_id]}
        else:
            # Check history
            for task in self.task_history:
                if task.id == task_id:
                    return {'status': 'completed', 'task': task}
            return {'status': 'unknown'}
    
    def get_result(self, task_id: str, timeout: float = None) -> Any:
        """Get result of a task, optionally waiting"""
        if timeout:
            start = datetime.now()
            while (datetime.now() - start).total_seconds() < timeout:
                if task_id in self.results_cache:
                    return self.results_cache[task_id]
                asyncio.sleep(0.1)
        
        return self.results_cache.get(task_id)
    
    def _record_performance(self, task: Task, execution_time: float, success: bool):
        """Record task performance metrics"""
        key = f"{task.agent_type}_{task.action}"
        
        if key not in self.performance_metrics:
            self.performance_metrics[key] = {
                'total_executions': 0,
                'successful': 0,
                'failed': 0,
                'total_time': 0,
                'avg_time': 0
            }
        
        metrics = self.performance_metrics[key]
        metrics['total_executions'] += 1
        metrics['total_time'] += execution_time
        
        if success:
            metrics['successful'] += 1
        else:
            metrics['failed'] += 1
        
        metrics['avg_time'] = metrics['total_time'] / metrics['total_executions']
    
    async def _monitor_performance(self):
        """Monitor and log performance metrics"""
        try:
            while self._running:
                await asyncio.sleep(60)  # Log every minute
                
                if not self._running:
                    break
                    
                # Log current status
                logger.info(f"Orchestrator Status: "
                           f"Queue size: {self.task_queue.qsize()}, "
                           f"Running tasks: {len(self.running_tasks)}, "
                           f"Cached results: {len(self.results_cache)}")
                
                # Log performance metrics
                for key, metrics in self.performance_metrics.items():
                    if metrics['total_executions'] > 0:
                        logger.info(f"Performance - {key}: "
                                   f"Total: {metrics['total_executions']}, "
                                   f"Success: {metrics['successful']}, "
                                   f"Avg time: {metrics['avg_time']:.3f}s")
        except asyncio.CancelledError:
            logger.debug("Performance monitor cancelled")
            raise
        except Exception as e:
            logger.error(f"Performance monitor error: {e}")
    
    def optimize_resources(self):
        """Optimize resource usage across agents"""
        # Clear old cache entries
        cache_limit = 100
        if len(self.results_cache) > cache_limit:
            # Keep only recent results
            sorted_ids = sorted(self.results_cache.keys())
            for task_id in sorted_ids[:-cache_limit]:
                del self.results_cache[task_id]
        
        # Optimize database if available
        if 'database' in self.agents:
            self.submit_task(Task(
                id=f"optimize_{datetime.now().timestamp()}",
                agent_type='database',
                action='optimize_schema',
                params={},
                priority=TaskPriority.BACKGROUND
            ))
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get orchestrator statistics"""
        return {
            'agents': list(self.agents.keys()),
            'queue_size': self.task_queue.qsize(),
            'running_tasks': len(self.running_tasks),
            'cached_results': len(self.results_cache),
            'task_history': len(self.task_history),
            'performance_metrics': self.performance_metrics,
            'worker_threads': len(self._worker_threads)
        }
    
    def export_report(self, output_path: str):
        """Export detailed performance report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'statistics': self.get_statistics(),
            'task_history': [
                {
                    'id': task.id,
                    'agent': task.agent_type,
                    'action': task.action,
                    'priority': task.priority.name,
                    'timestamp': task.timestamp.isoformat()
                }
                for task in self.task_history[-100:]  # Last 100 tasks
            ]
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Orchestrator report exported to {output_path}")
