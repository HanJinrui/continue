import sqlite3
import jwt
import datetime
from functools import wraps
from flask import Flask, request, jsonify

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-please-change-in-production'

# -------------------------------------------------------------------
# 数据库初始化
# -------------------------------------------------------------------
def init_db():
    """初始化 SQLite 数据库，创建 users 表并插入测试数据"""
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    # 插入测试用户（仅当表为空时）
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        test_users = [
            ('admin', '123456'),
            ('alice', 'password1'),
            ('bob',   'password2'),
        ]
        cursor.executemany(
            'INSERT INTO users (username, password) VALUES (?, ?)',
            test_users
        )

    conn.commit()
    conn.close()


# -------------------------------------------------------------------
# 辅助工具函数
# -------------------------------------------------------------------
def generate_token(username):
    """生成 JWT token，有效期 1 小时"""
    payload = {
        'username': username,
        'exp':      datetime.datetime.utcnow() + datetime.timedelta(hours=1),
        'iat':      datetime.datetime.utcnow(),
    }
    token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')
    return token


# -------------------------------------------------------------------
# 登录接口  POST /login
# -------------------------------------------------------------------
@app.route('/login', methods=['POST'])
def login():
    """用户登录接口

    请求体（JSON）：
        { "username": "xxx", "password": "xxx" }

    成功返回：
        { "code": 0, "message": "登录成功", "token": "..." }

    失败返回：
        { "code": 1, "message": "用户名或密码错误" }
    """
    # --- 1. 获取请求参数 ---
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'code': 1, 'message': '请提供 JSON 格式的请求体'}), 400

    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'code': 1, 'message': '用户名和密码不能为空'}), 400

    # --- 2. 查询数据库 ---
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT password FROM users WHERE username = ?',
        (username,)
    )
    row = cursor.fetchone()
    conn.close()

    # --- 3. 校验密码 & 返回结果 ---
    if row is None or row[0] != password:
        return jsonify({'code': 1, 'message': '用户名或密码错误'}), 401

    # 登录成功，生成 token
    token = generate_token(username)
    return jsonify({
        'code':    0,
        'message': '登录成功',
        'token':   token,
    })


# -------------------------------------------------------------------
# 可选的 token 验证装饰器（供受保护接口使用）
# -------------------------------------------------------------------
def token_required(f):
    """验证 JWT token 的装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        # 从 Authorization header 获取 token
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            parts = auth_header.split()
            if len(parts) == 2 and parts[0] == 'Bearer':
                token = parts[1]

        if not token:
            return jsonify({'code': 1, 'message': 'Token 缺失'}), 401

        try:
            data = jwt.decode(
                token,
                app.config['SECRET_KEY'],
                algorithms=['HS256']
            )
            current_user = data['username']
        except jwt.ExpiredSignatureError:
            return jsonify({'code': 1, 'message': 'Token 已过期'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'code': 1, 'message': '无效的 Token'}), 401

        return f(current_user, *args, **kwargs)

    return decorated


# -------------------------------------------------------------------
# 受保护接口示例 - 需要 token 才能访问
# -------------------------------------------------------------------
@app.route('/profile', methods=['GET'])
@token_required
def profile(current_user):
    """获取当前用户信息（需要 Bearer Token）"""
    return jsonify({
        'code':    0,
        'message': 'ok',
        'data':    {'username': current_user},
    })


# -------------------------------------------------------------------
# 启动
# -------------------------------------------------------------------
if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
