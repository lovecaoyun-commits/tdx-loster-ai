# 贡献指南

感谢你对 通达信 - LOSter AI 联动服务 的关注！本文档将指导你如何为项目做出贡献。

## 目录

- [行为准则](#行为准则)
- [开发环境设置](#开发环境设置)
- [开发流程](#开发流程)
- [代码规范](#代码规范)
- [提交指南](#提交指南)
- [测试](#测试)

## 行为准则

请尊重所有贡献者，保持友好和专业的沟通氛围。

## 开发环境设置

### 1. Fork 项目

在 GitHub 上点击 Fork 按钮创建你的副本。

### 2. 克隆仓库

```bash
git clone https://github.com/YOUR_USERNAME/tdx-loster-ai.git
cd tdx-loster-ai
```

### 3. 创建虚拟环境

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 4. 安装依赖

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # 开发依赖
```

### 5. 配置通达信路径

编辑 `config.yaml`，确保通达信路径正确。

## 开发流程

### 1. 创建分支

```bash
git checkout -b feature/your-feature-name
```

分支命名规范：
- `feature/xxx`: 新功能
- `bugfix/xxx`: 修复 bug
- `docs/xxx`: 文档更新
- `refactor/xxx`: 代码重构
- `test/xxx`: 测试相关

### 2. 进行修改

按照代码规范编写代码，并添加必要的测试。

### 3. 运行测试

```bash
pytest tests/ -v
```

确保所有测试通过。

### 4. 提交更改

```bash
git add .
git commit -m "feat: add your feature description"
```

### 5. 推送到远程

```bash
git push origin feature/your-feature-name
```

### 6. 创建 Pull Request

在 GitHub 上创建 PR，描述你的更改。

## 代码规范

### Python 代码

遵循 PEP 8 规范：

```python
# 好的命名
def get_stock_price(stock_code: str) -> float:
    """获取股票价格"""
    pass

# 类型注解
class TdxConnector:
    def __init__(self, config: dict = None):
        pass
```

### JavaScript 代码

遵循 Airbnb JavaScript 规范：

```javascript
// 使用 const 和 let
const CONFIG = {
    apiHost: 'localhost'
};

// 异步函数
async function fetchData() {
    try {
        const response = await fetch(url);
        return await response.json();
    } catch (error) {
        console.error(error);
    }
}
```

### 文档规范

- 所有公共函数必须有 docstring
- 使用中文文档（代码注释可用英文）
- 示例代码必须可运行

## 提交指南

我们遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

### 提交类型

- `feat`: 新功能
- `fix`: 修复 bug
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 代码重构
- `test`: 添加或修改测试
- `chore`: 构建过程或辅助工具变动

### 提交格式

```
<type>(<scope>): <subject>

<body>

<footer>
```

### 示例

```
feat(connector): 添加分红数据获取功能

- 实现 get_divid_factors 方法
- 添加复权因子计算
- 更新相关文档

Closes #123
```

## 测试

### 单元测试

```bash
pytest tests/unit -v
```

### 集成测试

```bash
pytest tests/integration -v
```

### 代码覆盖率

```bash
pytest --cov=src tests/
```

目标覆盖率：80%+

## 代码审查

所有 PR 都需要经过代码审查：

1. 至少需要 1 个维护者批准
2. CI 测试必须通过
3. 代码覆盖率不下降
4. 文档已更新

## 发布流程

### 版本号规范

遵循 Semantic Versioning (语义化版本)：

- `MAJOR.MINOR.PATCH` (主版本号。次版本号。修订号)
- 重大变更：MAJOR (不兼容的 API 修改)
- 新功能：MINOR (向后兼容的功能增加)
- Bug 修复：PATCH (向后兼容的问题修复)

### 发布步骤

1. 更新版本号 (`__init__.py`, `package.json`)
2. 更新 `RELEASE.md`
3. 创建 Git 标签
4. 推送到 GitHub
5. 创建 GitHub Release

## 问题反馈

### 提交 Issue

请在 GitHub Issues 中创建 Issue：

- `bug`: Bug 报告
- `feature`: 功能请求
- `question`: 使用问题
- `docs`: 文档改进

### Bug 报告模板

```markdown
**问题描述**
清晰描述问题

**复现步骤**
1. 步骤 1
2. 步骤 2

**预期行为**
应该发生什么

**环境信息**
- OS: Windows 11
- Python: 3.11
- 通达信版本：x.x.x

**日志**
```
错误日志内容
```
```

## 许可证

通过贡献代码，你同意你的贡献遵循项目的 MIT 许可证。

## 联系方式

- GitHub Issues
- Email: support@loster.ai

---

感谢你的贡献！🎉
