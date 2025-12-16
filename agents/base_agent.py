from abc import ABC, abstractmethod
import time
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all agents in LexiBot"""
    
    def __init__(self, name, temperature=0.7):
        self.name = name
        self.temperature = temperature
        self.execution_history = []
        logger.info(f"Initialized {self.name} with temperature={self.temperature}")
    
    @abstractmethod
    def execute(self, input_data):
        """
        Main execution method - must be implemented by child agents
        
        Args:
            input_data (dict): Input data for the agent
            
        Returns:
            dict: Output data from the agent
        """
        pass
    
    def log_execution(self, input_data, output_data, execution_time, status='SUCCESS', error=None):
        """Log agent execution details"""
        log_entry = {
            'timestamp': time.time(),
            'input': input_data,
            'output': output_data,
            'execution_time': execution_time,
            'status': status,
            'error': error
        }
        self.execution_history.append(log_entry)
        
        if status == 'SUCCESS':
            logger.info(f"{self.name} executed successfully in {execution_time:.2f}s")
        else:
            logger.error(f"{self.name} failed: {error}")
    
    def get_execution_stats(self):
        """Get execution statistics for this agent"""
        if not self.execution_history:
            return {
                'total_executions': 0,
                'avg_execution_time': 0,
                'success_rate': 0
            }
        
        execution_times = [log['execution_time'] for log in self.execution_history]
        successes = sum(1 for log in self.execution_history if log['status'] == 'SUCCESS')
        
        return {
            'total_executions': len(self.execution_history),
            'avg_execution_time': sum(execution_times) / len(execution_times),
            'min_execution_time': min(execution_times),
            'max_execution_time': max(execution_times),
            'success_rate': (successes / len(self.execution_history)) * 100
        }
    
    def clear_history(self):
        """Clear execution history"""
        self.execution_history = []
        logger.info(f"{self.name} history cleared")
