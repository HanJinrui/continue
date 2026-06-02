from flask import Flask, request, jsonify
import sqlite3
import hashlib

app = Flask(__name__)


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data["username"]
    password = data["password"]

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    # 问题 1：SQL 注入 —— 字符串拼接构造查询
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
    cursor.execute(query)
    user = cursor.fetchone()
    conn.close()

    if user:
        # 问题 2：硬编码 token
        return jsonify({
            "message": "login success",
            "token": "hardcoded-token-123456"
        })

    # 问题 3：错误信息过于简单，但这不是安全问题，而是信息泄露的对立面（太笼统）
    return jsonify({
        "error": "invalid username or password"
    }), 401


if __name__ == "__main__":
    app.run(debug=True)
