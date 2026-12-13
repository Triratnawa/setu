# -*- coding: utf-8 -*-
"""注入回波守卫（纯逻辑，无平台依赖）。

问题：本程序用 ``SendInput`` 注入“回删 + 字符”。这些注入的回删会被自己的
全局键盘钩子看见，必须吞掉，否则会被当成用户按键（转换回环）。

旧实现只按“按下事件计数”吞（``arm(n)`` / ``take()``），完全不看键名，于是：

- 用户打字很快时，**下一个真实按键可能先于注入的回删回波到达**，把配额吃掉，
  于是这个真实按键被丢弃（该序列不再转换），而注入的回删反而被当成真实按键；
- 注入 ``Ctrl+C`` / ``Ctrl+V`` 时按 2 个配额算，实际只有 1 个按键事件能对上口径，
  剩下 1 个配额留在那里，会吞掉之后随机一个真实按键。

现在的实现：**按键名记账**（只吞 ``backspace`` 这类确实由我们注入的键），
并且**配额有存活时间**（默认 1.5 秒），超时自动作废。
这样即使计数与实际回波不一致，也不会误吞用户的真实按键。
"""
import time

DEFAULT_TTL = 1.5
MAX_PENDING = 16


class InjectGuard:
    """按“键名 + 时间窗”吞掉自己注入的按键回波。"""

    def __init__(self, ttl=DEFAULT_TTL):
        self.ttl = ttl
        self._counts = {}
        self._until = 0.0
        self.swallowed = 0      # 统计用（自检与日志）

    # ---------- 记配额 ----------
    def arm(self, expected):
        """登记“接下来应当被吞掉的按键”。

        :param expected: ``int``（旧式：等价于 ``{"backspace": n}``）
                         或 ``{键名: 次数}``
        """
        if isinstance(expected, int):
            expected = {"backspace": expected}
        now = time.monotonic()
        if now >= self._until:
            self._counts = {}                       # 旧配额已过期，丢弃
        for name, count in (expected or {}).items():
            try:
                count = int(count)
            except (TypeError, ValueError):
                continue
            if count <= 0:
                continue
            total = self._counts.get(name, 0) + count
            self._counts[name] = min(total, MAX_PENDING)
        if self._counts:
            self._until = now + self.ttl

    # ---------- 判断是否吞 ----------
    def take(self, name=None):
        """这个按键是否应当被吞掉；只有键名与配额匹配时才吞。"""
        now = time.monotonic()
        if now >= self._until:
            self._counts = {}
            return False
        if name is None:                            # 旧调用形式：不指定键名
            name = next(iter(self._counts), None)
            if name is None:
                return False
        remaining = self._counts.get(name, 0)
        if remaining <= 0:
            return False
        if remaining == 1:
            self._counts.pop(name, None)
        else:
            self._counts[name] = remaining - 1
        if not self._counts:
            self._until = 0.0
        self.swallowed += 1
        return True

    # ---------- 维护 ----------
    def clear(self):
        """丢弃尚未用掉的配额（自动转写注入后调用，避免误吞用户按键）。"""
        self._counts = {}
        self._until = 0.0

    def pending(self):
        """当前尚未用掉的配额（键名 → 次数），供自检与调试。"""
        if time.monotonic() >= self._until:
            return {}
        return dict(self._counts)


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    failed = total = 0

    def check(name, ok, extra=""):
        global failed, total
        total += 1
        failed += 0 if ok else 1
        print(f"[{'PASS' if ok else 'FAIL'}] {name}{('  ' + str(extra)) if extra else ''}")

    # 1) 配额按次数消费
    g = InjectGuard()
    g.arm({"backspace": 2})
    check("回删配额两次都吞", g.take("backspace") and g.take("backspace"))
    check("配额用尽后不再吞", not g.take("backspace"))

    # 2) 关键点：真实按键（非同键名）不会被吞
    g = InjectGuard()
    g.arm({"backspace": 3})
    check("真实按键 1 不被吞（旧实现会吞掉）", not g.take("1"))
    check("真实按键 a 不被吞", not g.take("a"))
    check("真实按键 left 不被吞", not g.take("left"))
    check("真实按键 left ctrl 不被吞", not g.take("left ctrl"))
    check("回删配额仍保留 3 次", g.pending().get("backspace") == 3, g.pending())
    check("回删回波仍会被吞", g.take("backspace"))

    # 3) 配额过期
    g = InjectGuard(ttl=0.05)
    g.arm({"backspace": 2})
    import time as _t

    _t.sleep(0.08)
    check("超过存活时间的配额自动作废", not g.take("backspace"), g.pending())
    check("过期后 pending() 为空", g.pending() == {})

    # 4) 多个键名分别记账
    g = InjectGuard()
    g.arm({"c": 1, "v": 1})
    check("c 只吞一次", g.take("c") and not g.take("c"))
    check("v 不受 c 影响", g.take("v"))

    # 5) 旧接口兼容（int → backspace）
    g = InjectGuard()
    g.arm(2)
    check("arm(2) 等价于两个 backspace 配额",
          g.take("backspace") and g.take("backspace") and not g.take("backspace"))
    g = InjectGuard()
    g.arm(3)
    check("旧接口下真实按键同样不被吞", not g.take("a"))

    # 6) clear 立即失效
    g = InjectGuard()
    g.arm({"backspace": 5})
    g.clear()
    check("clear() 后不再吞任何键", not g.take("backspace") and g.pending() == {})

    # 7) 上限保护
    g = InjectGuard()
    g.arm({"backspace": 100})
    check("单键配额不超过上限", g.pending().get("backspace") == MAX_PENDING, g.pending())

    # 8) 空/非法输入安全
    g = InjectGuard()
    g.arm({})
    g.arm(None)
    check("空配额不会误吞", not g.take("backspace"))

    print(f"\n{total - failed}/{total} 通过")
    sys.exit(1 if failed else 0)
