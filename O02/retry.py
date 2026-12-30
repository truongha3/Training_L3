"""Phân loại lỗi và retry. Đây là chỗ duy nhất retry các tool HTTP; bảng chính sách ở RETRY_POLICY.md."""
import asyncio
import http.client
import math
import random
import urllib.error

from budget import BudgetExhausted

MAX_RETRIES = 3    # thử lại tối đa 3 lần, tức nhiều nhất 4 lần gọi
BASE, CAP = 0.5, 8.0  # giây chờ: 0.5, 1, 2... trần 8, có jitter
MAX_RETRY_AFTER = 30  # server bắt chờ lâu hơn thì bỏ, không thử sớm hơn yêu cầu

TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504, 529}
BUSINESS_HTTP = {404, 409, 422}


class ToolError(Exception):
    """kind: transient | tool_business | permanent. unclear=True: không biết server đã làm việc đó hay chưa."""
    def __init__(self, kind, message, status=None, retry_after=None, unclear=False):
        super().__init__(message)
        self.kind, self.status, self.retry_after, self.unclear = kind, status, retry_after, unclear

    def as_result(self):
        """Dạng model đọc được."""
        return {"is_error": True, "kind": self.kind, "status": self.status, "message": str(self), "unclear": self.unclear}


def classify(e):
    if isinstance(e, ToolError):
        return e
    if isinstance(e, urllib.error.HTTPError):
        text = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}"
        if e.code in TRANSIENT_HTTP:
            try:
                wait = float(e.headers.get("Retry-After"))
                if not math.isfinite(wait) or wait < 0:
                    wait = None
            except (TypeError, ValueError):  # không có, hoặc ở dạng ngày giờ: dùng backoff thường
                wait = None
            # 429 là bị từ chối trước khi xử lý. 5xx và 408 thì có thể đã ghi xong mới lỗi.
            return ToolError("transient", text, e.code, wait, unclear=e.code != 429)
        return ToolError("tool_business" if e.code in BUSINESS_HTTP else "permanent", text, e.code)
    # URLError, timeout, đứt kết nối đều là OSError hoặc HTTPException
    if isinstance(e, (OSError, http.client.HTTPException)):
        return ToolError("transient", f"lỗi mạng hoặc quá giờ: {e}", unclear=True)
    if isinstance(e, ValueError):  # server trả 2xx nhưng body hỏng: việc có thể đã làm xong
        return ToolError("permanent", f"không đọc được trả lời: {e}", unclear=True)
    return ToolError("permanent", f"lỗi lạ, không retry: {e!r}")


def backoff(n, retry_after=None, rand=random.random):
    """Số giây chờ trước lần thử lại thứ n (từ 1). Không bao giờ ngắn hơn Retry-After."""
    wait = min(CAP, BASE * 2 ** (n - 1)) * (0.5 + rand() / 2)
    return wait if retry_after is None else retry_after + wait * 0.2


async def call_with_retry(fn, name, log, budget, side_effect=False, key=None, sleep=asyncio.sleep):
    """fn() là một lần gọi tool. side_effect=True mà không có idempotency key thì không thử lại khi chưa rõ đã ghi hay chưa."""
    unclear = None  # lần ghi gần nhất chưa rõ kết quả; không được để lỗi sau hay hết ngân sách che mất

    def out_of_budget(attempt):
        log("tool_error", tool=name, attempt=attempt, key=key, kind="transient", http=None, error=f"hết ngân sách sau khi {unclear}",
            retry_after=None, decision="dừng: chưa rõ đã ghi hay chưa, báo người", wait=None)
        return ToolError("transient", f"hết ngân sách khi chưa rõ đã ghi hay chưa ({unclear})", unclear=True)

    for attempt in range(1, MAX_RETRIES + 2):
        try:
            budget.step(name)  # mỗi lần thử, kể cả thử lại, đều tính vào ngân sách
        except BudgetExhausted:
            if unclear:
                raise out_of_budget(attempt)
            raise
        try:
            result = await fn()
        except Exception as e:
            err = classify(e)
            if side_effect:
                unclear = err if err.unclear else unclear
                err.unclear = unclear is not None
        else:
            log("tool_ok", tool=name, attempt=attempt, key=key)
            return result

        wait = None
        if err.kind != "transient":
            decision = "dừng: lỗi vĩnh viễn, báo người" if err.kind == "permanent" else "dừng: lỗi nghiệp vụ, trả is_error"
        elif side_effect and not key and err.unclear:
            decision = "dừng: chưa rõ đã ghi hay chưa và không có idempotency key"
        elif attempt > MAX_RETRIES:
            decision = f"dừng: đã thử lại {MAX_RETRIES} lần"
        elif (err.retry_after or 0) > MAX_RETRY_AFTER:
            decision = f"dừng: server bắt chờ {err.retry_after:.0f} giây, quá {MAX_RETRY_AFTER} giây"
        else:
            wait = backoff(attempt, err.retry_after)
            decision = "thử lại"
        log("tool_error", tool=name, attempt=attempt, key=key, kind=err.kind, http=err.status, error=str(err),
            retry_after=err.retry_after, decision=decision, wait=None if wait is None else round(wait, 2))
        if wait is None:
            raise err
        try:
            budget.need_seconds(wait, name)  # không ngủ quá ngân sách thời gian
        except BudgetExhausted:
            if unclear:
                raise out_of_budget(attempt)
            raise
        await sleep(wait)
