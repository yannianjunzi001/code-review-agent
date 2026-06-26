"""
示例文件 —— 用于测试 Agent 的代码审查能力

这个文件故意包含了多种常见问题，用来验证 Agent 能否正确检测。
"""

import os
import pickle

# 问题1：硬编码密码
password = "admin123"
API_KEY = "sk-1234567890abcdef"

# 问题2：命令注入
def run_command(user_input):
    os.system(user_input)

# 问题3：SQL 注入
def get_user(name):
    query = "SELECT * FROM users WHERE name = '" + name + "'"
    return db.execute(query)

# 问题4：不安全的反序列化
def load_data(path):
    with open(path, "rb") as f:
        return pickle.load(f)

# 问题5：缺少类型提示和文档
def add(a, b):
    return a + b

# 问题6：异常处理不当
def read_file(path):
    f = open(path, "r")
    content = f.read()
    f.close()
    return content

# 问题7：性能问题 —— 嵌套循环
def process_matrix(matrix):
    result = []
    for row in matrix:
        for col in row:
            for item in col:
                if item > 0:
                    result.append(item * 2)
    return result

# 问题8：全局变量滥用
cache = {}

def get_data(key):
    if key in cache:
        return cache[key]
    data = expensive_computation(key)
    cache[key] = data
    return data
