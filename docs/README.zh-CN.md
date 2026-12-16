# Cubic-Fedora 中文文档

> 语言：[English](../README.md) | **中文**

**Cubic-Fedora**（Cubic_fedora）是 [Cubic — Custom Ubuntu ISO Creator](https://github.com/PJ-Singh-001/Cubic) 的一个分支（fork），由 [maylog](https://github.com/mayloglog/cubic_fedora) 维护。

Cubic 原版由 PJ Singh 开发，用于定制基于 Ubuntu/Debian 的 Live ISO。Cubic-Fedora 在保留原版全部能力的基础上，扩展了对 **Fedora 系与 Arch 系发行版 Live ISO** 的支持（Fedora/RHEL 与 Arch/Manjaro 的 archiso 镜像），并做了包名与界面品牌化处理，可与原版 `cubic` 并存安装。

> 致谢：本项目基于 PJ Singh 的 [Cubic](https://github.com/PJ-Singh-001/Cubic)（GPL-3.0），感谢原作者及社区的持续工作。

### 主要改动

#### 1. Fedora 系 Live ISO 支持

Cubic 原版仅支持 Debian 系（casper）布局。Fedora 的 Live 镜像使用 dracut dmsquash-live 体系，根文件系统存在多种不同的组织方式。Cubic-Fedora 引入“发行版家族（distro_family）”概念（`debian` / `fedora` / `arch`）：家族由用户在 Project 页显式选择，并按镜像真实格式自动分派处理：

| 源镜像格式（自动识别） | 提取方式 | 生成阶段 |
|---|---|---|
| squashfs 直接含根目录树（Debian 系） | unsquashfs 到 custom-root | mksquashfs 重打包 |
| archiso 布局的 `airootfs.sfs`（Arch / Manjaro） | unsquashfs 到 custom-root | mksquashfs 重打包并重算 `airootfs.sha512` |
| squashfs 内嵌 ext4 根镜像（`LiveOS/ext3fs.img` / `rootfs.img`，Fedora 经典） | 解包到 staging，内嵌 ext4 镜像以读写方式挂载到 custom-root | 卸载 → 从 staging 重新 mksquashfs |
| **EROFS 镜像内嵌 ext4 根镜像**（新版 Fedora） | 只读挂载 EROFS → 拷贝到 staging → 内嵌镜像读写挂载 | 同上 |
| **EROFS / squashfs 直接含根目录树**（Fedora 45 等新版布局） | 直接复制目录树到 custom-root（不挂载） | mksquashfs 重打包 |
| 裸 ext2/3/4 根镜像 | 拷贝到 staging 后读写挂载 | 原样回写（保持格式） |

其它适配：

- 引导目录探测支持 `images/pxeboot`、`isolinux`、`boot`，内核文件支持 `vmlinuz0`、`vmlinuz-*`、`initrd0.img`、`initramfs-*`
- 内核版本号解析兼容 Fedora 后缀（如 `6.12.4-300.fc45.x86_64`），并保留完整发布号，使 dracut 能找到对应的 `/lib/modules` 目录
- 软件包清单查询按家族使用 `rpm --root`（Fedora 系）或 `dpkg-query`（Debian 系）
- 软件包页对 Fedora 系同样可用（不再因为缺少 Debian 安装器清单而被跳过）。移除清单保存为 Kickstart 排除片段（`%packages -pkg`）：带 Anaconda 的安装盘在安装时生效；纯 live 系统盘（无 Anaconda）则在生成阶段用 `dnf remove` 直接从 live 根文件系统移除，再压缩
- 生成时自动修正引导参数：SELinux 强制模式改为宽容（`enforcing=0`，Debian 宿主机无法保留 ext4 扩展属性中的 SELinux 标签，否则 PID1 因 Permission denied 中止）；自动移除 `rd.live.check` 避免误判媒体损坏；均幂等，不影响用户自定义参数
- 生成后自动植入媒体检查 MD5（`implantisomd5`）：Fedora live 默认引导项是 "Test this media"（`rd.live.check`），依赖嵌入 ISO 的校验区；仅重新压缩内容而不更新校验会导致校验失败 halt，本版本自动生成后重新植入
- 生成阶段自动纠正卷标：扫描引导配置中实际引用的 `root=live:CDLABEL/LABEL` 标签，将自定义卷标自动对齐（ESP 镜像 efiboot.img 内嵌的配置无法改写，因此以配置为准）。该处理覆盖所有通过 live root 启动的镜像（包括 dracut 驱动的 Debian 系镜像）；无 live root 的镜像保留原卷标
- initramfs 支持 Zstandard（zstd）压缩格式
- **内核选择对 Fedora 生效**：生成时把选定的 vmlinuz / initramfs 覆盖写入引导配置实际引用的 loader 路径（如 `/boot/x86_64/loader/linux|initrd`、`/images/pxeboot/vmlinuz|initrd.img`），路径不变 → BIOS 与 UEFI（含 efiboot.img 内嵌配置）都指向替换后的文件
- **手动选择 ISO 内核或 chroot 内核**：Options → Kernel 页新增来源切换与“Refresh list”；可分别查看原始 ISO 与 chroot `/boot` 中找到的内核，并独立记住每个来源的选择。扫描 Fedora ISO 时会解析引导配置中 `linux`/`initrd` 等非常规文件名（如 `/boot/x86_64/loader/linux`），并支持 isolinux 的 `initrd=initrd.img` 相对路径
- **Live initramfs 自动重建与校验**：对于引导配置中使用 `root=live:...` 的所有镜像（Fedora 系，以及 Ubuntu-Mini 这类 dracut 驱动的 Debian 系镜像），选择 chroot 内核生成时，Cubic 会先在 chroot 内用 dracut 重建带 `dmsquash-live livenet` 的 live initramfs，再复制到 ISO；重建前会用 vmlinuz 文件名还原完整内核发布号（如 `7.3.4-300.fc45.x86_64`）并确认 `/lib/modules` 中存在对应目录，dracut 失败不再被误报为成功。写入后还会直接解析 gzip/xz/bzip2/zstd/lz4 压缩的 cpio，确认每个 initrd 都含 `dmsquash-live`，不含就中止生成并给出修复命令，避免产出停在 dracut 的 ISO。无 `root=live:` 的镜像（标准 casper/initramfs-tools）保持原有行为
- **GitHub Actions**：打包流程已拆分为三个独立工作流：`.github/workflows/build-deb.yml`（Debian/Ubuntu 的 `.deb`）、`.github/workflows/build-rpm.yml`（Fedora/RHEL/openSUSE 的 `.rpm`）、`.github/workflows/build-arch.yml`（Arch 的 `.pkg.tar.zst`）。每个工作流都会在 push、pull request 和 tag 时运行，也可以手动点击 **Run workflow** 单独触发，并上传各自的 artifact。RPM spec 与 `PKGBUILD` 以模板形式放在 `packaging/`。每个工作流都会关闭 symlink checkout，并校验 `usr/bin/cubic-fedora` 是普通的可执行 Python 脚本，因此即使该文件的 git 模式被误提交为 `120000` 也能正常构建。要彻底修复仓库，请依次执行 `git rm --cached usr/bin/cubic-fedora`、`git add usr/bin/cubic-fedora`、`git update-index --chmod=+x usr/bin/cubic-fedora`，提交并推送
- **快速生成模式**：使用 live root 的镜像即使勾选“复用已压缩的 Linux 文件系统”，仍会应用所选内核到引导文件；但 squashfs 内的 `/usr/lib/modules` 仍是旧内核模块树，要得到完整可用的 ISO 请走正常生成流程
- 引导目录未识别（如 UKI 镜像）时保留原始引导文件与配置，不做改写
- 宿主机 SELinux 处于 Enforcing 时，进入 chroot 前自动切换 Permissive、退出后恢复
- 全部长时命令（rsync / unsquashfs / mksquashfs 等）显式指定工作目录，免疫启动目录被卸载导致的 `getcwd()` 失败

#### 2. Arch 系 Live ISO 支持（archiso / Arch Linux / Manjaro）

`arch` 家族覆盖 Arch Linux、Manjaro 及其他基于 archiso 的镜像。家族由用户在 Project 页下拉框显式选择（`Debian / Ubuntu`、`Fedora / RHEL`、`Arch / Manjaro`），并保存到项目配置中，不再根据 ISO 名称或目录布局猜测。

- 自动识别 archiso 布局：`arch/x86_64/airootfs.sfs`（xz 压缩的 squashfs，直接包含 root 根目录树）、`arch/boot/x86_64/vmlinuz` 与 `initramfs.img`（固定文件名、无版本后缀），以及 `boot/<uuid>.uuid` 标记文件和 `archisobasedir=arch archisosearchuuid=<uuid>` 引导参数；同时接受 `airootfs.img` 作为 rootfs 备用文件名
- 已安装包离线读取 `var/lib/pacman/local/*/desc`（`%NAME%` / `%VERSION%`），无需运行 `pacman` 或联网，Packages 页对 Arch 镜像同样可用
- 包移除清单写入 custom disk 根目录的 `arch-packages-remove.txt` 片段（`%packages`、`-包名`、`%end`），压缩前用 `pacman -R --noconfirm --nodeps` 从 live 根文件系统移除选中包
- 内核选择写入 archiso 固定的引导路径；不会添加 Debian casper 的 `boot=` 参数，因为 archiso 使用 `archisobasedir=`
- 重打包 squashfs 后自动重算 `airootfs.sha512`，否则 archiso 启动时的校验会失败
- 修改卷标时会同步重命名 `boot/<uuid>.uuid` 标记文件，并改写 GRUB 与 syslinux 配置中的 `archisosearchuuid=`；引导配置扫描覆盖 `syslinux` 与 `arch/boot`
- 已在远程测试机用 Manjaro Base ISO 验证：布局识别、674 个离线 pacman 包、校验和重算与配置改写均正确；完整 Generate 出新 ISO 并在桌面环境启动仍需图形界面下实测
- Manjaro 官方 `manjaro-tools-iso` ISO 使用四层 squashfs（`rootfs.sfs`、`desktopfs.sfs`、`mhwdfs.sfs`、`livefs.sfs`），按 `livefs:mhwdfs:desktopfs:rootfs` 叠加。Cubic-Fedora 会把四层合并成一个完整的根文件系统，只回写为单个 `rootfs.sfs`，并移除其余三层。ISO 原有的 initramfs 和 grub 配置保持不变（miso hook 只挂载存在的 sfs，单镜像仍可启动），只重算 `rootfs.md5`。在 chroot 中升级的内核可在 Kernel 页选择，并写入固定启动名 `vmlinuz-x86_64` / `initramfs-x86_64.img`；引导处理扫描 `boot/grub`，保持 `misobasedir=`，并把 `misolabel=` 与选定卷标同步

#### 3. 与原版 cubic 并存安装

- 包名 `cubic-fedora`，安装路径 `/usr/share/cubic-fedora/`，命令 `/usr/bin/cubic-fedora`
- polkit 策略、desktop 文件、man 页、bash 补全、图标全部独立命名（action id 前缀 `cubic-fedora.`）
- 应用配置目录独立（`~/.config/cubic-fedora/`）

#### 4. 界面与本地化

- 所有可见文本品牌化为 **Cubic-Fedora**，"Ubuntu" 相关文案改为 "Fedora"
- 新增轻量 i18n 机制：翻译以**明文**存储于 `cubic/i18n/zh_CN.txt`（`原文 = 译文`，一行一条），可手动编辑，无需编译
- 界面默认英文；`···` 菜单 → "Switch Language / 切换语言" 即时切换中英文（双向映射）
- About 对话框更新为 fork 仓库与作者信息（原作者 PJ Singh 一并致谢）

#### 5. 稳定性改进

- 提取进度实时可见：unsquashfs 百分比 + rsync 百分比 + 每 3 秒的 MB 级监控输出；从命令行启动时所有日志实时回显
- 分析失败正确显示错误（原版会静默转圈）
- 跳过 Debian 专属产物（`README.diskdefines`、`.disk/info`、filesystem.size/manifest）

### 文档

- [构建文档（deb / rpm / arch）](BUILD.md)
  - [构建 .deb（Debian / Ubuntu 系）](BUILD-DEB.md)
  - [构建 .rpm（Fedora / RHEL / openSUSE 系）](BUILD-RPM.md)
  - [构建 Arch 系包（Arch / Manjaro / EndeavourOS）](BUILD-ARCH.md)
- [English README](../README.md)
- [本机开发踩坑记录](PITFALLS.zh-CN.md)

### 使用概要

```bash
cubic-fedora                                  # 或从应用菜单启动 "Cubic-Fedora"
```

1. 选择项目目录 → 选择发行版家族（Debian / Fedora / Arch）→ 选择原始 ISO
2. 提取（自动识别镜像格式）→ 定制（chroot 终端）
3. 生成（自动重打包对应格式）→ 完成

> 提示：在 chroot 终端里用 `dnf install kernel-core` 等方式装了新内核后，回到 Options → Kernel 页，把来源切换为 “Chroot kernel (custom root /boot)”；如果列表没有显示新内核，点击 “Refresh list” 重新扫描，然后选中该内核版本再生成。
>
> 选中 chroot 内核后，Cubic 会在生成阶段自动进入 chroot，用目标内核版本重建包含 `dmsquash-live livenet` 的 live initramfs，再写入 ISO。因此不需要再手动运行 dracut，也不会因为默认的「已安装系统」initramfs 缺少 live 模块而停在 `root=live:... is not handled`。
>
> 前提是 chroot 内已安装 live dracut 模块。如果生成时报缺少模块，请在 Terminal 页的 chroot 终端内执行：
> ```bash
> dnf install -y dracut dracut-live dracut-squash dracut-config-generic
> ```
> 然后重新生成。重建完成后 Cubic 会直接解析 initramfs 内容，确认其中含有 `dmsquash-live`（宿主机装有 `lsinitrd` 时还会再用它复核一次）。

### 许可证

- 原项目代码遵循 GPL-3.0，版权归 PJ Singh 所有
- 本分支的修改同样以 GPL-3.0 发布，修改部分版权归 maylog 所有
- 详见 `debian/copyright`
