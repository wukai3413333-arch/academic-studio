# Academic Studio — SaaS prototype

## 本地运行
需要 Python 3.10+。解压后在项目目录运行：

```bash
python -m venv .venv
```

macOS / Linux: `source .venv/bin/activate`  
Windows PowerShell: `.venv\Scripts\Activate.ps1`

```bash
pip install -r requirements.txt
python app.py
```

浏览器访问 http://127.0.0.1:8000 ，创建账户。数据库 studio.sqlite3 会自动生成。
原有通用版网页可以先导出 JSON，再在登录后的工作空间导入。

## 部署
使用支持 Python 的服务器及持久化磁盘。设置 SECRET_KEY（随机长密钥，保持稳定）、DATABASE_PATH（持久磁盘路径）、COOKIE_SECURE=1（HTTPS）。
生产运行命令示例：`waitress-serve --listen=0.0.0.0:8000 app:app`。
在反向代理启用 HTTPS；定期备份 SQLite 数据库。不要公开数据库文件。
同一个服务器地址可供不同学生注册，账户数据独立。分享链接是可撤销的只读链接，包含学校、专业、课程和时间地点；隐藏姓名、成绩及课程备注。
同一账户多设备登录后可读取数据库保存的规划。版本冲突时停止自动保存，提示导出备份并刷新；不是实时协同编辑。

## 尚未完成
邮箱验证、密码重置、登录限流、正式隐私条款、完整安全审计、实际浏览器端到端测试、公共服务器部署。
当前为开发原型，不建议未经这些工作直接向大量真实用户开放。课程时间导入仍为格式化 CSV/TSV，非 CUSIS 直接连接。学制默认四年，学分要求由用户填写。
本环境缺少 Flask，未能运行后端集成测试；Python 与 JavaScript 语法检查通过。
