from utils.test_data_auto_completion import TestDataAutoCompletion

# 为单个钻孔自动生成测试数据
auto_completion = TestDataAutoCompletion()
drilling = business_manager.drilling_manager.get_drilling_by_id(1)
auto_completion.auto_complete_drilling_test_data(drilling)

# 批量为项目生成测试数据
stats = auto_completion.batch_auto_complete_project_tests(project_id=1)
print(stats)

# 验证测试数据一致性
validation = auto_completion.validate_test_data_consistency(drilling)
print(validation)