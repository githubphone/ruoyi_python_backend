"""列表转树形结构

通用工具:把扁平的 list[dict] 按 parent_id 字段构建成嵌套树。

用法:
    flat = [
        {"id": 1, "parent_id": 0, "name": "A"},
        {"id": 2, "parent_id": 1, "name": "A-1"},
        {"id": 3, "parent_id": 1, "name": "A-2"},
        {"id": 4, "parent_id": 0, "name": "B"},
    ]
    tree = list_to_tree(flat)
    # 返回:[
    #   {"id":1, "parent_id":0, "name":"A", "children":[
    #     {"id":2, ..., "children":[]},
    #     {"id":3, ..., "children":[]}
    #   ]},
    #   {"id":4, ..., "children":[]}
    # ]
"""
from __future__ import annotations

from typing import Any


def list_to_tree(
    items: list[dict],
    id_key: str = "id",
    parent_key: str = "parent_id",
    children_key: str = "children",
    root_parent_value: Any = 0,
) -> list[dict]:
    """扁平列表 → 树形结构(深拷贝,不会修改原 items)

    算法:
    1. 一次遍历建立 id → node 索引
    2. 第二次遍历把每个节点挂到 parent 的 children 下
    3. 收集 parent == root_parent_value 的节点作为顶层
    """
    # 深拷贝避免修改原始数据
    nodes = [dict(item) for item in items]
    by_id: dict = {n[id_key]: n for n in nodes}
    roots: list[dict] = []
    for node in nodes:
        node.setdefault(children_key, [])
        parent_id = node.get(parent_key)
        if parent_id == root_parent_value or parent_id is None or parent_id not in by_id:
            roots.append(node)
        else:
            parent = by_id[parent_id]
            parent.setdefault(children_key, []).append(node)
    return roots


__all__ = ["list_to_tree"]
