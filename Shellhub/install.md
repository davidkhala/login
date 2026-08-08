# Agent install
Auto-detect (default)
```
curl -sSf https://cloud.shellhub.io/install.sh | TENANT_ID=3780fa70-a1d2-4c31-b5cf-eb6ce2d77a2a SERVER_ADDRESS=https://cloud.shellhub.io sh
```
- If Docker is detected, it must be rootful Docker. [known issue](https://github.com/shellhub-io/shellhub/issues/4634)

Standalone (recommended)
```
curl -sSf https://cloud.shellhub.io/install.sh | INSTALL_METHOD=standalone TENANT_ID=3780fa70-a1d2-4c31-b5cf-eb6ce2d77a2a SERVER_ADDRESS=https://cloud.shellhub.io sh
```