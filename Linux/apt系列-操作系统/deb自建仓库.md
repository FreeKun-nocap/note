```
apt install -y reprepro
REPO=/opt/repo/
DISTRIBUTION=$(lsb_release -s -c)
mkdir -p $REPO/conf
cat <<EOF > $REPO/conf/distributions
Codename: $DISTRIBUTION
Suite: stable
Components: main
Architectures: amd64
Description: debian pentastor package repo

EOF
reprepro -b $REPO -C main --ignore=undefinedtarget --ignore=wrongdistribution includedeb $DISTRIBUTION $PKG
```

- Origin 和 Label 是仓库的标识信息。
- Codename 是发行版的代号，例如 buster、bullseye。
- Architectures 是支持的架构，例如 amd64、i386、source。
- Components 是仓库的组件，例如 main、contrib、non-free。
- Description 是仓库的描述信息。
- SignWith 设置为 KEYID 以启用仓库签名（需要 GPG 密钥）

```
echo "deb [trusted=yes] file:$REPO bullseye main" >> /etc/apt/sources.list
```
