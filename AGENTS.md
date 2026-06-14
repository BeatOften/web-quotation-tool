# AGENTS.md

## 1. 项目目标

创建一个可运行的 Python Web Demo，用于不同用户登录后查询其专属产品价格、编辑报价明细并导出 XLSX 报价单。管理员还可以维护指定用户的产品价格，并通过上传规定格式的 XLSX 批量更新价格。

本项目优先保证：

- 功能完整且可演示
- 用户之间的价格数据严格隔离
- 所有产品名与用户名必须来自数据库
- Excel 导入、导出结果明确且可验证
- 代码结构清晰，便于后续扩展

## 2. 推荐技术栈

除非仓库已有明确技术栈，否则使用以下方案：

- Python 3.11+
- Flask
- Flask-SQLAlchemy
- Flask-Login
- Flask-WTF / WTForms
- SQLite（Demo 默认数据库）
- Jinja2
- Bootstrap 5
- Select2，用于 Search as You Type 和 Searchable Dropdown
- 原生 JavaScript 或少量 jQuery
- openpyxl，用于 XLSX 导入与导出
- pytest，用于自动化测试

不得使用 CSV 替代 XLSX。不得仅在前端验证产品名或用户名，后端必须再次验证数据库记录。

## 3. 用户角色

系统包含两种角色：

### 普通用户 user

普通用户只能查看和使用自己的产品价格。

功能：

1. 登录、退出。
2. 使用支持即时搜索的下拉列表选择产品。
3. 在报价表格中添加、删除和编辑行。
4. 表格列：
   - `product name`：可编辑，但只能通过数据库产品下拉选项修改。
   - `qty`：可编辑，必须为正整数或项目明确允许的正数。
   - `price`：不可编辑，从当前登录用户的数据库价格自动读取。
5. 不接受数据库中不存在的产品名。
6. 导出 XLSX 格式报价单。
7. 每次导出时随机生成唯一 `Order ID`。

### 管理员 admin

管理员拥有普通用户功能，并额外拥有：

1. 通过 Search as You Type / Searchable Dropdown 搜索数据库中的用户名。
2. 查看指定用户的产品价格列表。
3. 在线编辑指定用户的产品名称和价格，并保存到数据库。
4. 上传规定格式的 XLSX，批量更新指定用户的产品价格。
5. 上传完成后在网页显示处理结果，包括成功、失败、跳过数量及逐行错误。

## 4. 权限与数据隔离

必须在后端执行权限检查。

- 未登录用户不得访问业务页面和 API。
- 普通用户不得访问管理员页面或管理员 API。
- 普通用户不得通过修改 URL、表单、请求参数或 JavaScript 获取其他用户的价格。
- 管理员操作用户价格时，目标用户必须存在于数据库。
- 所有价格查询必须根据当前用户或管理员明确选择的目标用户进行过滤。
- 不得信任浏览器提交的价格。普通用户报价中的价格必须由后端根据 `user_id + product_id` 查询。

## 5. 建议目录结构

```text
project/
├── AGENTS.md
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── instance/
│   └── app.db
├── app/
│   ├── __init__.py
│   ├── models.py
│   ├── auth/
│   │   ├── routes.py
│   │   └── forms.py
│   ├── quote/
│   │   ├── routes.py
│   │   └── services.py
│   ├── admin/
│   │   ├── routes.py
│   │   └── services.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── quote.html
│   │   └── admin_prices.html
│   └── static/
│       ├── css/
│       └── js/
├── scripts/
│   └── seed_demo.py
└── tests/
    ├── test_auth.py
    ├── test_quotes.py
    ├── test_admin.py
    └── test_excel.py
```

可以根据实际情况调整，但认证、报价、管理员和 Excel 处理逻辑应保持模块化。

## 6. 数据模型

至少包含以下模型。

### User

- `id`
- `username`，唯一且非空
- `password_hash`
- `role`，值为 `user` 或 `admin`
- `is_active`
- `created_at`

密码不得明文存储，使用 Werkzeug 密码哈希函数。

### Product

- `id`
- `name`，唯一且非空
- `sku`，建议唯一
- `is_active`
- `created_at`
- `updated_at`

### UserProductPrice

- `id`
- `user_id`，外键
- `product_id`，外键
- `price`，使用 `Numeric/Decimal`，不得使用浮点数存储金额
- `updated_at`

必须对 `(user_id, product_id)` 设置唯一约束。

### 可选 Quote / QuoteItem

如果需要保留导出历史，可增加：

- `Quote`: order_id、user_id、created_at、total
- `QuoteItem`: quote_id、product_id、product_name_snapshot、qty、unit_price、line_total

Demo 可不持久化报价历史，但导出时仍必须由后端重新验证产品和价格。

## 7. 普通用户页面

### 登录页

- 输入用户名和密码。
- 登录失败时显示明确但不过度暴露信息的错误。
- 登录成功后根据角色跳转。
- 提供退出功能。

### 报价页面

页面至少包含：

- 支持输入搜索的产品下拉框。
- “添加产品”按钮。
- 可编辑报价表格。
- “导出 XLSX”按钮。

表格列：

| product name | qty | price | subtotal | action |
|---|---:|---:|---:|---|

其中：

- `product name` 使用 Select2 或等效 searchable dropdown。
- 产品搜索结果只返回当前用户已配置价格且处于有效状态的产品。
- `qty` 默认值为 1。
- `price` 只读。
- `subtotal = qty × price`。
- `action` 至少包含删除。
- 修改产品后必须重新向后端获取价格。
- 不允许通过手工输入或修改 DOM 提交不存在的产品。
- 同一产品是否允许出现多行可自行选择；推荐自动合并数量或拒绝重复并提示。

## 8. Search as You Type API

建议提供以下 JSON API。

### 产品搜索

```http
GET /api/products/search?q=<keyword>
```

普通用户：

- 只搜索当前用户已配置价格的产品。
- 同时匹配 product name 和 sku。
- 返回有限数量，例如 20 条。
- 返回 `id`、`text/name`、`sku` 和格式化价格。

管理员为指定用户搜索产品时，可以使用：

```http
GET /admin/api/users/<user_id>/products/search?q=<keyword>
```

### 用户搜索

```http
GET /admin/api/users/search?q=<keyword>
```

- 仅管理员可访问。
- 只返回有效普通用户，是否包含管理员由产品规则决定，默认不包含。
- 返回数据库中的用户 ID 和用户名。

所有搜索参数必须做长度限制和安全处理。

## 9. 报价单导出

建议接口：

```http
POST /quotes/export
```

请求提交产品 ID 和数量，不提交可信价格。

后端流程：

1. 验证用户已登录。
2. 验证每个 product ID 存在且当前用户拥有对应价格。
3. 验证数量合法。
4. 从数据库重新读取产品名称和单价。
5. 生成唯一随机 Order ID。
6. 创建 XLSX 文件并返回下载。

### Order ID

推荐格式：

```text
ORD-YYYYMMDD-XXXXXXXX
```

其中 `XXXXXXXX` 使用安全随机字符串或 UUID 的一部分。若报价记录持久化，必须检查数据库唯一性。

### 报价单 XLSX 内容

至少包含：

- 标题：Quotation
- Order ID
- Customer/User Name
- Export Date/Time
- 明细表：Product Name、SKU、Qty、Unit Price、Subtotal
- Grand Total

金额使用两位小数格式。文件名示例：

```text
quotation_ORD-20260613-A1B2C3D4.xlsx
```

工作簿应具备基本可读性：加粗表头、合理列宽、冻结表头、金额格式。不要依赖 Excel 公式作为唯一计算来源，后端先计算并写入确定值。

## 10. 管理员价格维护页面

页面流程：

1. 管理员使用 searchable dropdown 搜索并选择用户。
2. 页面加载该用户的价格表。
3. 管理员可新增、删除或编辑产品价格记录。
4. 产品名称必须从数据库产品下拉列表中选择。
5. 价格必须为大于或等于 0 的 Decimal 值，最多保留项目规定的小数位，默认 2 位。
6. 保存后立即更新数据库并显示结果。

建议使用事务处理批量编辑。发生验证错误时，不得静默丢弃数据。

## 11. 管理员 XLSX 导入

### 上传入口

管理员先选择目标用户，再上传 XLSX 文件。

建议接口：

```http
POST /admin/users/<user_id>/prices/import
```

### 规定格式

工作表默认读取第一个 Sheet。第一行必须是表头：

| product_name | price |
|---|---:|

可选支持：

| sku | product_name | price |
|---|---|---:|

匹配规则建议：

1. 若提供 SKU，优先通过 SKU 精确匹配。
2. 否则通过 product_name 精确匹配，忽略首尾空格。
3. 不允许模糊匹配后自动写入，避免更新错误产品。
4. 不存在于 Product 表中的产品不得自动创建，除非后续需求明确允许。
5. XLSX 内重复产品应报错或采用明确的“最后一行覆盖”规则；推荐报错。

### 文件校验

- 只接受 `.xlsx`。
- 限制文件大小，例如 5 MB。
- 校验 MIME 类型仅作为辅助，必须实际尝试使用 openpyxl 解析。
- 必须验证表头。
- 跳过完全空白行。
- price 必须是合法非负数。
- 禁止宏文件和外部链接处理。
- 不执行单元格中的任何代码。

### 数据库更新策略

推荐全文件验证完成后，在单个数据库事务内更新：

- 已有 `(user_id, product_id)`：更新 price。
- 不存在：新增价格记录。
- 任意严重错误时回滚整个文件。

也可以采用逐行部分成功模式，但必须在页面清楚显示每行结果。默认优先使用“全部验证，通过后整体提交”，减少半更新状态。

### 上传结果显示

网页必须显示：

- 文件名
- 目标用户名
- 总行数
- 成功新增数量
- 成功更新数量
- 跳过数量
- 失败数量
- 错误行号和错误原因

不得只显示“上传成功”而缺少详细结果。

## 12. Demo 初始数据

提供 `scripts/seed_demo.py` 或 Flask CLI 命令生成演示数据。

至少创建：

- 管理员：`admin`
- 普通用户：`user1`、`user2`
- 至少 10 个产品
- user1 和 user2 的部分产品价格不同

演示密码只允许写在 README 的 Demo 说明中，不要硬编码在认证逻辑里。首次运行时通过 seed 脚本生成密码哈希。

## 13. 安全要求

- 使用 CSRF 保护所有表单和写操作。
- 使用安全密码哈希。
- Session Cookie 在生产配置中启用 Secure、HttpOnly、SameSite。
- 上传文件不得使用用户原始文件名直接写入服务器路径。
- 限制上传大小。
- 对价格、数量、ID 和分页参数进行后端验证。
- 使用 SQLAlchemy 参数化查询，不拼接 SQL。
- 防止越权访问和 IDOR。
- 模板默认转义，避免 XSS。
- 错误页面不得泄露堆栈、数据库路径或密钥。
- Secret Key 从环境变量读取；Demo 可提供开发默认值，但 README 必须警告生产环境替换。

## 14. 编码规范

- 遵循 PEP 8。
- 使用类型注解处理核心业务函数。
- 金额统一使用 `Decimal`。
- 路由只负责请求与响应，复杂逻辑放入 services。
- 函数保持单一职责。
- 变量和函数使用清晰英文命名。
- 用户可见文本可以使用中文或中英双语，但保持一致。
- 对关键权限、Excel 解析和报价计算添加必要注释。
- 不要留下无意义占位函数或仅返回固定假数据的接口。

## 15. 运行命令

项目应支持类似以下命令：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/seed_demo.py
flask --app app run --debug
```

Windows 激活命令应在 README 中补充。

测试命令：

```bash
pytest -q
```

可选质量检查：

```bash
ruff check .
ruff format --check .
```

## 16. 必须测试的场景

至少覆盖：

1. 正确和错误登录。
2. 未登录访问受保护页面。
3. 普通用户访问管理员页面被拒绝。
4. user1 无法读取 user2 的价格。
5. 搜索产品只返回数据库中且当前用户有价格的产品。
6. 提交不存在的 product ID 被拒绝。
7. 前端篡改 price 不影响导出价格。
8. 数量为 0、负数、文本或超大值时被拒绝。
9. 导出文件可被 openpyxl 正常打开。
10. Order ID 格式正确且在测试范围内无重复。
11. 管理员在线新增和更新价格。
12. 普通用户调用管理员 API 被拒绝。
13. 合法 XLSX 导入成功。
14. 错误表头、非法价格、未知产品、重复产品和损坏文件被正确报告。
15. 导入失败时事务按设计回滚。

## 17. 验收标准

完成任务必须满足：

- 项目可以在本地启动。
- Demo 数据可通过命令初始化。
- 两个不同普通用户登录后看到不同价格。
- 产品和用户均支持输入搜索下拉匹配。
- 无法提交数据库之外的产品名或用户名。
- 普通用户可操作报价表格并导出有效 XLSX。
- 导出的报价单包含随机唯一 Order ID 和正确合计。
- 管理员可在线维护指定用户价格。
- 管理员可上传规定格式 XLSX 更新价格。
- 上传页面展示详细处理结果。
- 后端权限与数据验证完整。
- 自动化测试通过。
- README 包含安装、初始化、运行、测试、Demo 账号和 XLSX 模板说明。

## 18. Agent 工作规则

在修改项目时：

1. 先阅读现有 README、requirements、数据模型和路由，再决定改动。
2. 优先复用现有框架和代码风格，不无故重写整个项目。
3. 新增依赖前确认必要性，并更新 `requirements.txt`。
4. 数据库结构变化时提供迁移或清晰的重新初始化方式。
5. 不得删除已有功能或测试以使新功能通过。
6. 每次修改后运行相关测试；完成前运行完整测试。
7. 对失败项给出真实原因，不得声称未执行的测试已经通过。
8. 最终汇报应包含：
   - 修改文件
   - 已实现功能
   - 数据库变化
   - 运行和测试命令
   - 测试结果
   - 已知限制

## 19. 默认实现决策

需求未明确时采用以下默认值：

- 使用 Flask + SQLite。
- 前端使用 Bootstrap 5 + Select2。
- 金额保留 2 位小数。
- 数量为正整数。
- 不允许普通用户手工输入任意产品名。
- 不允许 XLSX 导入自动创建新产品。
- XLSX 导入采用“全部验证后单事务提交”。
- 产品重复时拒绝并显示错误。
- 报价不默认保存历史，仅导出；若实现成本合理，可持久化。
- 页面以桌面浏览器演示为主，同时保持基本响应式布局。
