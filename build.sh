#!/bin/bash
# Build 黑傑克模擬器.app
set -e
cd "$(dirname "$0")"

echo "📦 安裝 PyInstaller..."
pip3 install pyinstaller --quiet

echo "🔨 打包中（首次需 5–10 分鐘，請稍候）..."
pyinstaller blackjack.spec --clean --noconfirm

echo ""
echo "✅ 完成！"
echo ""
echo "   執行檔：$(pwd)/dist/黑傑克模擬器.app"
echo ""
echo "   👉 直接雙擊 .app 即可開啟（Safari/Chrome 會自動彈出）"
echo "   👉 可拖進 /Applications 資料夾永久使用"
echo ""
echo "📦 壓成 zip 方便分享："
echo "   cd dist && zip -r '黑傑克模擬器.zip' '黑傑克模擬器.app'"
