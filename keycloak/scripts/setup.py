"""
Keycloak Dev Setup Script
使用 Admin REST API 创建：
  - Realm: demo
  - Client: demo-app (Authorization Code Flow, confidential)
  - User: testuser / testpass

用法:
  uv run kc-setup
"""

import sys
import requests

# ── 配置 ─────────────────────────────────────────────────────────────────────
KEYCLOAK_URL     = "http://localhost:8080"
ADMIN_USER       = "admin"
ADMIN_PASSWORD   = "admin"

REALM_NAME       = "demo"
CLIENT_ID        = "demo-app"
CLIENT_SECRET    = "demo-app-secret"   # 固定 secret，方便演示脚本直接用
REDIRECT_URI     = "http://localhost:9000/callback"

TEST_USERNAME    = "testuser"
TEST_PASSWORD    = "testpass"
TEST_EMAIL       = "testuser@example.com"
# ─────────────────────────────────────────────────────────────────────────────


def get_admin_token() -> str:
    """用 admin 账号换取 master realm 的管理员 token。"""
    resp = requests.post(
        f"{KEYCLOAK_URL}/realms/master/protocol/openid-connect/token",
        data={
            "grant_type": "password",
            "client_id":  "admin-cli",
            "username":   ADMIN_USER,
            "password":   ADMIN_PASSWORD,
        },
    )
    resp.raise_for_status()
    token = resp.json()["access_token"]
    print("✓ 获取 admin token")
    return token


def create_realm(token: str) -> None:
    """创建 demo realm（幂等：已存在则跳过）。"""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # 检查是否已存在
    check = requests.get(f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}", headers=headers)
    if check.status_code == 200:
        print(f"  realm '{REALM_NAME}' 已存在，跳过创建")
        return

    resp = requests.post(
        f"{KEYCLOAK_URL}/admin/realms",
        headers=headers,
        json={
            "realm":   REALM_NAME,
            "enabled": True,
            "displayName": "Demo Realm",
        },
    )
    resp.raise_for_status()
    print(f"✓ 创建 realm: {REALM_NAME}")


def create_client(token: str) -> None:
    """创建 confidential OIDC client，启用 Authorization Code Flow。"""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # 检查是否已存在
    existing = requests.get(
        f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/clients",
        headers=headers,
        params={"clientId": CLIENT_ID},
    )
    existing.raise_for_status()
    if existing.json():
        print(f"  client '{CLIENT_ID}' 已存在，跳过创建")
        return

    resp = requests.post(
        f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/clients",
        headers=headers,
        json={
            "clientId":               CLIENT_ID,
            "enabled":                True,
            "protocol":               "openid-connect",
            "publicClient":           False,          # confidential client
            "secret":                 CLIENT_SECRET,
            "standardFlowEnabled":    True,           # Authorization Code Flow
            "directAccessGrantsEnabled": True,        # Resource Owner Password（测试用）
            "redirectUris":           [REDIRECT_URI],
            "webOrigins":             ["http://localhost:9000"],
        },
    )
    resp.raise_for_status()
    print(f"✓ 创建 client: {CLIENT_ID}  (secret={CLIENT_SECRET})")


def create_user(token: str) -> None:
    """创建测试用户并设置密码（幂等：已存在则跳过）。"""
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # 检查是否已存在
    existing = requests.get(
        f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/users",
        headers=headers,
        params={"username": TEST_USERNAME, "exact": "true"},
    )
    existing.raise_for_status()
    if existing.json():
        print(f"  user '{TEST_USERNAME}' 已存在，跳过创建")
        return

    # 创建用户
    resp = requests.post(
        f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/users",
        headers=headers,
        json={
            "username":    TEST_USERNAME,
            "email":       TEST_EMAIL,
            "enabled":     True,
            "emailVerified": True,
        },
    )
    resp.raise_for_status()
    user_id = resp.headers["Location"].rsplit("/", 1)[-1]

    # 设置密码
    resp2 = requests.put(
        f"{KEYCLOAK_URL}/admin/realms/{REALM_NAME}/users/{user_id}/reset-password",
        headers=headers,
        json={"type": "password", "value": TEST_PASSWORD, "temporary": False},
    )
    resp2.raise_for_status()
    print(f"✓ 创建用户: {TEST_USERNAME} / {TEST_PASSWORD}  (id={user_id})")


def print_summary() -> None:
    print()
    print("═" * 60)
    print("  Keycloak Demo 环境已就绪")
    print("═" * 60)
    print(f"  Realm          : {REALM_NAME}")
    print(f"  Client ID      : {CLIENT_ID}")
    print(f"  Client Secret  : {CLIENT_SECRET}")
    print(f"  Redirect URI   : {REDIRECT_URI}")
    print(f"  Test User      : {TEST_USERNAME} / {TEST_PASSWORD}")
    print()
    print("  Discovery URL  :")
    print(f"    {KEYCLOAK_URL}/realms/{REALM_NAME}/.well-known/openid-configuration")
    print()
    print("  接下来运行:")
    print("    uv run kc-oidc")
    print("═" * 60)


def main() -> None:
    print(f"连接 Keycloak: {KEYCLOAK_URL}")
    try:
        token = get_admin_token()
        create_realm(token)
        create_client(token)
        create_user(token)
        print_summary()
    except requests.HTTPError as e:
        print(f"\n✗ HTTP 错误: {e.response.status_code} {e.response.text}", file=sys.stderr)
        sys.exit(1)
    except requests.ConnectionError:
        print(f"\n✗ 无法连接到 {KEYCLOAK_URL}，请先启动 Keycloak", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
