# Keycloak
contributed by RedHat

## Dev 环境

使用 Docker Compose 在本地启动单节点 Keycloak（开发模式，HTTP）。

```bash
docker compose -f keycloak/docker/dev/compose.yaml up -d
```


## OIDC 演示（Python）

### 文件说明

setup.py: 用 Admin REST API 自动创建 Realm / Client / User

| 创建的资源 | 值 |
|---|---|
| Realm | `demo` |
| Client ID | `demo-app` |
| Client Secret | `demo-app-secret` |
| Redirect URI | `http://localhost:9000/callback` |
| 测试用户 | `testuser / testpass` |

oidc_demo.py: Authorization Code Flow demo
```
oidc_demo.py
        │
        ├─ 1. 读取 discovery endpoint
        │      http://localhost:8080/realms/demo/.well-known/openid-configuration
        │
        ├─ 2. 构造 Authorization URL，打开浏览器
        │      用 testuser / testpass 登录
        │
        ├─ 3. 本地启动一次性 HTTP server (port 9000) 接收 code 回调
        │
        ├─ 4. 用 code 换取 access_token / id_token / refresh_token
        │
        ├─ 5. 用 access_token 请求 userinfo 端点
        │
        └─ 6. 打印 UserInfo、ID Token payload、Access Token payload
```


### 快速开始

```bash
cd keycloak/scripts

# 1. 同步依赖（首次运行自动创建 .venv）
uv sync

# 2. 创建 Realm / Client / User（幂等，可重复执行）
uv run kc-setup

# 3. 运行 OIDC 演示（会自动打开浏览器）
uv run kc-oidc
```