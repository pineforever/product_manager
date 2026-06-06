# 商品管理软件

基于 PyQt6 的桌面商品管理工具，支持多用户权限控制。

## 功能特性

- ✅ 商品管理（增/删/改/查）
- ✅ 四类商品 Tab 页（琉璃瓦、瓷砖、产品三、产品四）
- ✅ 权限系统：管理员 vs 操作员
  - 管理员：查看进价、新增/修改/删除商品、修复记录
  - 操作员：仅买入/卖出，隐藏进价
- ✅ 买入/卖出交易，带数量和金额计算
- ✅ 操作流水记录，支持筛选和汇总统计
- ✅ 管理员可修复错误的买卖记录
- ✅ SQLite 本地存储，开箱即用

## 运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

或手动安装：

```bash
pip install PyQt6 qt-material qdarkstyle
```

### 2. 启动

```bash
python main.py
```

## 账户说明

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |
| 操作员 | operator | op123456 |

## 快捷操作

- **Tab 切换**：不同商品类别
- **新增商品**：每页左上角 `+ 新增商品` 按钮
- **修改/删除**：管理员可见
- **买入/卖出**：所有用户可用
- **记录**：查看任意商品操作流水，支持筛选和汇总

## 项目结构

```
product_manager/
├── main.py                  # 入口
├── requirements.txt         # 依赖
├── data/                    # SQLite 数据库（自动创建）
├── models/
│   └── database.py          # 数据库操作
├── ui/
│   ├── login_dialog.py      # 登录窗口
│   ├── main_window.py       # 主窗口（Tab 导航）
│   ├── product_table.py     # 商品列表 Widget
│   └── dialogs.py           # 商品/交易/记录弹窗
├── resources/
│   └── icons/               # Logo 和图标
│       ├── logo.png
│       ├── app_icon.png
│       └── tray_icon.png
└── utils/
    └── generate_icons.py     # 图标生成脚本
```

## 重新生成图标

```bash
python utils/generate_icons.py
```

## 数据存储

所有数据保存在 `data/products.db`（SQLite），首次运行自动初始化。"# product_manager" 
