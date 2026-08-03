"""
最小化 OIDC 客户端演示 — Authorization Code Flow
─────────────────────────────────────────────────
流程：
  1. 打开浏览器 → Keycloak 登录页
  2. 用户登录后 Keycloak 把 code 回调到本地 http://localhost:9000/callback
  3. 本脚本内置的一次性 HTTP server 接收 code
  4. 用 code 换取 access_token / id_token / refresh_token
  5. 用 access_token 请求 userinfo 端点
  6. 打印所有结果

用法:
  uv run kc-oidc
"""

import json
import secrets
import sys
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

import requests

# ── 配置（与 setup.py 保持一致）────────────────────────────────────────────
KEYCLOAK_URL   = "http://localhost:8080"
REALM          = "demo"
CLIENT_ID      = "demo-app"
CLIENT_SECRET  = "demo-app-secret"
REDIRECT_URI   = "http://localhost:9000/callback"
CALLBACK_PORT  = 9000
# ─────────────────────────────────────────────────────────────────────────────

BASE_URL = f"{KEYCLOAK_URL}/realms/{REALM}/protocol/openid-connect"


def discover() -> dict:
    """从 discovery endpoint 获取各端点 URL。"""
    url = f"{KEYCLOAK_URL}/realms/{REALM}/.well-known/openid-configuration"
    resp = requests.get(url)
    resp.raise_for_status()
    cfg = resp.json()
    print(f"✓ Discovery 成功: {url}")
    return cfg


def build_auth_url(discovery: dict, state: str, nonce: str) -> str:
    """构造 Authorization Code Flow 的跳转 URL。"""
    params = {
        "response_type": "code",
        "client_id":     CLIENT_ID,
        "redirect_uri":  REDIRECT_URI,
        "scope":         "openid profile email",
        "state":         state,
        "nonce":         nonce,
    }
    return discovery["authorization_endpoint"] + "?" + urllib.parse.urlencode(params)


def wait_for_callback() -> dict[str, str]:
    """
    启动一次性本地 HTTP server，等待 Keycloak 回调，
    返回 query 参数字典（含 code、state）。
    """
    result: dict = {}
    ready = threading.Event()

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # 解析 query string
            parsed = urllib.parse.urlparse(self.path)
            params = dict(urllib.parse.parse_qsl(parsed.query))
            result.update(params)

            # 返回一个简单的成功页面，然后关闭服务器
            body = (
                b"<html><body style='font-family:sans-serif;padding:2rem'>"
                b"<h2>Login successful</h2>"
                b"<p>Authorization code received. You can close this tab.</p>"
                b"</body></html>"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

            # 通知主线程
            ready.set()

        def log_message(self, format, *args):  # noqa: A002
            pass  # 静默 access log

    server = HTTPServer(("127.0.0.1", CALLBACK_PORT), _Handler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    print(f"  本地回调服务器已启动: http://localhost:{CALLBACK_PORT}/callback")
    ready.wait(timeout=120)
    server.shutdown()
    return result


def exchange_code(discovery: dict, code: str) -> dict:
    """用 authorization code 换取 token set。"""
    resp = requests.post(
        discovery["token_endpoint"],
        data={
            "grant_type":   "authorization_code",
            "code":         code,
            "redirect_uri": REDIRECT_URI,
            "client_id":    CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
    )
    resp.raise_for_status()
    tokens = resp.json()
    print("✓ Token 交换成功")
    return tokens


def get_userinfo(discovery: dict, access_token: str) -> dict:
    """用 access_token 请求 userinfo 端点。"""
    resp = requests.get(
        discovery["userinfo_endpoint"],
        headers={"Authorization": f"Bearer {access_token}"},
    )
    resp.raise_for_status()
    info = resp.json()
    print("✓ UserInfo 获取成功")
    return info


def decode_jwt_payload(token: str) -> dict:
    """不验签，仅 base64 解码 JWT payload（演示用）。"""
    import base64
    payload_b64 = token.split(".")[1]
    # 补齐 padding
    payload_b64 += "=" * (-len(payload_b64) % 4)
    return json.loads(base64.urlsafe_b64decode(payload_b64))


def print_section(title: str, data: dict) -> None:
    width = 60
    print()
    print("┌" + "─" * (width - 2) + "┐")
    print(f"│  {title:<{width - 4}}│")
    print("├" + "─" * (width - 2) + "┤")
    for k, v in data.items():
        # 截断超长值
        v_str = str(v)
        if len(v_str) > 46:
            v_str = v_str[:43] + "..."
        print(f"│  {k:<20} {v_str:<{width - 24}}│")
    print("└" + "─" * (width - 2) + "┘")


def main() -> None:
    print("=" * 60)
    print("  OIDC Authorization Code Flow 演示")
    print("=" * 60)

    # 1. Discovery
    discovery = discover()

    # 2. 生成随机 state / nonce 防止 CSRF 和 replay 攻击
    state = secrets.token_urlsafe(16)
    nonce = secrets.token_urlsafe(16)

    # 3. 构造授权 URL 并打开浏览器
    auth_url = build_auth_url(discovery, state, nonce)
    print(f"\n→ 正在打开浏览器，请用 testuser / testpass 登录...")
    print(f"  授权 URL: {auth_url[:80]}...")
    webbrowser.open(auth_url)

    # 4. 等待回调
    print("\n⏳ 等待 Keycloak 回调（最多 120 秒）...")
    callback_params = wait_for_callback()

    if "error" in callback_params:
        print(f"\n✗ 授权失败: {callback_params}", file=sys.stderr)
        sys.exit(1)

    # 验证 state
    if callback_params.get("state") != state:
        print("\n✗ state 不匹配，可能存在 CSRF 攻击", file=sys.stderr)
        sys.exit(1)

    code = callback_params["code"]
    print(f"✓ 收到 code: {code[:20]}...")

    # 5. Code → Token
    tokens = exchange_code(discovery, code)

    # 6. UserInfo
    userinfo = get_userinfo(discovery, tokens["access_token"])

    # 7. 打印结果
    print_section("UserInfo", userinfo)

    id_token_payload = decode_jwt_payload(tokens["id_token"])
    print_section("ID Token (payload)", {
        k: id_token_payload[k]
        for k in ("sub", "iss", "aud", "exp", "iat", "nonce", "email", "preferred_username")
        if k in id_token_payload
    })

    access_token_payload = decode_jwt_payload(tokens["access_token"])
    print_section("Access Token (payload, 关键字段)", {
        k: access_token_payload[k]
        for k in ("sub", "iss", "exp", "iat", "scope", "preferred_username", "realm_access")
        if k in access_token_payload
    })

    print_section("Token 概览", {
        "token_type":    tokens.get("token_type"),
        "expires_in":    f"{tokens.get('expires_in')}s",
        "refresh_token": "✓ 已获取" if tokens.get("refresh_token") else "✗ 未获取",
        "id_token":      "✓ 已获取" if tokens.get("id_token") else "✗ 未获取",
        "scope":         tokens.get("scope"),
    })

    print("\n✓ OIDC 流程完整演示完毕\n")


if __name__ == "__main__":
    main()
