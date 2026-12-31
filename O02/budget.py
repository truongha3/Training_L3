"""Ngân sách dùng chung cho mọi worker của một lần chạy: token, tiền (USD), giây, số bước."""
import time


class BudgetExhausted(Exception):
    pass


class Budget:
    def __init__(self, tokens, seconds, steps, usd=None, clock=time.monotonic):
        """usd=None là không đặt trần tiền; số đã tiêu vẫn được ghi."""
        self.limit = {"tokens": tokens, "usd": usd, "seconds": seconds, "steps": steps}
        self.tokens = self.reserved = self.steps = 0
        self.usd = self.reserved_usd = 0.0
        self.clock, self.t0 = clock, clock()
        self.exhausted = None  # lý do đầu tiên khiến ngân sách hết

    def seconds_left(self):
        return self.limit["seconds"] - (self.clock() - self.t0)

    def stop(self, why):
        self.exhausted = self.exhausted or why
        raise BudgetExhausted(why)

    def need_seconds(self, wait, name):
        if wait >= self.seconds_left():
            self.stop(f"hết thời gian trước {name}: cần {wait:.1f}s, còn {max(0, self.seconds_left()):.1f}s")

    def step(self, name):
        self.need_seconds(0, name)
        if self.steps >= self.limit["steps"]:
            self.stop(f"hết số bước trước {name}: đã dùng {self.steps}/{self.limit['steps']}")
        self.steps += 1

    def reserve(self, estimate, name, usd=0.0):
        """Giữ chỗ trước khi gọi model. Các worker chạy song song nên chỉ xem số đã tiêu thì sẽ cùng lọt qua."""
        if self.tokens + self.reserved + estimate > self.limit["tokens"]:
            self.stop(f"hết token trước {name}: đã dùng {self.tokens}, đang giữ {self.reserved}, "
                      f"cần khoảng {estimate}, trần {self.limit['tokens']}")
        cap = self.limit["usd"]
        if cap is not None and self.usd + self.reserved_usd + usd > cap + 1e-9:  # bù sai số cộng số thực
            self.stop(f"hết tiền trước {name}: đã dùng {self.usd:.3f} USD, đang giữ {self.reserved_usd:.3f}, "
                      f"cần khoảng {usd:.3f}, trần {cap:.3f}")
        self.step(name)
        self.reserved += estimate
        self.reserved_usd += usd

    def settle(self, estimate, actual, usd=0.0, actual_usd=None):
        """Trả chỗ đã giữ, ghi số thật. Không biết số thật (timeout) thì tính đủ phần đã giữ."""
        self.reserved -= estimate
        self.tokens += estimate if actual is None else actual
        self.reserved_usd -= usd
        self.usd += usd if actual_usd is None else actual_usd

    def used(self):
        return {"tokens": self.tokens, "usd": round(self.usd, 4), "seconds": round(self.clock() - self.t0, 1), "steps": self.steps}
