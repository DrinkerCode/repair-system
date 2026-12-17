@echo off
chcp 65001 >nul
echo ============================================================
echo 配置Windows防火墙以允许Spark运行
echo ============================================================
echo.
echo 请以管理员身份运行此脚本！
echo.
pause

echo.
echo [步骤1] 允许Java通过防火墙...
netsh advfirewall firewall add rule name="Spark Java" dir=in action=allow program="%JAVA_HOME%\bin\java.exe" enable=yes
if errorlevel 1 (
    echo 错误: 需要管理员权限
    echo 请右键点击此文件，选择"以管理员身份运行"
    pause
    exit /b 1
)
echo ✓ Java防火墙规则已添加

echo.
echo [步骤2] 允许Python通过防火墙...
where python > temp_python_path.txt
set /p PYTHON_PATH=<temp_python_path.txt
del temp_python_path.txt
netsh advfirewall firewall add rule name="Spark Python" dir=in action=allow program="%PYTHON_PATH%" enable=yes
echo ✓ Python防火墙规则已添加

echo.
echo [步骤3] 开放Spark所需端口范围...
netsh advfirewall firewall add rule name="Spark Ports" dir=in action=allow protocol=TCP localport=4040-4050 enable=yes
netsh advfirewall firewall add rule name="Spark Ports" dir=in action=allow protocol=TCP localport=50000-50100 enable=yes
echo ✓ 端口规则已添加

echo.
echo ============================================================
echo 防火墙配置完成！
echo 现在可以运行Spark了
echo ============================================================
pause
