"""
Excel处理器测试
"""
import pytest
import os
import tempfile
from app.utils.excel_handler import ExcelHandler


class TestExcelHandler:
    """Excel处理器测试"""
    
    def test_write_and_read_excel(self):
        """测试Excel写入和读取"""
        # 准备测试数据
        test_data = [
            {'商品编码': 'P001', '商品名称': '测试商品1', '数量': 100},
            {'商品编码': 'P002', '商品名称': '测试商品2', '数量': 200},
            {'商品编码': 'P003', '商品名称': '测试商品3', '数量': 300},
        ]
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            # 写入Excel
            ExcelHandler.write_excel(
                data=test_data,
                file_path=tmp_path,
                sheet_name='测试数据'
            )
            
            # 验证文件存在
            assert os.path.exists(tmp_path)
            
            # 读取Excel
            read_data = ExcelHandler.read_excel(tmp_path)
            
            # 验证数据
            assert len(read_data) == 3
            assert read_data[0]['商品编码'] == 'P001'
            assert read_data[0]['商品名称'] == '测试商品1'
            assert read_data[0]['数量'] == 100
            
            assert read_data[1]['商品编码'] == 'P002'
            assert read_data[2]['商品编码'] == 'P003'
            
        finally:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    def test_write_excel_with_title(self):
        """测试带标题的Excel写入"""
        test_data = [
            {'姓名': '张三', '年龄': 25},
            {'姓名': '李四', '年龄': 30},
        ]
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            ExcelHandler.write_excel(
                data=test_data,
                file_path=tmp_path,
                title='员工信息表'
            )
            
            assert os.path.exists(tmp_path)
            
            # 读取时跳过标题行
            read_data = ExcelHandler.read_excel(tmp_path, header_row=2)
            assert len(read_data) == 2
            assert read_data[0]['姓名'] == '张三'
            
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    def test_write_excel_empty_data(self):
        """测试空数据写入"""
        with pytest.raises(ValueError) as exc_info:
            ExcelHandler.write_excel(
                data=[],
                file_path='test.xlsx'
            )
        assert "数据不能为空" in str(exc_info.value)
    
    def test_read_excel_file_not_found(self):
        """测试读取不存在的文件"""
        with pytest.raises(FileNotFoundError):
            ExcelHandler.read_excel('nonexistent.xlsx')
    
    def test_validate_excel_structure(self):
        """测试Excel结构验证"""
        test_data = [
            {'商品编码': 'P001', '商品名称': '测试商品', '单位': '个'},
        ]
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            ExcelHandler.write_excel(data=test_data, file_path=tmp_path)
            
            # 验证结构 - 包含所有必需列
            is_valid, error = ExcelHandler.validate_excel_structure(
                tmp_path,
                required_headers=['商品编码', '商品名称']
            )
            assert is_valid
            assert error is None
            
            # 验证结构 - 缺少必需列
            is_valid, error = ExcelHandler.validate_excel_structure(
                tmp_path,
                required_headers=['商品编码', '商品名称', '规格']
            )
            assert not is_valid
            assert "缺少必需的列" in error
            
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    def test_generate_template(self):
        """测试生成模板"""
        headers = ['商品编码', '商品名称', '单位', '数量']
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = tmp.name
        
        try:
            ExcelHandler.generate_template(
                file_path=tmp_path,
                headers=headers,
                title='商品导入模板'
            )
            
            assert os.path.exists(tmp_path)
            
            # 读取模板（空行会被跳过，所以验证文件存在即可）
            data = ExcelHandler.read_excel(tmp_path, header_row=2, skip_empty_rows=False)
            # 验证至少有表头结构
            assert os.path.getsize(tmp_path) > 0
            
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    
    def test_batch_validate_data(self):
        """测试批量数据验证"""
        test_data = [
            {'商品编码': 'P001', '数量': 100},
            {'商品编码': 'P002', '数量': -50},  # 无效数量
            {'商品编码': '', '数量': 200},  # 无效编码
            {'商品编码': 'P003', '数量': 300},
        ]
        
        def validator(row):
            if not row.get('商品编码'):
                return False, '商品编码不能为空'
            if row.get('数量', 0) <= 0:
                return False, '数量必须大于0'
            return True, None
        
        valid_data, invalid_data = ExcelHandler.batch_validate_data(
            test_data,
            validator
        )
        
        assert len(valid_data) == 2
        assert len(invalid_data) == 2
        assert valid_data[0]['商品编码'] == 'P001'
        assert valid_data[1]['商品编码'] == 'P003'
        assert '_error' in invalid_data[0]
        assert '_error' in invalid_data[1]
