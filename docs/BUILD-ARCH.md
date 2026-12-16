# Build the Arch family package (Arch / Manjaro / EndeavourOS) / 构建 Arch 系包（Arch / Manjaro / EndeavourOS）

## English

### Building the Arch family package (Arch / Manjaro / EndeavourOS)

```bash
sudo pacman -S --needed base-devel git
```

`PKGBUILD`:

```bash
pkgname=cubic-fedora
pkgver=2026.12.28
pkgrel=1
pkgdesc='Wizard to create customized Fedora / Ubuntu Live ISOs (Cubic fork)'
arch=('any')
url='https://github.com/mayloglog/cubic_fedora'
license=('GPL3')
depends=('python' 'python-gobject' 'gtk3' 'gtksourceview4' 'vte3'
         'polkit' 'rsync' 'squashfs-tools' 'libisoburn' 'systemd' 'rpm')
makedepends=()
optdepends=('isomd5sum: Fedora media-check support')
source=("git+${url}.git#branch=main")
sha256sums=('SKIP')

package() {
  cd "$srcdir"
  install -d -m 755 "$pkgdir/usr/share/$pkgname"
  cp -a usr/share/$pkgname/. "$pkgdir/usr/share/$pkgname/"
  install -d -m 755 "$pkgdir/usr/bin"
  ln -sf /usr/share/$pkgname/cubic_wizard.py "$pkgdir/usr/bin/$pkgname"
  install -d -m 755 "$pkgdir/usr/share/applications"
  install -m 644 usr/share/applications/$pkgname.desktop "$pkgdir/usr/share/applications/"
  install -d -m 755 "$pkgdir/usr/share/polkit-1/actions"
  install -m 644 usr/share/polkit-1/actions/$pkgname.policy "$pkgdir/usr/share/polkit-1/actions/"
  cp -a usr/share/icons "$pkgdir/usr/share/"
  install -d -m 755 "$pkgdir/usr/share/man/man1"
  install -m 644 usr/share/man/man1/$pkgname.1 "$pkgdir/usr/share/man/man1/"
}
```

```bash
makepkg -si
```

> The official Arch repositories do not provide `isomd5sum` (the `implantisomd5` tool used for the media check); when it is missing the program skips that step and shows a hint, which does not affect ISO generation.

## 中文

### 构建 Arch 系包（Arch / Manjaro / EndeavourOS）

```bash
sudo pacman -S --needed base-devel git
```

`PKGBUILD`：

```bash
pkgname=cubic-fedora
pkgver=2026.12.28
pkgrel=1
pkgdesc='Wizard to create customized Fedora / Ubuntu Live ISOs (Cubic fork)'
arch=('any')
url='https://github.com/mayloglog/cubic_fedora'
license=('GPL3')
depends=('python' 'python-gobject' 'gtk3' 'gtksourceview4' 'vte3'
         'polkit' 'rsync' 'squashfs-tools' 'libisoburn' 'systemd' 'rpm')
makedepends=()
optdepends=('isomd5sum: Fedora media-check support')
source=("git+${url}.git#branch=main")
sha256sums=('SKIP')

package() {
  cd "$srcdir"
  install -d -m 755 "$pkgdir/usr/share/$pkgname"
  cp -a usr/share/$pkgname/. "$pkgdir/usr/share/$pkgname/"
  install -d -m 755 "$pkgdir/usr/bin"
  ln -sf /usr/share/$pkgname/cubic_wizard.py "$pkgdir/usr/bin/$pkgname"
  install -d -m 755 "$pkgdir/usr/share/applications"
  install -m 644 usr/share/applications/$pkgname.desktop "$pkgdir/usr/share/applications/"
  install -d -m 755 "$pkgdir/usr/share/polkit-1/actions"
  install -m 644 usr/share/polkit-1/actions/$pkgname.policy "$pkgdir/usr/share/polkit-1/actions/"
  cp -a usr/share/icons "$pkgdir/usr/share/"
  install -d -m 755 "$pkgdir/usr/share/man/man1"
  install -m 644 usr/share/man/man1/$pkgname.1 "$pkgdir/usr/share/man/man1/"
}
```

```bash
makepkg -si
```

> Arch 官方仓库无 `isomd5sum`（媒体检查用的 `implantisomd5`）；缺失时程序会自动跳过并给出提示，不影响生成 ISO。
