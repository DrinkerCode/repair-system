# Spark离线数据分析系统

## 功能概述

本系统基于Apache Spark实现了校园维修管理系统的大数据批量处理、ETL（Extract-Transform-Load）和智能分析功能，为管理员提供全面的数据洞察能力。

## 核心功能

### 1. ETL数据处理
- **数据提取（Extract）**：从MySQL数据库提取维修工单、设备资产、库存交易等数据
- **数据转换（Transform）**：使用Spark进行数据清洗、聚合和指标计算
- **数据加载（Load）**：将处理结果存储到数据库供后续分析使用

### 2. 数据分析维度

#### 维修数据分析
- 按状态统计（待处理、已分配、进行中、已完成、已取消）
- 按分类统计（水电、空调、电梯等）
- 按紧急程度统计（低、中、高）
- 平均完成时间计算
- 热门报修位置TOP10

#### 设备资产分析
- 设备状态分布（正常、维修中、故障、报废）
- 设备分类统计
- 保修期预警（90天内到期）
- 高故障率设备识别（维修次数>=5次）

#### 库存管理分析
- 出入库交易统计
- 总入库/出库数量
- 热门备件TOP10

### 3. 分析报告生成
- 支持日报、周报、月报和自定义报告
- 自动生成多维度分析结果
- JSON格式存储，便于前端展示

## 技术架构

### 后端技术栈
- **PySpark 3.5.0**：分布式数据处理引擎
- **Flask**：Web框架
- **SQLAlchemy**：ORM数据库操作
- **Pandas & NumPy**：数据处理辅助库

### 前端技术栈
- **Vue 3**：渐进式JavaScript框架
- **Element Plus**：UI组件库
- **ECharts**（可选）：数据可视化

### 数据存储
- **MySQL**：关系型数据库，存储原始数据和ETL结果
- 新增3张表：
  - `spark_analysis_tasks`：任务记录表
  - `spark_etl_results`：ETL结果表
  - `spark_analysis_reports`：分析报告表

## 部署步骤

### 1. 安装Python依赖

```bash
cd backend
pip install -r requirements.txt
```

注意：PySpark需要Java环境（JDK 8或更高版本）。

### 2. 执行数据库迁移

在MySQL中执行以下SQL脚本：

```bash
mysql -u root -p campus_repair < database/spark_analysis_tables.sql
```

或者手动在数据库中运行 `backend/database/spark_analysis_tables.sql` 文件中的SQL语句。

### 3. 启动后端服务

```bash
cd backend
python run.py
```

后端服务将在 http://localhost:5000 启动。

### 4. 启动前端服务

```bash
cd frontend-admin
npm install
npm run dev
```

前端服务将在 http://localhost:5173 启动。

## 使用说明

### 访问Spark分析页面

1. 使用管理员账号登录系统
2. 在左侧菜单中找到"系统管理" -> "Spark离线分析"
3. 进入Spark分析主页面

### 执行ETL任务

1. 点击"执行ETL任务"按钮
2. 选择日期范围（默认最近30天）
3. 点击"确认执行"
4. 等待任务完成（根据数据量可能需要几分钟）
5. 在任务列表中查看执行状态和结果

### 生成分析报告

1. 切换到"分析报告"标签页
2. 点击"生成报告"按钮
3. 填写报告信息：
   - 报告名称
   - 报告类型（日报/周报/月报/自定义）
   - 日期范围
4. 点击"生成报告"
5. 在报告列表中查看生成的报告
6. 点击"查看"按钮查看详细分析结果

### 查看ETL结果

1. 切换到"ETL结果数据"标签页
2. 可选择按类别筛选（维修/设备/库存）
3. 点击"查询"按钮加载数据
4. 查看各项指标的详细数据

## API接口说明

### 获取任务列表
```
GET /api/v1/admin/spark/tasks
参数：page, per_page, task_type, status
```

### 执行ETL任务
```
POST /api/v1/admin/spark/etl/run
请求体：
{
  "start_date": "2024-01-01",
  "end_date": "2024-01-31"
}
```

### 生成分析报告
```
POST /api/v1/admin/spark/report/generate
请求体：
{
  "report_name": "月度分析报告",
  "report_type": "monthly",
  "start_date": "2024-01-01",
  "end_date": "2024-01-31"
}
```

### 获取报告列表
```
GET /api/v1/admin/spark/reports
参数：page, per_page, report_type
```

### 获取报告详情
```
GET /api/v1/admin/spark/reports/{id}
```

### 获取ETL结果
```
GET /api/v1/admin/spark/etl-results
参数：page, per_page, task_id, metric_category, data_date
```

## 性能优化建议

### 1. Spark配置优化
根据服务器资源调整 `app/services/spark_etl_service.py` 中的配置：

```python
.config("spark.driver.memory", "4g")  # 增加内存
.config("spark.executor.memory", "4g")
.config("spark.sql.shuffle.partitions", "8")  # 增加并行度
```

### 2. 数据分区策略
- 对于大数据量，建议按月份或季度分批处理
- 避免一次性处理超过100万条记录

### 3. 定时任务
建议使用Celery或APScheduler实现定时ETL任务：
- 每日凌晨自动执行前一天的ETL
- 每周日生成周报
- 每月1日生成月报

### 4. 缓存机制
- 对频繁查询的ETL结果使用Redis缓存
- 设置合理的缓存过期时间

## 注意事项

1. **Java环境要求**：PySpark需要安装JDK 8或更高版本
2. **内存需求**：建议服务器至少有4GB可用内存
3. **首次运行**：首次执行ETL可能较慢，因为需要初始化Spark上下文
4. **并发控制**：同一时间只应运行一个ETL任务，避免资源竞争
5. **错误处理**：任务失败时查看任务详情中的错误信息进行排查

## 扩展开发

### 添加新的分析指标

1. 在 `SparkETLService.transform_*_metrics()` 方法中添加新的计算逻辑
2. 在 `load_etl_results()` 方法中保存新指标
3. 前端在相应位置展示新指标

### 集成机器学习

可以扩展Spark服务集成MLlib进行预测分析：
- 维修需求预测
- 设备故障预测
- 库存需求预测

### 数据可视化增强

集成ECharts或其他图表库：
- 趋势折线图
- 分类饼图
- 地域热力图
- 对比柱状图

## 故障排查

### 问题1：PySpark导入失败
**解决方案**：确保已正确安装PySpark和Java环境
```bash
java -version  # 检查Java版本
pip show pyspark  # 检查PySpark安装
```

### 问题2：任务执行超时
**解决方案**：
- 减少日期范围
- 增加Spark内存配置
- 检查数据库连接池配置

### 问题3：内存不足
**解决方案**：
- 减少 `spark.driver.memory` 和 `spark.executor.memory`
- 分批处理数据
- 关闭其他占用内存的应用

## 技术支持

如有问题，请查看：
- 后端日志：`backend/logs/`
- Spark日志：控制台输出
- 数据库错误：MySQL错误日志

---

**版本**：v1.0  
**更新日期**：2026-05-20  
**作者**：校园维修管理系统开发团队
