# 校园维修管理系统 - 管理端前端

## 项目简介

这是校园维修管理系统的管理端前端项目，基于 Vue 3 + Vite + Element Plus 构建。

## 技术栈

- **Vue 3** - 渐进式 JavaScript 框架
- **Vite** - 下一代前端构建工具
- **Element Plus** - 基于 Vue 3 的组件库
- **Vue Router 4** - 官方路由管理器
- **Pinia** - Vue 状态管理库
- **Axios** - HTTP 客户端
- **ECharts 5** - 数据可视化图表库
- **Day.js** - 日期处理库

## 功能模块

### 1. 仪表盘 (Dashboard)
- 统计数据展示（总工单数、已完成、待处理、工人数）
- 工单趋势图（折线图）
- 类别分布图（饼图）
- 最近工单列表

### 2. 用户管理
- **用户列表** - 系统用户的增删改查
- **学生管理** - 学生档案信息管理
- **工人管理** - 维修工人信息管理

### 3. 报修工单
- **工单列表** - 查看所有报修工单，支持筛选和分配
- **工单详情** - 查看工单详细信息、图片、评价等

### 4. 设备资产管理
- **设备台账** - 设备信息的完整管理，支持二维码显示
- **设备详情** - 查看设备详细信息和维修历史

### 5. 库存管理
- **配件库存** - 配件的增删改查和库存调整
- **库存预警** - 低库存提醒和快速补货
- **库存流水** - 库存交易记录查询

### 6. 系统管理
- **公告管理** - 系统公告的发布和管理
- **系统配置** - 系统参数的配置管理
- **操作日志** - 系统操作记录查询

### 7. 个人中心
- 个人信息修改
- 密码修改

## 项目结构

```
frontend-admin/
├── src/
│   ├── api/                    # API 请求模块
│   │   ├── request.js          # Axios 实例配置
│   │   ├── auth.js             # 认证相关 API
│   │   ├── admin.js            # 管理端 CRUD API
│   │   └── equipment.js        # 设备和库存 API
│   ├── components/             # 组件
│   │   └── Layout/             # 布局组件
│   │       ├── AdminLayout.vue
│   │       ├── Sidebar.vue
│   │       └── Header.vue
│   ├── views/                  # 页面视图
│   │   ├── Login.vue           # 登录页
│   │   ├── Dashboard.vue       # 仪表盘
│   │   ├── User/               # 用户管理
│   │   ├── Request/            # 工单管理
│   │   ├── Equipment/          # 设备管理
│   │   ├── Inventory/          # 库存管理
│   │   ├── System/             # 系统管理
│   │   └── Profile.vue         # 个人中心
│   ├── router/                 # 路由配置
│   │   └── index.js
│   ├── stores/                 # Pinia 状态管理
│   │   └── auth.js
│   ├── App.vue                 # 根组件
│   └── main.js                 # 入口文件
├── index.html
├── package.json
└── vite.config.js
```

## 安装和运行

### 1. 安装依赖

```bash
npm install
```

### 2. 开发环境运行

```bash
npm run dev
```

访问 http://localhost:3002

### 3. 生产环境构建

```bash
npm run build
```

构建产物在 `dist/` 目录

### 4. 预览生产构建

```bash
npm run preview
```

## 默认管理员账号

- 用户名: `admin`
- 密码: `admin123`

## API 接口

后端 API 地址: `http://localhost:5000/api/v1`

所有请求会自动携带 JWT Token（存储在 localStorage 中）

## 主要特性

### 1. JWT 认证
- 自动在请求头中添加 Token
- 401 错误自动跳转到登录页
- 路由守卫保护需要认证的页面

### 2. 响应式布局
- 侧边栏导航菜单
- 顶部用户信息栏
- 主内容区域

### 3. 数据表格
- 搜索和筛选功能
- 分页支持
- 加载状态显示
- 空数据处理

### 4. 表单验证
- Element Plus 表单验证规则
- 实时反馈
- 自定义验证器

### 5. 数据可视化
- ECharts 图表集成
- 响应式图表大小
- 渐变效果

### 6. 二维码显示
- 设备二维码悬停预览
- Base64 编码图片显示

### 7. CSV 导出
- 库存预警清单导出
- UTF-8 BOM 编码支持 Excel 打开

## 注意事项

1. **后端服务**: 确保后端 Flask 服务正在运行
2. **数据库**: 确保 MySQL 数据库已正确配置并导入 schema
3. **CORS**: 后端已配置允许跨域请求
4. **端口**: 前端运行在 3002 端口，避免端口冲突

## 开发规范

- 使用 Composition API (`<script setup>`)
- 组件名使用 PascalCase
- API 函数使用 camelCase 命名
- 统一的错误处理和消息提示
- 中文界面和提示信息

## 浏览器支持

- Chrome (推荐)
- Firefox
- Safari
- Edge

## License

MIT
