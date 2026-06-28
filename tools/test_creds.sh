#!/bin/bash
# 直接调用 docker-credential helpers 看哪个能拿到凭证
printf 'kkkk\n' | sudo -S bash << 'INNER'
echo '=== desktop helper ==='
echo '{"ServerURL":"https://index.docker.io/v1/"}' | /Applications/Docker.app/Contents/Resources/bin/docker-credential-desktop get 2>&1
echo "EXIT=$?"

echo ''
echo '=== osxkeychain helper ==='
echo '{"ServerURL":"https://index.docker.io/v1/"}' | /Applications/Docker.app/Contents/Resources/bin/docker-credential-osxkeychain get 2>&1
echo "EXIT=$?"

echo ''
echo '=== try keychain unlock first then desktop ==='
security unlock-keychain -p kkkk ~/Library/Keychains/login.keychain-db 2>&1
echo '{"ServerURL":"https://index.docker.io/v1/"}' | /Applications/Docker.app/Contents/Resources/bin/docker-credential-desktop get 2>&1
echo "EXIT=$?"
INNER