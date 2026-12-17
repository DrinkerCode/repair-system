# Spark离线分析系统 - 快速启动指南

## 前置要求

1. **Python 3.8+**
2. **Java JDK 8或更高版本**（必需，用于运行Spark）
3. **MySQL数据库**
4. **Node.js 16+**（用于前端）

## 快速开始

### 第一步：安装Java环境

如果尚未安装Java，请下载安装：
- Oracle JDK: https://www.oracle.com/java/technologies/downloads/
- OpenJDK: https://openjdk.org/

安装后验证：
```bash
java -version
```

### 第二步：安装Python依赖

```bash
cd e:\Code\repair\backend
pip install -r requirements.txt
```

### 第三步：测试Spark环境

```bash
cd e:\Code\repair\backend
python scripts/test_spark.py
```

如果看到"所有测试通过"，说明Spark环境配置正确。

### 第四步：创建数据库表

在MySQL中执行：
```sql
-- 连接到你的数据库
mysql -u root -p campus_repair

-- 执行建表脚本
source e:/Code/repair/backend/database/spark_analysis_tables.sql;
```

或者使用MySQL Workbench等工具导入 `backend/database/spark_analysis_tables.sql` 文件。

### 第五步：启动后端服务

```bash
cd e:\Code\repair\backend
python run.py
```

后端将在 http://localhost:5000 启动。

### 第六步：启动前端服务

打开新的终端窗口：

```bash
cd e:\Code\repair\frontend-admin
npm install
npm run dev
```

前端将在 http://localhost:5173 启动。

### 第七步：访问Spark分析页面

1. 浏览器访问 http://localhost:5173
2. 使用管理员账号登录
3. 在左侧菜单：**系统管理** -> **Spark离线分析**
4. 开始使用Spark分析功能！

## 首次使用建议

### 1. 执行第一个ETL任务

- 点击"执行ETL任务"按钮
- 选择最近30天的日期范围
- 点击"确认执行"
- 等待任务完成（根据数据量，可能需要1-5分钟）

### 2. 查看分析结果

- 在"ETL任务管理"标签页查看任务状态
- 在"ETL结果数据"标签页查看详细指标
- 在"分析报告"标签页生成和查看报告

### 3. 生成第一个分析报告

- 切换到"分析报告"标签页
- 点击"生成报告"
- 填写报告信息
- 点击"生成报告"
- 等待完成后点击查看详细分析结果

## 常见问题

### Q1: 提示"Java未找到"
**A**: 请确保已安装JDK并配置了JAVA_HOME环境变量。

Windows配置示例：
```powershell
# 设置环境变量
setx JAVA_HOME "C:\Program Files\Java\jdk1.8.0_xxx"
setx PATH "%PATH%;%JAVA_HOME%\bin"
```

### Q2: PySpark导入错误
**A**: 重新安装PySpark：
```bash
pip uninstall pyspark
pip install pyspark==3.5.0
```

### Q3: 内存不足错误
**A**: 减少Spark内存配置，编辑 `backend/app/services/spark_etl_service.py`：
```python
.config("spark.driver.memory", "1g")  # 从2g改为1g
.config("spark.executor.memory", "1g")
```

### Q4: 任务执行很慢
**A**: 
- 减少日期范围（例如只处理7天数据）
- 确保没有其他程序占用大量资源
- 检查数据库连接是否正常

### Q5: 前端页面空白
**A**: 
- 检查浏览器控制台是否有错误
- 确认后端服务正在运行
- 清除浏览器缓存后刷新

## 性能调优

### 小数据量（< 10万条记录）
使用默认配置即可。

### 中等数据量（10万 - 100万条记录）
调整Spark配置：
```python
.config("spark.driver.memory", "4g")
.config("spark.executor.memory", "4g")
.config("spark.sql.shuffle.partitions", "8")
```

### 大数据量（> 100万条记录）
- 分批处理数据（按月或季度）
- 考虑使用真正的Spark集群
- 增加服务器内存至8GB以上

## 下一步

- 阅读完整文档：`SPARK_ANALYSIS_README.md`
- 查看API接口说明
- 学习如何扩展分析指标
- 集成数据可视化图表

## 技术支持

遇到问题？
1. 查看后端控制台日志
2. 检查浏览器开发者工具的网络请求
3. 参考 `SPARK_ANALYSIS_README.md` 的故障排查章节

---

祝你使用愉快！
