from app.extensions import db
from app.models.repair import RepairRequest, WorkOrder, RepairCategory
from app.models.support import StatisticsDaily
from datetime import datetime, timedelta, date
import json

class StatisticsService:
    """Service for calculating and managing daily statistics"""
    
    @staticmethod
    def calculate_daily_stats(stat_date=None):
        """
        Calculate statistics for a specific date or yesterday if not provided
        
        Args:
            stat_date: Date object, defaults to yesterday
        
        Returns:
            StatisticsDaily object or None
        """
        if stat_date is None:
            stat_date = (datetime.now() - timedelta(days=1)).date()
        
        # Check if statistics already exist for this date
        existing = StatisticsDaily.query.filter_by(stat_date=stat_date).first()
        if existing:
            print(f'[STATS] Statistics already exist for {stat_date}')
            return existing
        
        try:
            # Calculate start and end of the day
            day_start = datetime.combine(stat_date, datetime.min.time())
            day_end = datetime.combine(stat_date, datetime.max.time())
            
            # Total requests created on this day
            total_requests = RepairRequest.query.filter(
                RepairRequest.created_at >= day_start,
                RepairRequest.created_at <= day_end
            ).count()
            
            # Completed requests on this day
            completed_requests = RepairRequest.query.filter(
                RepairRequest.status == 'completed',
                RepairRequest.completed_at >= day_start,
                RepairRequest.completed_at <= day_end
            ).count()
            
            # Average response time (hours from creation to first status change)
            avg_response_hours = StatisticsService._calculate_avg_response_time(day_start, day_end)
            
            # Average completion time (hours from creation to completion)
            avg_completion_hours = StatisticsService._calculate_avg_completion_time(day_start, day_end)
            
            # Category distribution
            category_distribution = StatisticsService._calculate_category_distribution(day_start, day_end)
            
            # Create or update statistics record
            stats = StatisticsDaily(
                stat_date=stat_date,
                total_requests=total_requests,
                completed_requests=completed_requests,
                avg_response_hours=avg_response_hours,
                avg_completion_hours=avg_completion_hours,
                category_distribution=json.dumps(category_distribution)
            )
            
            db.session.add(stats)
            db.session.commit()
            
            print(f'[STATS] Calculated statistics for {stat_date}:')
            print(f'  Total requests: {total_requests}')
            print(f'  Completed requests: {completed_requests}')
            print(f'  Avg response hours: {avg_response_hours}')
            print(f'  Avg completion hours: {avg_completion_hours}')
            print(f'  Category distribution: {category_distribution}')
            
            return stats
            
        except Exception as e:
            db.session.rollback()
            print(f'[ERROR] Failed to calculate statistics for {stat_date}: {str(e)}')
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def calculate_range_stats(start_date, end_date):
        """
        Calculate statistics for a date range
        
        Args:
            start_date: Start date object
            end_date: End date object
        
        Returns:
            List of StatisticsDaily objects
        """
        stats_list = []
        current_date = start_date
        
        while current_date <= end_date:
            stats = StatisticsService.calculate_daily_stats(current_date)
            if stats:
                stats_list.append(stats)
            current_date += timedelta(days=1)
        
        return stats_list
    
    @staticmethod
    def _calculate_avg_response_time(day_start, day_end):
        """Calculate average response time for requests created in the date range"""
        try:
            # Get requests created in the date range that have work orders
            requests = RepairRequest.query.filter(
                RepairRequest.created_at >= day_start,
                RepairRequest.created_at <= day_end
            ).all()
            
            if not requests:
                return None
            
            response_times = []
            for req in requests:
                # Find the first work order for this request
                work_order = WorkOrder.query.filter_by(
                    request_id=req.id
                ).order_by(WorkOrder.created_at).first()
                
                if work_order and work_order.created_at:
                    # Calculate hours between request creation and work order creation
                    time_diff = work_order.created_at - req.created_at
                    hours = time_diff.total_seconds() / 3600
                    response_times.append(hours)
            
            if response_times:
                return round(sum(response_times) / len(response_times), 2)
            return None
            
        except Exception as e:
            print(f'[ERROR] Calculate response time failed: {str(e)}')
            return None
    
    @staticmethod
    def _calculate_avg_completion_time(day_start, day_end):
        """Calculate average completion time for requests completed in the date range"""
        try:
            # Get requests completed in the date range
            requests = RepairRequest.query.filter(
                RepairRequest.status == 'completed',
                RepairRequest.completed_at >= day_start,
                RepairRequest.completed_at <= day_end
            ).all()
            
            if not requests:
                return None
            
            completion_times = []
            for req in requests:
                if req.completed_at:
                    # Calculate hours between request creation and completion
                    time_diff = req.completed_at - req.created_at
                    hours = time_diff.total_seconds() / 3600
                    completion_times.append(hours)
            
            if completion_times:
                return round(sum(completion_times) / len(completion_times), 2)
            return None
            
        except Exception as e:
            print(f'[ERROR] Calculate completion time failed: {str(e)}')
            return None
    
    @staticmethod
    def _calculate_category_distribution(day_start, day_end):
        """Calculate category distribution for requests in the date range"""
        try:
            # Get all requests in the date range
            requests = RepairRequest.query.filter(
                RepairRequest.created_at >= day_start,
                RepairRequest.created_at <= day_end
            ).all()
            
            if not requests:
                return {}
            
            # Count by category
            category_count = {}
            for req in requests:
                if req.category_id:
                    category = RepairCategory.query.get(req.category_id)
                    if category:
                        cat_name = category.category_name
                        category_count[cat_name] = category_count.get(cat_name, 0) + 1
                else:
                    category_count['未分类'] = category_count.get('未分类', 0) + 1
            
            return category_count
            
        except Exception as e:
            print(f'[ERROR] Calculate category distribution failed: {str(e)}')
            return {}
    
    @staticmethod
    def get_summary_stats(days=7):
        """
        Get summary statistics for the last N days
        
        Args:
            days: Number of days to look back
        
        Returns:
            Dictionary with summary statistics
        """
        end_date = (datetime.now() - timedelta(days=1)).date()
        start_date = end_date - timedelta(days=days-1)
        
        stats = StatisticsDaily.query.filter(
            StatisticsDaily.stat_date >= start_date,
            StatisticsDaily.stat_date <= end_date
        ).order_by(StatisticsDaily.stat_date).all()
        
        if not stats:
            return {
                'total_requests': 0,
                'completed_requests': 0,
                'avg_response_hours': None,
                'avg_completion_hours': None,
                'completion_rate': 0,
                'daily_data': []
            }
        
        # Calculate totals
        total_requests = sum(s.total_requests for s in stats)
        completed_requests = sum(s.completed_requests for s in stats)
        
        # Calculate averages
        response_hours = [s.avg_response_hours for s in stats if s.avg_response_hours is not None]
        completion_hours = [s.avg_completion_hours for s in stats if s.avg_completion_hours is not None]
        
        avg_response = round(sum(response_hours) / len(response_hours), 2) if response_hours else None
        avg_completion = round(sum(completion_hours) / len(completion_hours), 2) if completion_hours else None
        
        # Calculate completion rate
        completion_rate = round((completed_requests / total_requests * 100), 2) if total_requests > 0 else 0
        
        # Prepare daily data
        daily_data = [s.to_dict() for s in stats]
        
        return {
            'total_requests': total_requests,
            'completed_requests': completed_requests,
            'avg_response_hours': avg_response,
            'avg_completion_hours': avg_completion,
            'completion_rate': completion_rate,
            'daily_data': daily_data
        }
