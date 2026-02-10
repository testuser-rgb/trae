"""
日志服务
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from sqlalchemy import and_
from app import db
from app.models.operation_log import OperationLog


class LogService:
    """日志服务类"""
    
    @staticmethod
    def log_operation(
        user_id: int,
        operation_type: str,
        target_type: str,
        target_id: int,
        operation_content: Optional[Dict] = None,
        ip_address: Optional[str] = None
    ) -> Optional[OperationLog]:
        """
        记录操作日志
        
        Args:
            user_id: 操作用户ID
            operation_type: 操作类型（CREATE, UPDATE, DELETE, APPROVE）
            target_type: 操作对象类型（PRODUCT, INBOUND_ORDER等）
            target_id: 操作对象ID
            operation_content: 操作内容详情
            ip_address: IP地址
            
        Returns:
            OperationLog: 创建的日志对象，失败时返回None
            
        Note:
            日志记录失败不会抛出异常，确保不影响业务操作
        """
        try:
            log = OperationLog(
                user_id=user_id,
                operation_time=datetime.utcnow(),
                operation_type=operation_type,
                target_type=target_type,
                target_id=target_id,
                operation_content=operation_content,
                ip_address=ip_address
            )
            
            db.session.add(log)
            db.session.commit()
            
            return log
            
        except Exception as e:
            # 日志记录失败不影响业务操作，只记录错误
            db.session.rollback()
            print(f"Failed to log operation: {str(e)}")
            return None
    
    @staticmethod
    def query_logs(filters: Optional[Dict] = None) -> List[OperationLog]:
        """
        查询操作日志
        
        Args:
            filters: 查询过滤条件，支持以下字段：
                - user_id: 用户ID
                - operation_type: 操作类型
                - target_type: 操作对象类型
                - target_id: 操作对象ID
                - start_time: 开始时间
                - end_time: 结束时间
                - ip_address: IP地址
                
        Returns:
            List[OperationLog]: 日志列表
        """
        query = OperationLog.query
        
        if filters:
            # 按用户ID筛选
            if 'user_id' in filters and filters['user_id'] is not None:
                query = query.filter(OperationLog.user_id == filters['user_id'])
            
            # 按操作类型筛选
            if 'operation_type' in filters and filters['operation_type']:
                query = query.filter(OperationLog.operation_type == filters['operation_type'])
            
            # 按操作对象类型筛选
            if 'target_type' in filters and filters['target_type']:
                query = query.filter(OperationLog.target_type == filters['target_type'])
            
            # 按操作对象ID筛选
            if 'target_id' in filters and filters['target_id'] is not None:
                query = query.filter(OperationLog.target_id == filters['target_id'])
            
            # 按时间范围筛选
            if 'start_time' in filters and filters['start_time']:
                query = query.filter(OperationLog.operation_time >= filters['start_time'])
            
            if 'end_time' in filters and filters['end_time']:
                query = query.filter(OperationLog.operation_time <= filters['end_time'])
            
            # 按IP地址筛选
            if 'ip_address' in filters and filters['ip_address']:
                query = query.filter(OperationLog.ip_address == filters['ip_address'])
        
        # 按时间倒序排列
        query = query.order_by(OperationLog.operation_time.desc())
        
        return query.all()
    
    @staticmethod
    def archive_old_logs(days: int) -> int:
        """
        归档旧日志
        
        Args:
            days: 保留天数，超过此天数的日志将被删除
            
        Returns:
            int: 删除的日志数量
        """
        if days <= 0:
            raise ValueError("Days must be greater than 0")
        
        # 计算截止日期
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # 查询需要删除的日志
        old_logs = OperationLog.query.filter(
            OperationLog.operation_time < cutoff_date
        ).all()
        
        count = len(old_logs)
        
        # 删除旧日志
        for log in old_logs:
            db.session.delete(log)
        
        db.session.commit()
        
        return count
