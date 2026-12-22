# Build the .rpm (Fedora / openSUSE / RHEL family) / 构建 .rpm（Fedora / openSUSE / RHEL 系）

## English

### Building the .rpm (Fedora / openSUSE / RHEL family)

```bash
sudo dnf install -y rpm-build rpmdevtools   # or: zypper in rpm-build
rpmdev-setuptree
cp cubic-omni-2026.12.28-fedora1.tar.gz ~/rpmbuild/SOURCES/
```

`~/rpmbuild/SPECS/cubic-omni.spec`:

```spec
Name:           cubic-omni
Version:        2026.12.28
Release:        1%{?dist}
Summary:        Wizard to create customized Fedora / Ubuntu Live ISOs (Cubic fork)
License:        GPL-3.0-only
URL:            https://github.com/mayloglog/cubic-omni
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
Requires:       python3
Requires:       python3-gobject
Requires:       gtk3
Requires:       gtksourceview4
Requires:       vte2.91
Requires:       policykit-1
Requires:       rsync
Requires:       squashfs-tools
Requires:       xorriso
Requires:       systemd
Requires:       rpm
Requires:       isomd5sum
Requires:       binwalk

%description
Cubic-Omni (Cubic_Omni) is a fork of Cubic supporting Ubuntu/Debian,
Fedora/RHEL and Arch/Manjaro Live ISOs. It supports multi-layout ISO
extraction, chroot based customization and repacking, and it can be
installed next to the upstream cubic package.

%prep
%setup -q

%install
install -d -m 755 %{buildroot}%{_datadir}/%{name}
cp -a usr/share/%{name}/. %{buildroot}%{_datadir}/%{name}/
install -d -m 755 %{buildroot}%{_bindir}
ln -sf %{_datadir}/%{name}/cubic_wizard.py %{buildroot}%{_bindir}/%{name}
install -d -m 755 %{buildroot}%{_datadir}/applications
install -m 644 usr/share/applications/%{name}.desktop %{buildroot}%{_datadir}/applications/
install -d -m 755 %{buildroot}%{_datadir}/polkit-1/actions
install -m 644 usr/share/polkit-1/actions/%{name}.policy %{buildroot}%{_datadir}/polkit-1/actions/
cp -a usr/share/icons %{buildroot}%{_datadir}/
install -d -m 755 %{buildroot}%{_mandir}/man1
install -m 644 usr/share/man/man1/%{name}.1 %{buildroot}%{_mandir}/man1/

%files
%{_bindir}/%{name}
%{_datadir}/%{name}/
%{_datadir}/applications/%{name}.desktop
%{_datadir}/polkit-1/actions/%{name}.policy
%{_datadir}/icons/hicolor/*/apps/%{name}.*
%{_datadir}/icons/hicolor/scalable/status/%{name}-*-symbolic.svg
%{_mandir}/man1/%{name}.1*

%changelog
* Thu Dec 03 2026 maylog <mayloglog@users.noreply.github.com> - 2026.12.28-1
- Kernel selection is written to the loader paths; the volume label, SELinux and the media checksum are corrected automatically
```

Package the source tree (without `debian/`) and build:

```bash
tar -czf ~/rpmbuild/SOURCES/cubic-omni-2026.12.28-fedora1.tar.gz \
    --transform 's,^,cubic-omni-2026.12.28/,' usr README.md
rpmbuild -bb ~/rpmbuild/SPECS/cubic-omni.spec
sudo dnf install ~/rpmbuild/RPMS/noarch/cubic-omni-*.rpm
```

> Cross building on a Debian host is possible as well: `sudo apt install rpm rpm-build binutils`, all other steps are identical.

## 中文

### 构建 .rpm（Fedora / openSUSE / RHEL 系）

```bash
sudo dnf install -y rpm-build rpmdevtools   # 或 zypper in rpm-build
rpmdev-setuptree
cp cubic-omni-2026.12.28-fedora1.tar.gz ~/rpmbuild/SOURCES/
```

`~/rpmbuild/SPECS/cubic-omni.spec`：

```spec
Name:           cubic-omni
Version:        2026.12.28
Release:        1%{?dist}
Summary:        Wizard to create customized Fedora / Ubuntu Live ISOs (Cubic fork)
License:        GPL-3.0-only
URL:            https://github.com/mayloglog/cubic-omni
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
Requires:       python3
Requires:       python3-gobject
Requires:       gtk3
Requires:       gtksourceview4
Requires:       vte2.91
Requires:       policykit-1
Requires:       rsync
Requires:       squashfs-tools
Requires:       xorriso
Requires:       systemd
Requires:       rpm
Requires:       isomd5sum
Requires:       binwalk

%description
Cubic-Omni（Cubic_Omni）是 Cubic 的分支，支持 Ubuntu/Debian、Fedora/RHEL
与 Arch/Manjaro 系 Live ISO 的多布局提取、chroot 定制与重打包，可与上游
cubic 包共存安装。

%prep
%setup -q

%install
install -d -m 755 %{buildroot}%{_datadir}/%{name}
cp -a usr/share/%{name}/. %{buildroot}%{_datadir}/%{name}/
install -d -m 755 %{buildroot}%{_bindir}
ln -sf %{_datadir}/%{name}/cubic_wizard.py %{buildroot}%{_bindir}/%{name}
install -d -m 755 %{buildroot}%{_datadir}/applications
install -m 644 usr/share/applications/%{name}.desktop %{buildroot}%{_datadir}/applications/
install -d -m 755 %{buildroot}%{_datadir}/polkit-1/actions
install -m 644 usr/share/polkit-1/actions/%{name}.policy %{buildroot}%{_datadir}/polkit-1/actions/
cp -a usr/share/icons %{buildroot}%{_datadir}/
install -d -m 755 %{buildroot}%{_mandir}/man1
install -m 644 usr/share/man/man1/%{name}.1 %{buildroot}%{_mandir}/man1/

%files
%{_bindir}/%{name}
%{_datadir}/%{name}/
%{_datadir}/applications/%{name}.desktop
%{_datadir}/polkit-1/actions/%{name}.policy
%{_datadir}/icons/hicolor/*/apps/%{name}.*
%{_datadir}/icons/hicolor/scalable/status/%{name}-*-symbolic.svg
%{_mandir}/man1/%{name}.1*

%changelog
* Thu Dec 03 2026 maylog <mayloglog@users.noreply.github.com> - 2026.12.28-1
- 内核选择写入 loader 路径；卷标/SELinux/媒体校验自动修正
```

打包源码树（去掉 `debian/`）后构建：

```bash
tar -czf ~/rpmbuild/SOURCES/cubic-omni-2026.12.28-fedora1.tar.gz \
    --transform 's,^,cubic-omni-2026.12.28/,' usr README.md
rpmbuild -bb ~/rpmbuild/SPECS/cubic-omni.spec
sudo dnf install ~/rpmbuild/RPMS/noarch/cubic-omni-*.rpm
```

> Debian 宿主机上也可交叉构建：`sudo apt install rpm rpm-build binutils`，其余步骤相同。
