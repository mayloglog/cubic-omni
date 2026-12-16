# Cubic-Fedora Build Documentation / Cubic-Fedora 构建文档

## English

This documentation describes how to build Cubic-Fedora packages from source.
The GitHub Actions workflows in `.github/workflows/` build the same packages
automatically for each platform.

- [Build the .deb (Debian / Ubuntu)](BUILD-DEB.md) — `dpkg-buildpackage`
- [Build the .rpm (Fedora / RHEL / openSUSE)](BUILD-RPM.md) — `rpmbuild`
- [Build the Arch package (Arch / Manjaro / EndeavourOS)](BUILD-ARCH.md) — `makepkg`

See also the [English README](../README.md).

## 中文

本文档说明如何从源码构建 Cubic-Fedora 安装包。`.github/workflows/` 中的
GitHub Actions 工作流会自动为每个平台构建相同的包。

- [构建 .deb（Debian / Ubuntu 系）](BUILD-DEB.md) — `dpkg-buildpackage`
- [构建 .rpm（Fedora / RHEL / openSUSE 系）](BUILD-RPM.md) — `rpmbuild`
- [构建 Arch 系包（Arch / Manjaro / EndeavourOS）](BUILD-ARCH.md) — `makepkg`

另见 [中文 README](README.zh-CN.md) 与 [本机开发踩坑记录](PITFALLS.zh-CN.md)。
