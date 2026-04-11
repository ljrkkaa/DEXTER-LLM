import cvxpy as cp
import numpy as np

# 变量（整数）
x = cp.Variable(integer=True)
y = cp.Variable(integer=True)

# 目标函数
objective = cp.Maximize(3 * x + 2 * y)

# 约束
constraints = [
    x + 2*y <= 14,
    3*x - y >= 0,
    x - y <= 2,
    x >= 0,
    y >= 0
]

# 求解
problem = cp.Problem(objective, constraints)
problem.solve(solver=cp.GUROBI)

print("status:", problem.status)
print("optimal value:", problem.value)
print("x:", x.value)
print("y:", y.value)