# workbuddy-checkin（GitHub Actions 版）

每天由 GitHub 的临时 runner 跑一次 `checkin.py` 调 WorkBuddy 签到接口，不依赖本机开机。

## 安全前提（务必先读）

- 令牌只存 GitHub Secrets，**不要**写进代码、Issue、聊天截图或提交记录。
- accessToken 有效期以实际为准（本次约 2027-01-22 到期），过期后按「更新令牌」重做一次。
- GitHub 会在仓库 **60 天无任何活动** 后自动禁用 schedule 任务且不发通知；建议每 1–2 个月手动点一次 `Run workflow`，或随便提交一次。
- 自动化签到存在平台风控/合规风险，仅建议个人单账号使用。

## 需要配置的 Secrets / Variables

| 名称 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `WORKBUDDY_ACCESS_TOKEN` | Secret | 是 | 登录态里的 `accessToken`（长字符串） |
| `WORKBUDDY_UID` | Secret | 否 | 账号 uid，写进 `X-User-Id` 头 |
| `WORKBUDDY_DOMAIN` | Variable | 否 | 默认 `www.codebuddy.cn`（`www.workbuddy.cn` 也通） |

## 步骤

1. 仓库 → Settings → Secrets and variables → Actions：
   - New repository secret：`WORKBUDDY_ACCESS_TOKEN`
   - 可选：`WORKBUDDY_UID`
2. Actions 页 → `workbuddy-checkin` → Run workflow，手动跑一次。
3. 看日志：出现 `签到成功：今日 +100 积分` 或 `今日已签到（跳过）` 即通。
4. 之后每天 08:30 / 20:30（北京时间）各跑一次，第二次会自动跳过。

## 本地自测

```bash
WORKBUDDY_ACCESS_TOKEN=xxx WORKBUDDY_UID=xxx python checkin.py
```

## 更新令牌

令牌取自本机 `%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\Tencent-Cloud.genie-ide-cn@codebuddycn.info` 的 `auth.accessToken`（与 WorkBuddy 同一账号 uid，有效期至 2027-01-22；CodeBuddy 客户端刷新登录后会写入新的 accessToken）。

到期或失效后：重读该文件的 `auth.accessToken`，覆盖到仓库 Secrets 的 `WORKBUDDY_ACCESS_TOKEN`，再手动 Run 一次验证。
