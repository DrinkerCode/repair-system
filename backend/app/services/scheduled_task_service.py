from app.services.statistics_service import StatisticsService
from datetime import datetime, timedelta
import threading
import time

class ScheduledTaskService:
    """Service for running scheduled background tasks"""
    
    @staticmethod
    def calculate_yesterday_stats():
        """Calculate statistics for yesterday"""
        try:
            print('[SCHEDULED TASK] Starting daily statistics calculation...')
            yesterday = (datetime.now() - timedelta(days=1)).date()
            stats = StatisticsService.calculate_daily_stats(yesterday)
            
            if stats:
                print(f'[SCHEDULED TASK] Successfully calculated statistics for {yesterday}')
                return True
            else:
                print(f'[SCHEDULED TASK] Failed to calculate statistics for {yesterday}')
                return False
        except Exception as e:
            print(f'[SCHEDULED TASK ERROR] Failed to calculate daily stats: {str(e)}')
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def start_scheduler():
        """Start the background scheduler thread"""
        def scheduler_loop():
            print('[SCHEDULER] Starting scheduled task service...')
            last_run_date = None
            
            while True:
                try:
                    now = datetime.now()
                    current_date = now.date()
                    current_hour = now.hour
                    current_minute = now.minute
                    
                    # Run at 00:05 AM every day
                    if current_hour == 0 and current_minute == 5 and last_run_date != current_date:
                        print('[SCHEDULER] Running scheduled task: calculate yesterday statistics')
                        ScheduledTaskService.calculate_yesterday_stats()
                        last_run_date = current_date
                    
                    # Sleep for 30 seconds to avoid high CPU usage
                    time.sleep(30)
                    
                except Exception as e:
                    print(f'[SCHEDULER ERROR] {str(e)}')
                    time.sleep(60)  # Wait longer on error
        
        # Start scheduler in a background thread
        scheduler_thread = threading.Thread(target=scheduler_loop, daemon=True)
        scheduler_thread.start()
        print('[SCHEDULER] Scheduled task service started in background thread')
        
        return scheduler_thread
