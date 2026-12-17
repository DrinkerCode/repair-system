"""
Chat Session State Manager
Manages multi-turn conversation state for task completion
"""

class ConversationState:
    """Stores the state of an ongoing conversation task"""
    
    def __init__(self, task_type, user_id):
        self.task_type = task_type  # 'create_request', 'cancel_request', etc.
        self.user_id = user_id
        self.collected_data = {}  # Stores collected information
        self.current_step = 0  # Current step in the workflow
        self.is_active = True
    
    def to_dict(self):
        return {
            'task_type': self.task_type,
            'user_id': self.user_id,
            'collected_data': self.collected_data,
            'current_step': self.current_step,
            'is_active': self.is_active
        }


class StateManager:
    """Manages conversation states for all users"""
    
    def __init__(self):
        self.states = {}  # session_id -> ConversationState
    
    def get_state(self, session_id):
        """Get conversation state for a session"""
        return self.states.get(session_id)
    
    def create_state(self, session_id, task_type, user_id):
        """Create a new conversation state"""
        self.states[session_id] = ConversationState(task_type, user_id)
        return self.states[session_id]
    
    def update_state(self, session_id, key, value):
        """Update collected data in conversation state"""
        if session_id in self.states:
            self.states[session_id].collected_data[key] = value
    
    def next_step(self, session_id):
        """Move to next step in workflow"""
        if session_id in self.states:
            self.states[session_id].current_step += 1
    
    def clear_state(self, session_id):
        """Clear conversation state (task completed or cancelled)"""
        if session_id in self.states:
            del self.states[session_id]
    
    def is_task_active(self, session_id):
        """Check if there's an active task for this session"""
        state = self.states.get(session_id)
        return state is not None and state.is_active


# Global state manager instance
state_manager = StateManager()
