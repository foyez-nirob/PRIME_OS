#!/usr/bin/env bash
# ==============================================================================
# PRIME OS — Standalone macOS Application Packaging Script
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}"

export PYINSTALLER_CONFIG_DIR="${PYINSTALLER_CONFIG_DIR:-/tmp/pyinstaller}"
mkdir -p "${PYINSTALLER_CONFIG_DIR}"

PYTHON="${PROJECT_ROOT}/.venv/bin/python3"
PYINSTALLER="${PROJECT_ROOT}/.venv/bin/pyinstaller"
PYTEST="${PROJECT_ROOT}/.venv/bin/pytest"

if [[ ! -x "${PYTHON}" ]]; then
    echo "[-] Error: Virtual environment python not found at ${PYTHON}"
    exit 1
fi

echo "[+] Running automated tests before packaging..."
"${PYTEST}" -q

echo "[+] Cleaning previous build artifacts..."
rm -rf build/ dist/

echo "[+] Building PRIME OS.app with PyInstaller..."
"${PYINSTALLER}" prime_os.spec --clean --noconfirm

APP_PATH="dist/PRIME OS.app"
if [[ ! -d "${APP_PATH}" ]]; then
    echo "[-] Error: Build failed — ${APP_PATH} not generated."
    exit 1
fi

if command -v codesign &>/dev/null; then
    codesign --force --deep --sign - "${APP_PATH}" || true
fi

ZIP_NAME="PRIME-OS-v1.0-macOS.zip"
echo "[+] Creating ${ZIP_NAME}..."
(cd dist && zip -r -q -y "${ZIP_NAME}" "PRIME OS.app")

echo "[+] Build complete: ${PROJECT_ROOT}/${APP_PATH}"
