# Windows环境下Spark配置指南

## 问题诊断

你遇到的错误 `java.net.SocketTimeoutException: Accept timed out` 是PySpark在Windows上的典型问题。

## 解决方案

### 1. 确认Java安装

```powershell
# 检查Java版本（需要JDK 8或更高）
java -version

# 应该看到类似输出：
# java version "1.8.0_xxx" 或 "11.0.x"
```

如果没有安装Java，请下载：
- Oracle JDK: https://www.oracle.com/java/technologies/downloads/
- AdoptOpenJDK: https://adoptopenjdk.net/

### 2. 设置环境变量

在PowerShell中执行：

```powershell
# 设置JAVA_HOME（根据你的实际安装路径修改）
$env:JAVA_HOME = "C:\Program Files\Java\jdk1.8.0_xxx"

# 添加到PATH
$env:Path += ";$env:JAVA_HOME\bin"

# 永久设置（需要管理员权限）
[Environment]::SetEnvironmentVariable("JAVA_HOME", "C:\Program Files\Java\jdk1.8.0_xxx", "Machine")
```

### 3. 关闭防火墙测试

临时关闭Windows防火墙测试是否是防火墙问题：

```powershell
# 以管理员身份运行PowerShell
netsh advfirewall set allprofiles state off

# 测试Spark后重新开启
netsh advfirewall set allprofiles state on
```

### 4. 允许Java通过防火墙

如果防火墙是问题根源，添加例外规则：

```powershell
# 以管理员身份运行
netsh advfirewall firewall add rule name="Java Spark" dir=in action=allow program="$env:JAVA_HOME\bin\java.exe" enable=yes
```

### 5. 使用已优化的配置

代码已经更新为Windows优化的配置：
- 单核模式 `local[1]` 避免多进程问题
- 增加超时时间到600秒
- 强制使用IPv4
- 降低内存使用

## 测试步骤

### 第一步：简单测试

创建测试文件 `test_simple_spark.py`：

```python
from pyspark.sql import SparkSession
import sys
import os

# 设置环境变量
os.environ['PYSPARK_PYTHON'] = sys.executable
os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable

print("创建Spark会话...")
spark = SparkSession.builder \
    .appName("SimpleTest") \
    .master("local[1]") \
    .config("spark.driver.memory", "512m") \
    .config("spark.executor.memory", "512m") \
    .getOrCreate()

print("Spark会话创建成功！")
print(f"Spark版本: {spark.version}")

# 简单测试
data = [(1, "test"), (2, "data")]
df = spark.createDataFrame(data, ["id", "value"])
df.show()

print("测试成功！")
spark.stop()
```

运行测试：
```powershell
cd e:\Code\repair\backend
python test_simple_spark.py
```

### 第二步：如果仍然失败

尝试以下替代方案：

#### 方案A：增加等待时间

在创建SparkSession前添加：
```python
import time
time.sleep(2)  # 给系统一些准备时间
```

#### 方案B：使用不同的端口

```python
.config("spark.driver.port", "0")  # 自动选择可用端口
.config("spark.blockManager.port", "0")
```

#### 方案C：完全禁用UI和监控

```python
.config("spark.ui.enabled", "false")
.config("spark.ui.showConsoleProgress", "false")
.config("spark.eventLog.enabled", "false")
```

## 常见错误及解决

### 错误1：找不到java命令
```
Solution: 确保JAVA_HOME和Path正确设置
```

### 错误2：内存不足
```
Solution: 减少spark.driver.memory和spark.executor.memory
```

### 错误3：端口被占用
```
Solution: 重启电脑或使用不同端口
```

### 错误4：Python版本不匹配
```
Solution: 确保PYSPARK_PYTHON指向正确的Python可执行文件
```

## 性能优化建议

### 小数据量（< 5万条）
当前配置已足够：
- local[1]
- 1g内存
- 2个partition

### 中等数据量（5万 - 20万条）
```python
.master("local[2]")
.config("spark.driver.memory", "2g")
.config("spark.executor.memory", "2g")
.config("spark.sql.shuffle.partitions", "4")
```

### 大数据量（> 20万条）
考虑：
1. 分批处理（按月或季度）
2. 升级到Linux环境（Spark在Linux上更稳定）
3. 使用真正的Spark集群

## 调试技巧

### 查看详细日志

临时启用DEBUG日志：
```python
spark_context = spark.sparkContext
spark_context.setLogLevel("DEBUG")
```

### 检查Spark配置

```python
# 查看所有配置
for key in spark.conf.getAll():
    print(f"{key}: {spark.conf.get(key)}")
```

### 监控资源使用

打开任务管理器，观察：
- Java进程内存使用
- Python进程数量
- CPU使用率

## 如果所有方法都失败

### 最后的手段

1. **使用WSL2（Windows Subsystem for Linux）**
   ```powershell
   # 安装WSL2
   wsl --install
   
   # 在WSL2中安装Spark
   ```

2. **使用Docker**
   ```powershell
   docker run -it jupyter/pyspark-notebook
   ```

3. **切换到Linux虚拟机**
   - VirtualBox + Ubuntu
   - 在Linux中运行Spark会更稳定

## 验证清单

- [ ] Java已安装且版本 >= 8
- [ ] JAVA_HOME环境变量已设置
- [ ] Java命令可在命令行运行
- [ ] 防火墙已配置或临时关闭
- [ ] Python虚拟环境已激活
- [ ] PySpark已正确安装
- [ ] 简单测试脚本可以运行

## 联系支持

如果以上方法都无法解决，请提供：
1. Java版本：`java -version`
2. Python版本：`python --version`
3. PySpark版本：`pip show pyspark`
4. 完整错误日志
5. 操作系统版本

---

**提示**：Spark在Windows上确实会有一些兼容性问题，这是已知现象。如果生产环境使用，强烈建议部署在Linux服务器上。
