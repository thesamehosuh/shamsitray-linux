#!/usr/bin/env bash
set -euo pipefail

# ShamsiTray Linux one-line installer:
#   curl -fsSL https://raw.githubusercontent.com/thesamehosuh/shamsitray-linux/main/packaging/bootstrap.sh | bash
REPO="thesamehosuh/shamsitray-linux"
API_URL="https://api.github.com/repos/${REPO}/releases/latest"

for cmd in curl tar python3; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Error: '$cmd' is required to run the bootstrap installer." >&2
        exit 1
    fi
done

TMP_DIR="$(mktemp -d /tmp/shamsitray-bootstrap-XXXXXX)"
trap 'rm -rf "${TMP_DIR}"' EXIT

echo "==> Fetching latest ShamsiTray Linux release metadata..."
RELEASE_JSON="${TMP_DIR}/release.json"
curl -fsSL -H "Accept: application/vnd.github+json" "${API_URL}" -o "${RELEASE_JSON}"

read -r TAG TAR_NAME TAR_URL SUMS_URL < <(
    python3 - "${RELEASE_JSON}" <<'PYEOF'
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
tag = data.get("tag_name", "")
tar_name = tar_url = sums_url = ""
for asset in data.get("assets", []):
    name = asset.get("name", "")
    url = asset.get("browser_download_url", "")
    if name.startswith("ShamsiTrayLinux") and name.endswith(".tar.gz"):
        tar_name, tar_url = name, url
    elif name == "SHA256SUMS.txt":
        sums_url = url
if not tar_url:
    sys.exit(1)
print(tag, tar_name, tar_url, sums_url or "-")
PYEOF
)

echo "==> Downloading ${TAR_NAME} (${TAG})..."
TAR_PATH="${TMP_DIR}/${TAR_NAME}"
curl -fsSL "${TAR_URL}" -o "${TAR_PATH}"

if [ "${SUMS_URL}" != "-" ]; then
    echo "==> Verifying SHA-256 checksum..."
    SUMS_PATH="${TMP_DIR}/SHA256SUMS.txt"
    curl -fsSL "${SUMS_URL}" -o "${SUMS_PATH}"
    expected_sha="$(awk -v f="${TAR_NAME}" '$2 == f || $2 == "*"f {print $1; exit}' "${SUMS_PATH}")"
    if [ -n "${expected_sha}" ]; then
        actual_sha="$(sha256sum "${TAR_PATH}" | awk '{print $1}')"
        if [ "${expected_sha}" != "${actual_sha}" ]; then
            echo "Error: SHA-256 checksum mismatch for ${TAR_NAME}!" >&2
            exit 1
        fi
    fi
fi

echo "==> Extracting ${TAR_NAME}..."
tar -xzf "${TAR_PATH}" -C "${TMP_DIR}"

INSTALL_SH="$(find "${TMP_DIR}" -maxdepth 3 -path '*/packaging/install.sh' -print -quit)"
if [ -z "${INSTALL_SH}" ]; then
    echo "Error: packaging/install.sh not found in release archive." >&2
    exit 1
fi

bash "${INSTALL_SH}" "$@"
