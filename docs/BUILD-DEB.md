# Build the .deb (Debian / Ubuntu family) / 构建 .deb（Debian / Ubuntu 系）

## English

### Building the .deb (Debian / Ubuntu family)

```bash
sudo apt install debhelper dh-python python3-all
dpkg-buildpackage -us -uc -b
sudo apt install ../cubic-fedora_*.deb     # the rpm dependency is pulled in automatically
```

The result is an `Architecture: all` package; it does not overwrite the official `cubic` package, so both can coexist. To uninstall it: `sudo apt remove cubic-fedora`.

## 中文

### 构建 .deb（Debian / Ubuntu 系）

```bash
sudo apt install debhelper dh-python python3-all
dpkg-buildpackage -us -uc -b
sudo apt install ../cubic-fedora_*.deb     # 会自动补齐 rpm 等依赖
```

生成的是 `Architecture: all` 包；与已安装的官方 `cubic` 互不覆盖，可共存。卸载：`sudo apt remove cubic-fedora`。
