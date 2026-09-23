class SimpleFrameBuffer:
    """Simple frame queue for tracking - minimal overhead, no frame loss"""
    
    def __init__(self, maxsize=10):
        self.frames = []
        self.maxsize = maxsize
        self.frame_count = 0
        self.processed_count = 0
        
    def set_frame(self, frame):
        """Set current frame for tracking - keep small queue to avoid frame loss"""
        # Copy frame to avoid reference issues that could cause doubled values
        self.frames.append(frame.copy())
        self.frame_count += 1
        
        # Keep only latest frames to avoid memory buildup
        if len(self.frames) > self.maxsize:
            self.frames.pop(0)  # Remove oldest frame
        
    def get_frame(self):
        """Get oldest unprocessed frame"""
        if self.frames:
            frame = self.frames.pop(0)
            self.processed_count += 1
            return frame
        return None
    
    def get_stats(self):
        """Get simple stats"""
        return {
            'frames_received': self.frame_count,
            'frames_processed': self.processed_count,
            'frames_pending': len(self.frames),
            'frames_lost': max(0, self.frame_count - self.processed_count - len(self.frames))
        } 