#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 每日签到（GitHub Actions 版，只用标准库）。

说明：接口在“今日已签”时返回 HTTP 400 + {"code":10001}，成功为 HTTP 200 + {"code":0}，
令牌失效为 HTTP 401 + {"error":"invalid_token"}。本脚本统一按业务码判断。

环境变量：
  WORKBUDDY_ACCESS_TOKEN  必填，Bearer 令牌（放 GitHub Secrets）
  WORKBUDDY_UID           选填，写进 X-User-Id
  WORKBUDDY_DOMAIN        选填，默认 www.codebuddy.cn

退出码：0 成功/今日已签；2 登录态失效；1 其他失败。
"""
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

DEFAULT_DOMAIN = "www.codebuddy.cn"
CHECKIN_PATH = "/v2/billing/meter/daily-checkin"


def now_str():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def request(domain, path, token, uid, timeout=30):
    url = f"https://{domain}{path}"
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 workbuddy-checkin/1.0",
    }
    if uid:
        headers["X-User-Id"] = uid
    req = urllib.request.Request(url, data=b"{}", method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        status = e.code
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = {"raw": raw[:200]}
    return status, payload


def main():
    token = (os.environ.get("WORKBUDDY_ACCESS_TOKEN") or "").strip()
    uid = (os.environ.get("WORKBUDDY_UID") or "").strip()
    domain = (os.environ.get("WORKBUDDY_DOMAIN") or DEFAULT_DOMAIN).strip().replace("https://", "").strip("/")
    sp = os.environ.get("GITHUB_STEP_SUMMARY")
    summary = open(sp, "a", encoding="utf-8") if sp else None

    def log(msg):
        line = f"[{now_str()}] {msg}"
        print(line)
        if summary:
            print(line, file=summary)

    if not token:
        log("缺少 WORKBUDDY_ACCESS_TOKEN：请在仓库 Settings → Secrets 中新增")
        return 2

    last = ""
    payload, status = {}, 0
    for attempt in range(1, 4):
        try:
            status, payload = request(domain, CHECKIN_PATH, token, uid)
            break
        except Exception as e:
            last = repr(e)
            if attempt < 3:
                time.sleep(5 * attempt)
    else:
        log(f"网络异常：{last}")
        return 1

    if status == 401 or payload.get("error") == "invalid_token":
        log("登录态失效（401 invalid_token）：令牌过期或被吊销，需更新 Secret")
        return 2

    code = payload.get("code")
    if code == 0:
        log("签到成功：今日 +100 积分")
        return 0
    if code == 10001 or "已签到" in str(payload.get("msg", "")):
        log("今日已签到（跳过，幂等不会多扣）")
        return 0
    if status >= 500 and code is None:
        log(f"服务端异常 HTTP {status}：{json.dumps(payload, ensure_ascii=False)[:200]}")
        return 1
    log(f"签到返回异常 HTTP {status} code={code}：{json.dumps(payload, ensure_ascii=False)[:200]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
