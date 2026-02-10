"""
Excel导入导出工具模块
提供Excel文件的读取和写入功能
"""
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter


class ExcelHandler:
    """Excel处理器类"""
    
    @staticmethod
    def read_excel(
        file_path: str,
        sheet_name: Optional[str] = None,
        header_row: int = 1,
        skip_empty_rows: bool = True
    ) -> List[Dict[str, Any]]:
        """
        读取Excel文件并返回数据列表
        
        Args:
            file_path: Excel文件路径
            sheet_name: 工作表名称（None表示使用活动工作表）
            header_row: 表头所在行号（从1开始）
            skip_empty_rows: 是否跳过空行
            
        Returns:
            List[Dict]: 数据列表，每行数据为一个字典
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式错误或表头为空
            
        需求：6.5, 8.5, 9.5
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        try:
            workbook = load_workbook(file_path, read_only=True, data_only=True)
        except Exception as e:
            raise ValueError(f"无法读取Excel文件: {str(e)}")
        
        # 选择工作表
        if sheet_name:
            if sheet_name not in workbook.sheetnames:
                raise ValueError(f"工作表'{sheet_name}'不存在")
            sheet = workbook[sheet_name]
        else:
            sheet = workbook.active
        
        # 读取表头
        headers = []
        for cell in sheet[header_row]:
            if cell.value:
                headers.append(str(cell.value).strip())
            else:
                headers.append(None)
        
        if not any(headers):
            raise ValueError("表头为空")
        
        # 读取数据行
        data = []
        for row_idx, row in enumerate(sheet.iter_rows(min_row=header_row + 1), start=header_row + 1):
            # 检查是否为空行
            if skip_empty_rows and all(cell.value is None or str(cell.value).strip() == '' for cell in row):
                continue
            
            row_data = {}
            has_data = False
            
            for col_idx, cell in enumerate(row):
                if col_idx < len(headers) and headers[col_idx]:
                    value = cell.value
                    
                    # 处理不同类型的值
                    if value is not None:
                        has_data = True
                        # 字符串类型去除首尾空格
                        if isinstance(value, str):
                            value = value.strip()
                        # datetime类型转换为字符串
                        elif isinstance(value, datetime):
                            value = value.strftime('%Y-%m-%d %H:%M:%S')
                    
                    row_data[headers[col_idx]] = value
            
            # 只添加有数据的行
            if has_data:
                row_data['_row_number'] = row_idx  # 记录原始行号，用于错误提示
                data.append(row_data)
        
        workbook.close()
        return data
    
    @staticmethod
    def write_excel(
        data: List[Dict[str, Any]],
        file_path: str,
        sheet_name: str = 'Sheet1',
        headers: Optional[List[str]] = None,
        column_widths: Optional[Dict[str, int]] = None,
        title: Optional[str] = None
    ) -> str:
        """
        将数据写入Excel文件
        
        Args:
            data: 数据列表，每个元素为一个字典
            file_path: 输出文件路径
            sheet_name: 工作表名称
            headers: 表头列表（None表示使用第一条数据的键）
            column_widths: 列宽字典，格式：{'列名': 宽度}
            title: 标题（可选）
            
        Returns:
            str: 生成的文件路径
            
        Raises:
            ValueError: 数据为空或格式错误
            
        需求：6.6, 8.6, 9.6
        """
        if not data:
            raise ValueError("数据不能为空")
        
        # 确定表头
        if headers is None:
            # 使用第一条数据的键作为表头
            headers = list(data[0].keys())
            # 移除内部字段
            headers = [h for h in headers if not h.startswith('_')]
        
        if not headers:
            raise ValueError("表头不能为空")
        
        # 创建工作簿
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = sheet_name
        
        # 设置样式
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        # 写入标题（如果有）
        start_row = 1
        if title:
            sheet.merge_cells(f'A1:{get_column_letter(len(headers))}1')
            title_cell = sheet['A1']
            title_cell.value = title
            title_cell.font = Font(bold=True, size=14)
            title_cell.alignment = Alignment(horizontal="center", vertical="center")
            sheet.row_dimensions[1].height = 25
            start_row = 2
        
        # 写入表头
        for col_idx, header in enumerate(headers, start=1):
            cell = sheet.cell(row=start_row, column=col_idx)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        
        # 设置表头行高
        sheet.row_dimensions[start_row].height = 20
        
        # 写入数据
        for row_idx, row_data in enumerate(data, start=start_row + 1):
            for col_idx, header in enumerate(headers, start=1):
                value = row_data.get(header)
                cell = sheet.cell(row=row_idx, column=col_idx)
                
                # 处理不同类型的值
                if value is not None:
                    if isinstance(value, datetime):
                        cell.value = value.strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        cell.value = value
                else:
                    cell.value = ''
                
                # 设置对齐方式
                cell.alignment = Alignment(horizontal="left", vertical="center")
        
        # 设置列宽
        if column_widths:
            for col_idx, header in enumerate(headers, start=1):
                if header in column_widths:
                    sheet.column_dimensions[get_column_letter(col_idx)].width = column_widths[header]
        else:
            # 自动调整列宽
            for col_idx, header in enumerate(headers, start=1):
                # 计算列的最大宽度
                max_length = len(str(header))
                for row_data in data:
                    value = row_data.get(header)
                    if value is not None:
                        value_length = len(str(value))
                        if value_length > max_length:
                            max_length = value_length
                
                # 设置列宽（最小10，最大50）
                adjusted_width = min(max(max_length + 2, 10), 50)
                sheet.column_dimensions[get_column_letter(col_idx)].width = adjusted_width
        
        # 保存文件
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        workbook.save(file_path)
        workbook.close()
        
        return file_path
    
    @staticmethod
    def validate_excel_structure(
        file_path: str,
        required_headers: List[str],
        sheet_name: Optional[str] = None
    ) -> tuple[bool, Optional[str]]:
        """
        验证Excel文件结构是否符合要求
        
        Args:
            file_path: Excel文件路径
            required_headers: 必需的表头列表
            sheet_name: 工作表名称
            
        Returns:
            tuple: (是否有效, 错误消息)
            
        需求：6.5, 8.5, 9.5
        """
        try:
            data = ExcelHandler.read_excel(file_path, sheet_name, header_row=1)
            
            if not data:
                return False, "Excel文件为空"
            
            # 获取实际的表头
            actual_headers = set(data[0].keys())
            actual_headers.discard('_row_number')  # 移除内部字段
            
            # 检查必需的表头
            missing_headers = set(required_headers) - actual_headers
            if missing_headers:
                return False, f"缺少必需的列: {', '.join(missing_headers)}"
            
            return True, None
            
        except Exception as e:
            return False, f"验证失败: {str(e)}"
    
    @staticmethod
    def generate_template(
        file_path: str,
        headers: List[str],
        sheet_name: str = 'Template',
        title: Optional[str] = None,
        sample_data: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        生成Excel导入模板
        
        Args:
            file_path: 输出文件路径
            headers: 表头列表
            sheet_name: 工作表名称
            title: 标题
            sample_data: 示例数据（可选）
            
        Returns:
            str: 生成的文件路径
        """
        # 如果没有示例数据，创建一个空行
        if not sample_data:
            sample_data = [{header: '' for header in headers}]
        
        return ExcelHandler.write_excel(
            data=sample_data,
            file_path=file_path,
            sheet_name=sheet_name,
            headers=headers,
            title=title
        )
    
    @staticmethod
    def batch_validate_data(
        data: List[Dict[str, Any]],
        validator_func: callable
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        批量验证数据
        
        Args:
            data: 待验证的数据列表
            validator_func: 验证函数，接收单条数据，返回(是否有效, 错误消息)
            
        Returns:
            tuple: (有效数据列表, 无效数据列表)
            
        需求：6.5, 8.5, 9.5
        """
        valid_data = []
        invalid_data = []
        
        for row_data in data:
            try:
                is_valid, error_msg = validator_func(row_data)
                if is_valid:
                    valid_data.append(row_data)
                else:
                    row_data['_error'] = error_msg
                    invalid_data.append(row_data)
            except Exception as e:
                row_data['_error'] = str(e)
                invalid_data.append(row_data)
        
        return valid_data, invalid_data
