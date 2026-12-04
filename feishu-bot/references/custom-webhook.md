# 自定义机器人 Webhook

## 适用范围

自定义机器人适合监控告警、日报、临时通知、CI/CD 推送等单向群通知。配置入口是目标群的群设置：群机器人 -> 添加机器人 -> 自定义机器人。官方入口：[自定义机器人使用指南](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot)，总览：[机器人概述](https://open.feishu.cn/document/client-docs/bot-v3/bot-overview)。

能力边界：

- 只能向所在群推送消息。
- 没有数据读取权限。
- 不能响应用户消息。
- 不能自行撤回消息。
- 不能查用户 ID。

## 官方入口

优先看这些官方页面，不要只凭旧脚本猜字段结构：

| 入口 | 用途 |
| --- | --- |
| [自定义机器人使用指南](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot) | 查看 webhook 如何发消息、`msg_type` 如何填写、签名如何计算、安全策略和常见错误。 |
| [机器人概述](https://open.feishu.cn/document/client-docs/bot-v3/bot-overview) | 查看自定义机器人和应用机器人的能力边界，确认当前需求是否只能单向推送，还是需要正式应用机器人。 |
| [飞书卡片概述](https://open.feishu.cn/document/uAjLw4CM/ukzMukzMukzM/feishu-cards/feishu-card-overview) | 查看卡片消息整体结构、卡片 JSON 2.0 风格和可用元素。Markdown 表格渲染应按卡片 JSON 2.0 写。 |
| [飞书消息卡片 Markdown 文档](https://open.feishu.cn/document/common-capabilities/message-card/message-cards-content/using-markdown-tags) | 查看卡片 Markdown 元素支持的语法和限制，特别是表格、列表、链接、代码块等是否按当前卡片版本支持。 |
| [卡片 Markdown 组件](https://open.feishu.cn/document/feishu-cards/feishu-card-cardkit/components/markdown) | 查看单个 Markdown 组件的表格数量和客户端分页规则。 |
| [飞书卡片搭建工具 CardKit](https://open.feishu.cn/cardkit) | 需要登录；适合可视化搭建和验证卡片，尤其是 `schema: "2.0"`、`body.elements`、`tag: "markdown"` 等结构。 |
| [飞书卡片搭建工具 Card Builder](https://open.feishu.cn/tool/cardbuilder) | 需要登录；如果 CardKit 入口不可用或界面不同，用这个入口可视化验证卡片 JSON 和元素渲染。 |

当前已验证成功的 Markdown 表格最小模板：

```json
{
  "msg_type": "interactive",
  "card": {
    "schema": "2.0",
    "config": {
      "wide_screen_mode": true
    },
    "header": {
      "template": "blue",
      "title": {
        "tag": "plain_text",
        "content": "Feishu 表格渲染测试"
      }
    },
    "body": {
      "elements": [
        {
          "tag": "markdown",
          "content": "| A | B |\n| --- | --- |\n| 1 | 2 |"
        }
      ]
    }
  }
}
```

关键经验：`text` 不渲染表格，旧式 `div + lark_md` 也不渲染表格；要用 `interactive card + schema 2.0 + body.elements.markdown`。

## 最小发送

实发探测会在群里产生一条消息，按用户授权执行。

```bash
curl -X POST "[HOOK_URL]" \
  -H "Content-Type: application/json" \
  -d '{"msg_type":"text","content":{"text":"request example"}}'
```

成功响应通常类似：

```json
{"StatusCode":0,"StatusMessage":"success","code":0,"data":{},"msg":"success"}
```

### 预览与发送验证

- 仅预览时使用发送脚本的同一套生成逻辑，展示待发送的卡片标题、分段和表格，不调用 webhook。获准发送后复用预览时生成的内容，签名在实际发送时生成。
- 单独探测 DNS、TLS 或 HTTPS 连通性，只能确认相应的网络环节。收到 HTTP 2xx 后还要解析 JSON，业务 `code == 0` 才确认飞书已接受。兼容旧响应时，可在 `code` 缺失时读取 `StatusCode`。
- 卡片送达群后，核对移动端或桌面端上的列宽、长 ID、换行和翻页。CardKit 可用于预览布局。

## 文本消息

```json
{
  "msg_type": "text",
  "content": {
    "text": "新更新提醒"
  }
}
```

文本中 @ 单人：

```json
{
  "msg_type": "text",
  "content": {
    "text": "<at user_id=\"[OPEN_ID_OR_USER_ID]\">Tom</at> 新更新提醒"
  }
}
```

@ 所有人：

```html
<at user_id="all">所有人</at>
```

注意：

- @ 单人需要 `open_id` 或 `user_id`。
- 被 @ 用户必须是该群成员。
- 外部群通常只支持 Open ID。
- 自定义机器人不能查 ID；需要通过应用机器人或通讯录 API 获取。

## 富文本 post

```json
{
  "msg_type": "post",
  "content": {
    "post": {
      "zh_cn": {
        "title": "项目更新通知",
        "content": [
          [
            {"tag": "text", "text": "项目有更新："},
            {"tag": "a", "text": "请查看", "href": "https://example.com"},
            {"tag": "at", "user_id": "[OPEN_ID_OR_USER_ID]"}
          ]
        ]
      }
    }
  }
}
```

## 图片消息

```json
{
  "msg_type": "image",
  "content": {
    "image_key": "[IMAGE_KEY]"
  }
}
```

图片要先通过上传图片接口拿 `image_key`。官方：[上传图片](https://open.feishu.cn/document/server-docs/im-v1/image/create)。

## 群名片

```json
{
  "msg_type": "share_chat",
  "content": {
    "share_chat_id": "[CHAT_ID]"
  }
}
```

## 卡片消息

自定义机器人发卡片时通常使用顶层 `card`。卡片官方入口：[飞书卡片概述](https://open.feishu.cn/document/uAjLw4CM/ukzMukzMukzM/feishu-cards/feishu-card-overview)。

```json
{
  "msg_type": "interactive",
  "card": {
    "schema": "2.0",
    "header": {
      "title": {"tag": "plain_text", "content": "告警通知"},
      "template": "red"
    },
    "body": {
      "elements": [
        {
          "tag": "markdown",
          "content": "**服务异常**\n请立即查看。"
        }
      ]
    }
  }
}
```

和应用机器人区别：

- 自定义机器人 webhook：通常顶层是 `card`。
- 应用机器人消息 API：`content` 通常是转义后的 JSON 字符串。

### Markdown 表格渲染

自定义机器人要渲染 Markdown 表格，不能用普通 `text` 消息，也不要用旧式 `div + lark_md` 卡片。已验证可行的是 `schema: "2.0"` + `body.elements[].tag = "markdown"`。

失败方式 1：普通 `text` 消息会发送成功，但只显示管道符，不渲染表格。

```json
{
  "msg_type": "text",
  "content": {
    "text": "| A | B |\n| --- | --- |\n| 1 | 2 |"
  }
}
```

失败方式 2：旧式卡片 `div + lark_md` 会发送成功，但 Markdown 表格不渲染。

```json
{
  "msg_type": "interactive",
  "card": {
    "config": {"wide_screen_mode": true},
    "header": {"title": {"tag": "plain_text", "content": "标题"}},
    "elements": [
      {
        "tag": "div",
        "text": {
          "tag": "lark_md",
          "content": "| A | B |\n| --- | --- |\n| 1 | 2 |"
        }
      }
    ]
  }
}
```

成功方式：使用 `schema: "2.0"`，并把表格放进 `body.elements` 中的 `markdown` 元素。

```json
{
  "msg_type": "interactive",
  "card": {
    "schema": "2.0",
    "config": {
      "wide_screen_mode": true
    },
    "header": {
      "template": "blue",
      "title": {
        "tag": "plain_text",
        "content": "巡检报告"
      }
    },
    "body": {
      "elements": [
        {
          "tag": "markdown",
          "content": "| 提交者 | 运行任务 | 占用资源 |\n| --- | --- | --- |\n| [USER] | 4 | 28 |"
        }
      ]
    }
  }
}
```

用标题和 Markdown 正文生成同一份预览与发送内容：

```python
def report_payload(title: str, markdown: str) -> dict:
    return {
        "msg_type": "interactive",
        "card": {
            "schema": "2.0",
            "config": {"wide_screen_mode": True},
            "header": {
                "template": "blue",
                "title": {"tag": "plain_text", "content": title},
            },
            "body": {
                "elements": [
                    {"tag": "markdown", "content": markdown},
                ]
            },
        },
    }
```

表格生成函数使用标准 Markdown 表格：

```python
def table(headers, rows):
    if not rows:
        return "无"
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)
```

如果已有脚本以前用 `text` 或 `div + lark_md` 发送表格，把实现改成：

```text
interactive card
schema 2.0
body.elements markdown
标准 Markdown 表格
```

### 报告型卡片排版与限制

- 每个 `markdown` 组件最多支持 4 张 Markdown 表格。单张表在客户端每页显示 5 条数据行，表头不计入，页大小不可配置。表格渲染失败时检查组件结构、表格数量及 `11310`。 [飞书卡片 Markdown 组件](https://open.feishu.cn/document/feishu-cards/feishu-card-cardkit/components/markdown)
- 核心数据用表格，阈值和备注可用分点。章节之间留空行，避免把表格末行接到标题或代码围栏上。
- webhook 请求体上限为 20 KB。发送前测量最终序列化的 UTF-8 请求体字节数，计入 JSON 结构、转义字符和可选签名。下面的示例默认使用 20,000 字节作为保守预算。 [飞书自定义机器人使用指南](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot)
- 超出预算时按完整章节拆分。单张表仍然太大时按完整数据行拆分，每张卡保留表头并在标题标明第几张。加上页码后逐张复测字节数。若单行仍超限，缩短可摘要的字段或把明细放在获准使用的链接中。保留 Markdown 结构，避免按字符截断。
- 客户端表格翻页发生在消息送达后。拆成多张卡时，每张对应一个 webhook 请求，并计入限流预算。

可以用 helper 拼接章节，统一保留空行：

```python
def section(title: str, body: str) -> str:
    body = body.strip() if body else "无"
    return f"## {title}\n\n{body}"


markdown = "\n\n".join([
    section("成员汇总", table(["提交者", "运行任务", "占用资源"], rows)),
    section("提醒项", "- 暂无需要提醒的异常。"),
])
```

注意：下面这类配置不像飞书自定义 webhook 的原生请求体，更像某个上层通知库的配置；直接发给飞书 webhook 没用。

```json
"feishu": {
  "renderMode": "card",
  "markdown": {
    "tableMode": "native",
    "mode": "native"
  }
}
```

## 安全设置

强烈建议至少开启一种安全策略。webhook 本身等同于“发消息密钥”。

| 策略 | 作用 | 注意 |
| --- | --- | --- |
| 关键词 | 消息必须包含配置关键词 | 最多 10 个；通常检查 text/title 等文本值 |
| IP 白名单 | 只允许指定 IP 调用 | 最多 10 个；可用 `123.1.1.*` 或 CIDR |
| 签名校验 | 请求必须带 `timestamp` 和 `sign` | 时间戳单位秒，通常要求 1 小时内 |

### 签名算法

把 `timestamp + "\n" + secret` 作为 HMAC-SHA256 的 key，对空字符串计算摘要，再 Base64。

```python
import base64
import hashlib
import hmac
import time

timestamp = str(int(time.time()))
secret = "[BOT_SECRET]"
string_to_sign = f"{timestamp}\n{secret}"
sign = base64.b64encode(
    hmac.new(string_to_sign.encode("utf-8"), b"", hashlib.sha256).digest()
).decode("utf-8")
```

签名请求体：

```json
{
  "timestamp": "1599360473",
  "sign": "[SIGN]",
  "msg_type": "text",
  "content": {
    "text": "request example"
  }
}
```

通用发送示例支持可选签名，并校验实际发送的字节数及业务状态：

```python
import base64
import hashlib
import hmac
import json
import time

import requests


def make_sign(timestamp: str, secret: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}"
    digest = hmac.new(string_to_sign.encode("utf-8"), b"", hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


class FeishuRejected(RuntimeError):
    def __init__(self, code: int, retry_after: str | None):
        self.code = code
        self.retry_after = retry_after
        super().__init__(f"飞书拒绝请求，业务码 {code}")


def post_feishu(
    payload: dict,
    hook_url: str,
    *,
    secret: str | None = None,
    max_body_bytes: int = 20_000,
) -> dict:
    payload = dict(payload)
    if secret is not None:
        timestamp = str(int(time.time()))
        payload.update(timestamp=timestamp, sign=make_sign(timestamp, secret))

    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(body) > max_body_bytes:
        raise ValueError(f"请求体为 {len(body)} 字节，超出 {max_body_bytes} 字节预算")

    try:
        response = requests.post(
            hook_url,
            data=body,
            headers={"Content-Type": "application/json"},
            timeout=30,
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"webhook 请求失败（{type(exc).__name__}）") from None

    if not 200 <= response.status_code < 300:
        raise RuntimeError(f"webhook 返回 HTTP {response.status_code}")
    try:
        result = response.json()
    except ValueError:
        raise RuntimeError("webhook 响应不是有效 JSON") from None
    code = result.get("code", result.get("StatusCode")) if isinstance(result, dict) else None
    if type(code) is not int:
        raise RuntimeError("webhook 响应缺少有效的业务状态码")
    if code != 0:
        raise FeishuRejected(code, response.headers.get("Retry-After"))
    return result


# 获准发送后调用。卡片可直接传入 report_payload(title, markdown)。
payload = {"msg_type": "text", "content": {"text": "飞书机器人测试消息"}}
post_feishu(payload, "[HOOK_URL]", secret="[BOT_SECRET]")
```

排查签名时先固定输入值，只验证 `timestamp`、`secret`、HMAC key 和请求体字段位置；确认签名正确后再接入业务逻辑。

## 常见错误

| 错误 | 常见原因 | 处理 |
| --- | --- | --- |
| `9499 Bad Request` | 请求体格式错、JSON 不合法、字段位置不对 | 确认 `Content-Type` 和 JSON 结构，获准实发探测时可用最小 text |
| `11232` | 发送频率超限 | 按确认被拒绝的请求做有上限的退避重试 |
| `11310` / `card table number over limit` | 卡片表格超限 | 检查每个 Markdown 组件中的表格数量，减少表格或拆成多张卡 |
| `19024 Key Words Not Found` | 关键词安全策略未命中 | 消息正文或 title 加入配置关键词 |
| `19022 Ip Not Allowed` | 出口 IP 不在白名单 | 查调用机器出口 IP，更新白名单 |
| `19021 sign match fail` | 签名错误、secret 错、timestamp 过期或单位不对 | 用秒级 timestamp；按 HMAC 规则重算 |

## 定时发送与重试

- 单租户单机器人的限额是每分钟 100 次、每秒 5 次。定时报告错开整点和半点，多张卡依次发送。配置为仅发送告警时，无告警就跳过发送。 [飞书自定义机器人使用指南](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot)
- 收到明确拒绝（如业务码 `11232`）后，可做有上限的退避重试。若响应提供可解析的 `Retry-After`，按其要求等待。超过重试时间预算就结束本轮。每次重试重新生成签名。签名、关键词、白名单和格式错误先修正配置再发。
- POST 读取超时后，飞书可能已经接收。将结果记为未知，核对目标群或发送记录后再决定是否补发。定时任务可以按告警 ID 或时间窗口加页码去重，避免整批重发已确认接受的卡片。

## 限制

- 请求体不超过 `20 KB`。
- 不能响应消息。
- 不能自行撤回消息。
- webhook 曾公开暴露时，正式使用前重置 webhook 或至少开启签名校验。
