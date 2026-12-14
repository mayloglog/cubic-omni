# Cubic-Fedora 本机开发避坑指南（中文）

> 适用对象：在本机（Windows + Git Bash，工作区 `D:\GitHub\cubic_fedora`）继续推进本项目的自己 / 其他 AI 开发助手。
> 本文只记录**本机实际踩过并修复的坑**与**当前代码中已固化的对策**，不重复 README 的基础用法，也不猜测未在本机验证的行为。
> 对应代码状态：`main` HEAD `a29bf94`，与 `origin/main` 同步；版本来自 `debian/changelog` 首行（`2026.12.28`，release `1`）。
> 仓库：`https://github.com/mayloglog/cubic_fedora.git`，分支 `main`。

---

## 快速索引

| 现象 / 需求 | 归类 | 章节 |
|---|---|---|
| 交接时先看什么、路径问题怎么处理 | 协作规则 | [给 AI 开发助手的硬性规则](#给-ai-开发助手的硬性规则) |
| `usr/bin/cubic-fedora` 被当成符号链接、CI "File name too long" | Git 树历史 | [A1](#a1-usrbincubic-fedora-曾被误提交为-symlink) |
| Arch 构建 `Could not resolve all dependencies` | makepkg 依赖校验 | [A2](#a2-arch-makepkg-默认校验-depends) |
| Debian 上写的 `policykit-1` 在 Fedora/Arch 装不上 | 发行版包名差异 | [A3](#a3-policykit-1-与-polkit-的包名差异) |
| 打包漏了补全 / 图标 / man / LICENSE | 打包清单 | [A4](#a4-打包模板要覆盖全部安装文件) |
| 三平台包要能单独选择构建 | 工作流 | [A5](#a5-三个打包工作流拆成独立文件) |
| Prepare 页 `cannot open Packages database`、软件包列表 0 | rpmdb 路径 | [B](#b-fedora-系-rpmdb-路径坑本机最大一处) |
| `%%{NAME}` 假包名、警告后又报 0 包、警告打印两遍 | 重构回归 | [B4](#b4-重构过程中踩的三个回归坑) |
| 本机是 Windows，跑不了 `rpmbuild` / `makepkg` | 环境限制 | [C](#c-本机环境限制) |
| 历史报错原文，想知道修没修 | 日志速查 | [失败日志速查](#失败日志速查) |

---

## 给 AI 开发助手的硬性规则

这几条是本机协作中明确要求的，优先级高于"把任务做完"：

1. **路径问题直接问用户，不要瞎猜、不要列一堆候选路径逐个试。** 用户能直接进 chroot / custom root / 安装目录查看。正确做法是明确告诉用户"请查哪个路径下的哪个文件、看什么内容"，等用户回报后再写代码。
   - 反例：为找 rpmdb，一口气猜了十几种 `--dbpath` 写法反复试，最后还是靠用户截图确认真实路径。
   - 正例：`lib/sysimage/rpm` 到底是不是符号链接、里面有没有 `rpmdb.sqlite`——直接问用户进 chroot 看一眼。
2. **任何网页 / 文档链接打不开，立即停下，把原样网址发给用户**，不要换镜像、换搜索词绕过，也不要把"打不开"当成"内容不存在"。本机查 rpm 官方手册页时就停在这一点上，实现改为不依赖该页内容。
3. 日志、笔记、旧会话与当前代码冲突时，**以当前代码为准**；无法判断时按第 1 条停下询问。
4. 不要以"先做了再说"跳过验证：YAML 解析、`python -m py_compile`、模板替换、文件清单覆盖检查该做就做；本机跑不了的（容器构建、真实 ISO）要明确说明未实测，不能声称已验证。

---

## A. 打包与 CI

### A1. `usr/bin/cubic-fedora` 曾被误提交为 symlink

- **现象**：CI 在 Linux 上 checkout 时报 `File name too long`，或构建出的启动脚本不可执行。
- **根因**：早期提交把 `usr/bin/cubic-fedora` 以 git 模式 `120000`（符号链接）存进仓库，而 blob 内容其实是那份约 12 KB 的 Python 启动脚本本身。Linux 上 git 会把 blob 当成符号链接的目标路径去创建链接，目标字符串过长且不是有效路径，于是失败。
- **已固化对策**（三个 workflow 都有）：
  - checkout 前 `git config --global core.symlinks false`，让 git 把该 blob 写成普通文件；
  - 随后校验 `usr/bin/cubic-fedora` 不是符号链接、首行是 `#!/...python3`、可执行位正常，否则直接失败。
- **彻底修复仓库**（README 中英文都写了）：`git rm --cached usr/bin/cubic-fedora` → `git add usr/bin/cubic-fedora` → `git update-index --chmod=+x usr/bin/cubic-fedora`，提交并推送。
- **Arch 工作流额外一个前置坑**：`archlinux:base-devel` 镜像不带 git，而 `actions/checkout` 需要它。所以 checkout 之前先 `pacman-key --init/--populate` 再 `pacman -Syu --noconfirm --needed git`。

### A2. Arch makepkg 默认校验 depends

- **现象**（本机 CI 实际报错）：

  ```text
  -> rsync
  -> squashfs-tools
  -> libisoburn
  -> rpm
  ==> ERROR: Could not resolve all dependencies.
  Error: Process completed with exit code 8.
  ```

- **根因**：`makepkg` 即使不加 `-s`，也会校验 `depends` / `makedepends` 是否都已安装；Arch 容器里这些运行时依赖没装。
- **已固化对策**（`.github/workflows/build-arch.yml`）：生成 `PKGBUILD` 后先 `source` 它，用其中声明的数组装依赖，再打包：

  ```bash
  (
    source "$builddir/PKGBUILD"
    pacman -S --noconfirm --needed "${depends[@]}" "${makedepends[@]}"
  )
  runuser -u builder -- bash -c "cd '$builddir' && makepkg --noconfirm"
  ```

  - 依赖清单仍只维护在 `packaging/PKGBUILD.in` 一处，校验是真实有效的，**不用 `--nodeps` 绕过**。
  - `makepkg` 拒绝 root，所以先 `useradd builder`，用 `runuser -u builder` 运行。
  - 已确认 `gtksourceview4`、`libisoburn` 都在 Arch `extra` 仓库，不会因包名失效再失败。

### A3. `policykit-1` 与 `polkit` 的包名差异

- README 里的旧 spec 示例写 `Requires: policykit-1`（Debian/Ubuntu 包名），但 Fedora / openSUSE / Arch 上没有这个包，正确的是 `polkit`。
- `packaging/cubic-fedora.spec.in` 已改为 `Requires: polkit`；`PKGBUILD.in` 也是 `polkit`。README 中的示例块尚未同步修改，照抄前注意这一处。

### A4. 打包模板要覆盖全部安装文件

- README 旧示例的 `%files` / `package()` 漏了 bash-completion、图标、man page、README 与 LICENSE。
- 本机做法：先在临时目录模拟一次 `make install` 布局，再逐个比对 `%files` 通配模式，确认 123 个安装文件全部被覆盖、无遗漏；源码 tarball 用 `tar --transform` 加统一前缀 `cubic-fedora-<version>/`。
- 模板：`packaging/cubic-fedora.spec.in`、`packaging/PKGBUILD.in`；占位符 `@VERSION@` / `@RELEASE@` / `@SOURCE@` 由 workflow 用 `sed` 替换，版本只从 `debian/changelog` 首行解析（当前 `2026.12.28` / `1`）。

### A5. 三个打包工作流拆成独立文件

- 一开始把 deb/rpm/arch 塞进一个 matrix 工作流（`build-deb.yml`），用户要能自己选编译什么。
- 已拆成 `.github/workflows/build-deb.yml`、`build-rpm.yml`、`build-arch.yml`，各自带 `workflow_dispatch`，可在 Actions 页面单独点 **Run workflow** 触发；push / PR / tag 仍会触发。
- artifact 名称分别为 `cubic-fedora-deb` / `-rpm` / `-arch`，保留期按用户要求 `retention-days: 1`。
- 拆完后删除了曾一度存在的合并版 `build.yml`，否则会和三个新工作流重复构建。

---

## B. Fedora 系 rpmdb 路径坑（本机最大一处）

### B1. 现象

定制阶段 Prepare 页查询已安装包时报错，软件包列表为 0 并阻断流程：

```text
• Execute synchronously    rpm --root="/mnt/A2/fedora-mini/custom-root" -qa --qf ...
• Skipping line            error: cannot open Packages database in
                           /mnt/A2/fedora-mini/custom-root/var/lib/rpm
• Error. Number of installed packages found  0
```

### B2. 根因与定位过程

- 常规认知是 Fedora 36+ 把 rpmdb 从 `/var/lib/rpm` 迁到 `/usr/lib/sysimage/rpm`（`/var/lib/rpm` 变成软链），rpm-ostree 系还会用 `/usr/share/rpm`；`rpm --root` 对迁移后的库并不可靠。
- **真正的坑在路径判断上**：本机这个 fedora-mini 镜像里，`custom-root/lib/sysimage/rpm` 是**真实目录**（含 `rpmdb.sqlite`），不是符号链接；`/usr/lib/sysimage/rpm` 和 `/var/lib/rpm` 都没有库。前面几个月目路径逐个猜、逐个试，全落空。
- **最后是靠用户直接进 chroot 查目录、截图确认才定位的**——这正是"路径问题直接问用户"这条规则的由来。

### B3. 已固化对策（`prepare_page.py` 的 `_create_rpm_package_details_list()`）

- 候选路径：`usr/lib/sysimage/rpm`、`lib/sysimage/rpm`、`var/lib/rpm`、`usr/share/rpm`，每种尝试三种 `--dbpath` 写法（相对 root、root 内绝对路径、宿主绝对路径），加上默认位置，共 **13 次**查询；拿到任意有效 `NAME<TAB>VERSION` 即判定成功。
- 查询前打印每个候选目录的实际情况（symlink 目标、目录内文件、`missing`），便于区分"库不存在"和"库存在但 rpm 打不开"；每次查询的不同错误去重后全部打印。
- 解析函数 `_parse_rpm_query_result()` 跳过空行和不含 tab 的错误/警告行。
- **读不到 rpmdb 不再阻断**：`package_query_is_fatal = False`，显示 OPTIONAL 警告后继续定制/生成，只是移除列表为空；宿主机没装 `rpm` 命令仍是致命错误（提示 `sudo apt install rpm`）。
- 每次调用前重置 `package_query_message` / `package_query_is_fatal`，避免 Debian/Fedora 切换时残留旧状态。
- `zh_CN.txt` 同步了新警告的中文翻译（键与代码字符串逐字一致）。

### B4. 重构过程中踩的三个回归坑

这三处是本机复测后才发现并修掉的，改这段代码时别改回去：

1. **`%%{NAME}` 假包名**：`query_format` 作为 `%s` 参数插入命令，不需要在 Python 里写 `%%`；写成 `%%{NAME}` 后传给 rpm 的仍是双百分号，查到的包名会全是假的 `%{NAME}`。现已用 `%{NAME}`。
2. **警告被后续分支覆盖**：软警告分支虽然不再 `return`，但紧接着又落入原来的 `else`，把状态改回 ERROR、写入 `Error. No installed packages found.` 并 return，日志最后仍出现 0 包。已重构为 `if / elif` 结构，软警告不再被覆盖。
3. **警告日志重复打印**：helper 和调用处各打印一次，去掉了 helper 里那次。

本地验证方式（本机可执行）：

```bash
python -m py_compile usr/share/cubic-fedora/cubic/pages/prepare_page.py
# 再用样例字符串验证 _parse_rpm_query_result() 跳过错误行、解析出正确包名
```

---

## C. 本机环境限制

- 开发机是 Windows + Git Bash，工作区 `D:\GitHub\cubic_fedora`。顶层路径一律用绝对路径；`rpm` / `makepkg` / 容器构建无法在本机实跑。
- 本机可做的验证：YAML 用 `python` + `pyyaml` 解析、Python 用 `py_compile`、模板替换与文件清单覆盖用 `sed` / `tar` 模拟。
- 本机**做不到**的：`rpmbuild`、`makepkg`、真实 ISO 定制流程——这些只能在对应 CI 容器或用户的 Linux 机器上最终验证，交付时要如实说明未实测。
- 用户提到 `/mnt/A2/fedora-mini/custom-root` 这种 chroot 路径在本机不可访问，涉及该目录的问题一律问用户，不要在 Git Bash 里猜路径探查。

---

## D. 已固化但未在本机复测的历史修复

以下来自提交历史（`57fee9c`、`4943417`、`ef21c68`）与 README 明确记载，本会话未在本机重新验证，列出供交接时核对，别轻易"优化"掉：

- `rebuild-live-initramfs` 脚本：chroot 里升级内核后，用目标内核版本重建带 `dmsquash-live livenet` 的 live initramfs 再写进 ISO，否则 ISO 内核不随 chroot 升级。重建前从 vmlinuz 文件名还原完整发布号并核对 `/lib/modules`；写入后直接解析 cpio 确认含 `dmsquash-live`，不含就中止生成。
- 内核选择写入引导配置实际引用的 loader 路径（`/boot/x86_64/loader/linux|initrd`、`/images/pxeboot/vmlinuz|initrd.img`），保证 BIOS/UEFI（含 `efiboot.img` 内嵌配置）都指向替换后的文件。
- 生成时自动改 SELinux 为 permissive、去掉 `rd.live.check`、重植 `implantisomd5`、对齐卷标；均为幂等操作。
- 全部长时命令显式指定工作目录，免疫启动目录被卸载导致的 `getcwd()` 失败。

---

## 失败日志速查

下表是本机实际出现过的报错原文（或关键片段）。当前代码已修复；再看到时先确认是不是旧代码，按对应章节排查，不要从头重新推导。

| 报错原文 / 关键片段 | 实际根因 | 已固化对策 | 详情 |
|---|---|---|---|
| `==> ERROR: Could not resolve all dependencies.`（加 `-> rsync` / `squashfs-tools` / `libisoburn` / `rpm`） | makepkg 默认校验 depends，容器没装运行时依赖 | source PKGBUILD 后用 `pacman -S --needed` 装依赖；以 builder 用户跑 makepkg | [A2](#a2-arch-makepkg-默认校验-depends) |
| `File name too long`（Linux checkout `usr/bin/cubic-fedora`） | 该文件曾以 git 模式 `120000` 提交，blob 是启动脚本内容 | checkout 前 `core.symlinks false` + 校验普通文件；彻底修复按 README 的 git 命令 | [A1](#a1-usrbincubic-fedora-曾被误提交为-symlink) |
| `error: cannot open Packages database in .../var/lib/rpm` | rpmdb 实际在 `lib/sysimage/rpm`（真实目录），`rpm --root` 找不到 | 4 路径 × 3 写法的 `--dbpath` 候选查询，共 13 次 | [B](#b-fedora-系-rpmdb-路径坑本机最大一处) |
| `Error. Number of installed packages found 0` 且流程卡住 | 警告分支落入后续 `else` 被覆盖成 ERROR | 重构 `if / elif`，软警告不阻断，仅移除列表为空 | [B4](#b4-重构过程中踩的三个回归坑) |
| 包名全是 `%{NAME}` | `query_format` 误写 `%%{NAME}`，作为 `%s` 参数不会还原 | 改为单百分号 `%{NAME}` | [B4](#b4-重构过程中踩的三个回归坑) |
| 同一条 rpmdb 警告打印两遍 | helper 与调用处各打印一次 | 去掉 helper 里的打印 | [B4](#b4-重构过程中踩的三个回归坑) |

---

## 交接检查清单

在本机接手时按顺序确认：

1. `git status --short` 干净；`git rev-list --left-right --count HEAD...origin/main` 为 `0 0`。
2. 遇到任何路径 / 目录位置问题，先问用户要查的确切路径，不要在本机猜路径探查，更不要写死一堆候选路径反复试。
3. 三个 `build-*.yml` 都在，各带 `workflow_dispatch`、`retention-days: 1`；没有遗留的合并版 `build.yml`。
4. 每个 workflow 都有：`core.symlinks false`、`usr/bin/cubic-fedora` 普通文件校验；Arch 额外有 checkout 前装 git。
5. `packaging/` 下两个模板的 `@VERSION@` / `@RELEASE@` / `@SOURCE@` 占位符仍在；`polkit` 不是 `policykit-1`。
6. `prepare_page.py` 里 rpmdb 候选含 `lib/sysimage/rpm`，`query_format` 是单百分号，软警告分支是 `if / elif` 不被覆盖；`zh_CN.txt` 警告键与代码逐字一致。
7. 改动后跑本机可做的验证（YAML 解析、`py_compile`、模板替换）；容器构建 / ISO 流程明确标注"未在本机实测"，请用户在对应 Linux 机器上验证。
