# Cubic-Omni 本机开发避坑指南（中文）

> 适用对象：在本机（Windows + Git Bash，工作区 `D:\GitHub\cubic_omni`）继续推进本项目的自己 / 其他 AI 开发助手。
> 本文只记录**本机实际踩过并修复的坑**与**当前代码中已固化的对策**，不重复 README 的基础用法，也不猜测未在本机验证的行为。
> 内容来源两部分：**早期（12.1–12.20）核心链路开发**的踩坑记录（现已固化，本会话未逐条重跑），以及**本机本会话**打包 / rpmdb 的实测修复。后者分析了对应代码仍然存在，未实测的章节会明确标注。
> 对应代码状态：版本来自 `debian/changelog` 首行（`2026.12.29`，release `1`）；本机有多处未提交改动（i18n / rpmdb / 包移除功能），以工作区实际文件为准。
> 仓库：`https://github.com/mayloglog/cubic-omni.git`，分支 `main`。

---

## 快速索引

| 现象 / 需求 | 归类 | 章节 |
|---|---|---|
| 交接时先看什么、路径问题怎么处理 | 协作规则 | [给 AI 开发助手的硬性规则](#给-ai-开发助手的硬性规则) |
| 需要展开/解包做验证时临时空间放哪 | 协作规则 | [给 AI 开发助手的硬性规则](#给-ai-开发助手的硬性规则) |
| 接手半成品 / 改坏了 Ubuntu 主流程 | 接手纪律 | [D](#d-接手半成品与双家族共存早期核心链路) |
| 提取卡死、chroot 改动不落盘、polkit 弹窗遮挡 | 命令与权限 | [D2](#d2-命令脚本与-polkit-策略必须同步维护) |
| 分析转圈、命令零输出崩溃、`getcwd()` 失败 | 静默失败 | [D3](#d3-静默失败与-result-为-none) |
| `Can't find a valid SQUASHFS superblock`、EROFS 名字骗人 | 镜像格式 | [D4](#d4-镜像文件名不代表格式) |
| `GRUB file '/initrd' not found`、dracut by-label 进 emergency | 引导契约 | [E](#e-引导契约与卷标以镜像内配置为准) |
| `Media check failed` halt、PID1 `Permission denied` | 媒体校验 / SELinux | [E2](#e2-媒体校验与-selinux-的两处逃生门) |
| 选了新内核 ISO 还是旧的、快速模式内核失效 | 内核选择 | [E3](#e3-内核选择必须写到-loader-真实路径) |
| 卡 `dev-mapper-live-rw.device` 50 分钟 | 单层 squashfs / OverlayFS | [E4](#e4-单层-live-squashfs-与-live-rw-50-分钟卡死2027-01-01) |
| 首次解压报 `Unable to identify the Linux file system`，关掉重开正常 | combo 刷新 handler 阻塞用 idle_add 延迟，家族选择竞态 | [E5](#e5-首次解压报-unable-to-identify-the-linux-file-system-与-combo-刷新竞态2027-01-01) |
| GUI 图标缺失 / 灰色缺图占位符 | fork 改名后 UI 的 icon-name 仍是旧名 `cubic*` | [E6](#e6-gui-图标资源缺失灰色缺图占位符与-fork-图标命名不一致2027-01-01) |
| 怎么排查"卡住"、怎么回归、怎么转写截图 | 排查方法 | [F](#f-可复用的排查方法) |
| release 传错包、token 泄露、GitHub API 抖动 | 发布卫生 | [G](#g-发布与凭据卫生) |
| `usr/bin/cubic-omni` 被当成符号链接、CI "File name too long" | Git 树历史 | [A1](#a1-usrbincubic-omni-曾被误提交为-symlink) |
| Arch 构建 `Could not resolve all dependencies` | makepkg 依赖校验 | [A2](#a2-arch-makepkg-默认校验-depends) |
| Debian 上写的 `policykit-1` 在 Fedora/Arch 装不上 | 发行版包名差异 | [A3](#a3-policykit-1-与-polkit-的包名差异) |
| 打包漏了补全 / 图标 / man / LICENSE | 打包清单 | [A4](#a4-打包模板要覆盖全部安装文件) |
| 三平台包要能单独选择构建 | 工作流 | [A5](#a5-三个打包工作流拆成独立文件) |
| Prepare 页 `cannot open Packages database`、软件包列表 0 | rpmdb 路径 | [B](#b-fedora-系-rpmdb-路径坑本机最大一处) |
| `%%{NAME}` 假包名、警告后又报 0 包、警告打印两遍 | 重构回归 | [B4](#b4-重构过程中踩的三个回归坑) |
| 读到 1697 行却解析出 0 包、rpm 6 输出字面 `\t` | 分隔符转义 | [B5](#b5-真正的根因queryformat-的字面-t-让-1697-个包全被跳过rpm-6) |
| Fedora 显示 "no packages for removal"、Packages 页不出现 | 包移除功能缺失 | [B6](#b6-identified-no-packages-for-removal-与-fedora-包移除功能缺失2026-12-15) |
| 定制 Arch/Manjaro ISO、家族不靠猜而由用户选 | Arch 家族支持 | [B7](#b7-arch-系archiso-iso-支持与家族由用户选2026-12-16) |
| 本机是 Windows，跑不了 `rpmbuild` / `makepkg` | 环境限制 | [C](#c-本机环境限制) |
| 切了语言但很多文本还是英文（tooltip / 文件页消息 / 动态消息） | i18n 机制 | [H](#h-翻译选项加了但很多没翻译) |
| 内核页/文件页标签全英文、带换行 label 不翻 | 延迟加载 UI / 跨行 label | [H1](#h1-四类有词条也不显示中文的机制坑2026-12-15-修复) |
| 词典里有译文却不生效、切回英文串味 | i18n 双向表 | [H2](#h2-词典冲突与双向表) |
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
5. **缺依赖不要浪费 token 自动安装，给出命令让用户手动装。** 先用权威工具拿到精确缺失清单（Debian 系用 `dpkg-checkbuilddeps`，它会列出 unmet build dependencies），再把一条可直接复制的 `sudo apt install -y ...` 交给用户。**不要**自己跑 apt/远程循环安装，尤其在慢速远程 shell 上——既耗 token 又容易和用户手动操作抢 apt 锁。用户装完回报后，验证一次（再跑 `dpkg-checkbuilddeps` 无输出即齐），再继续构建。
   - 反例：远程构建 deb 时，自动跑 `apt-get update` 卡住两分钟被后台化，最后用户说"给我命令我自己装"。
   - 正例：`dpkg-checkbuilddeps` 精确报出只缺 `debhelper dh-python python3-all`，直接给出这 3 个包的安装命令。
6. **凡是需要展开 chroot、解包镜像或任何会占临时磁盘空间的验证，必须先停下来，说明用途和预计占用，由用户指定位置后再做。** 不要自行在 `/tmp`（tmpfs）或任何目录展开，也不要做"先跑完再清理"。
   - 反例：为验证 Manjaro 四层合并，把 rootfs 展开到 `/tmp/merged_root_verify`，单独占 7.3G，把 7.8G 的 tmpfs 撑到 100%，导致 Nemo 写图标临时文件失败并崩溃。
   - 正例：先问用户"需要约 X GB 临时空间做展开验证，请指定路径"，等用户给出路径后只在该路径下操作，结束后清掉自己创建的文件。

---

## A. 打包与 CI

### A1. `usr/bin/cubic-omni` 曾被误提交为 symlink

- **现象**：CI 在 Linux 上 checkout 时报 `File name too long`，或构建出的启动脚本不可执行。
- **根因**：早期提交把 `usr/bin/cubic-omni` 以 git 模式 `120000`（符号链接）存进仓库，而 blob 内容其实是那份约 12 KB 的 Python 启动脚本本身。Linux 上 git 会把 blob 当成符号链接的目标路径去创建链接，目标字符串过长且不是有效路径，于是失败。
- **已固化对策**（三个 workflow 都有）：
  - checkout 前 `git config --global core.symlinks false`，让 git 把该 blob 写成普通文件；
  - 随后校验 `usr/bin/cubic-omni` 不是符号链接、首行是 `#!/...python3`、可执行位正常，否则直接失败。
- **彻底修复仓库**（README 中英文都写了）：`git rm --cached usr/bin/cubic-omni` → `git add usr/bin/cubic-omni` → `git update-index --chmod=+x usr/bin/cubic-omni`，提交并推送。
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
- `packaging/cubic-omni.spec.in` 已改为 `Requires: polkit`；`PKGBUILD.in` 也是 `polkit`。README 中的示例块尚未同步修改，照抄前注意这一处。

### A4. 打包模板要覆盖全部安装文件

- README 旧示例的 `%files` / `package()` 漏了 bash-completion、图标、man page、README 与 LICENSE。
- 本机做法：先在临时目录模拟一次 `make install` 布局，再逐个比对 `%files` 通配模式，确认 123 个安装文件全部被覆盖、无遗漏；源码 tarball 用 `tar --transform` 加统一前缀 `cubic-omni-<version>/`。
- 模板：`packaging/cubic-omni.spec.in`、`packaging/PKGBUILD.in`；占位符 `@VERSION@` / `@RELEASE@` / `@SOURCE@` 由 workflow 用 `sed` 替换，版本只从 `debian/changelog` 首行解析（当前 `2026.12.28` / `1`）。

### A5. 三个打包工作流拆成独立文件

- 一开始把 deb/rpm/arch 塞进一个 matrix 工作流（`build-deb.yml`），用户要能自己选编译什么。
- 已拆成 `.github/workflows/build-deb.yml`、`build-rpm.yml`、`build-arch.yml`，各自带 `workflow_dispatch`，可在 Actions 页面单独点 **Run workflow** 触发；push / PR / tag 仍会触发。
- artifact 名称分别为 `cubic-omni-deb` / `-rpm` / `-arch`，保留期按用户要求 `retention-days: 1`。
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

- 候选路径：`usr/lib/sysimage/rpm`、`lib/sysimage/rpm`、`var/lib/rpm`、`usr/share/rpm`，每种尝试三种 `--dbpath` 写法（root 内绝对路径 `/xxx`、相对 root `xxx`、宿主绝对路径 `<root>/xxx`），加上默认位置，共 **13 次**查询；拿到任意有效 `NAME<TAB>VERSION` 即判定成功。
- 候选顺序：rpm 6 要求 `--dbpath` 必须以 `/` 开头、且把绝对路径理解为在 `--root` 之内（会拒绝相对路径，宿主绝对路径会被二次拼到 root 后变成错路径）。所以 **root 内绝对路径 `/usr/lib/sysimage/rpm` 优先**，其余两种作为旧版 rpm 兼容兜底。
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
python -m py_compile usr/share/cubic-omni/cubic/pages/prepare_page.py
# 再用样例字符串验证 _parse_rpm_query_result() 跳过错误行、解析出正确包名
```

### B5. 真正的根因：`query_format` 的字面 `\t` 让 1697 个包全被跳过（rpm 6）

前面 B1–B4 全是路径和状态处理问题，**但包列表仍为 0 的真凶不在路径**。路径修好后能读到 1697 行，解析结果却还是 0，完整链路：

1. 原 `query_format = '%{NAME}\\t%{VERSION}\\n'`（Python 里 `\\t` 是「字面反斜杠+t」两个字符）。
2. rpm 6.1.0（测试机版本）不把字面 `\t` 展开成制表符，`--qf` 输出的每行是 `libgcc\t16.2.1`（字面 `\t`）。
3. `_parse_rpm_query_result()` 用 `'\t' not in line`（真 tab）判断，把 1697 行全当成错误行跳过 → 返回空列表 → 警告 + 0 包。
4. Charm：`\n` 在 rpm 6 下反而能正常换行（所以看起来像"查到了但解析没了"）。

排查关键：**先看 `rpm` 原始输出行的 repr**。若显示 `'libgcc\\t16.2.1'`（双反斜杠）就是字面量问题，别再在路径上打转。实测确认命令（测试机 `192.168.1.100`，custom-root 见下）：

```bash
# 能读到 1697 行的唯一正确写法：--dbpath 用 root 内绝对路径
rpm --root="/mnt/A2/fedora-mini/custom-root" --dbpath="/usr/lib/sysimage/rpm" -qa --qf "%{NAME}\t%{VERSION}\n"
```

已固化对策：

- `query_format` 改用**真 tab / 真换行**：`'%{NAME}' + chr(9) + '%{VERSION}' + chr(10)`，各版本 rpm 都输出真分隔符。
- `_parse_rpm_query_result()` 兼容兜底：若行内含字面 `\t` 而无真 tab，先 `replace('\\t', '\t', 1)` 再切分，兼容仍输出字面量的 rpm 版本。
- 命中时日志打印 `Number of installed packages found <数量>`，便于一眼确认。

实测（远程测试机，安装后的 `/usr/share` 版本）：解析出 **1697 个包**，如 `libgcc 16.2.1`、`redhat-systemd-presets 102`。注意测试机上 `lib` 是 `usr/lib` 的符号链接，所以 `lib/sysimage/rpm` 与 `usr/lib/sysimage/rpm` 是同一真实目录，`rpmdb.sqlite` 121MB、WAL 模式。

---

## B6. "Identified no packages for removal" 与 Fedora 包移除功能缺失（2026-12-15）

现象：Prepare 页显示 `Identified no packages for removal during a standard install.`（灰色 ⓘ OPTIONAL，非红色报错），并且 Packages 页根本不出现，无法勾选要移除的包。

坑点分层（**这条 0 和 B5 的 rpm 查询 0 包不是同一条链路**）：

1. 截图里的数字是 **standard 移除清单匹配数**（`prepare_page.py` 第 281 行 `populate_package_details_list_for_standard_install()` 的返回值），不是已安装包数。已安装包查询（B5）其实已修好，实测 1697 个。
2. Fedora ISO 没有 Debian 的 `filesystem.manifest-remove`，`model.layout.standard_remove_file_name` 为空 → 移除列表天然为空 → 显示 0。
3. 更致命：`validate_page()` 和 `enter()` 都拿 `standard_remove_file_name` 判断，**Fedora 下为空就跳过 Packages 页**，用户连勾选的机会都没有。
4. 代码库里其实早有半成品：`packages_page.py` 会写 `%packages / -pkg / %end` 的 ks 片段、`model.layout.ks_exclude_*` 也定义了，但从没接入生成流程，也没让 Fedora 进入 Packages 页。

**Fedora 到底支不支持移除清单？** 支持，但要分两种 ISO：

- **Anaconda 安装盘**（官方 Fedora live 安装盘那种，带 `/usr/bin/anaconda`）：kickstart `%packages` 段的 `-包名` 是官方标准排除机制，安装时生效。
- **纯 live 系统盘**（测试机的 `Fedora Base 45` 就是这种，`rpm -q anaconda` 查不到、rootfs/initrd 里没有 anaconda）：没有安装阶段，ks 片段没有消费点。要移除包只能在 Generate 阶段用 `dnf remove` 直接从 live root 删包，再压 squashfs。

已固化对策：

- 新增 `cubic/utilities/package_removal.py`，统一两个家族的判断：`is_fedora()` / `is_supported(kind)` / `get_removal_file_path(kind)` / `read_removable_packages()`（同时解析纯列表和 ks 片段两种格式）/ `has_anaconda(root)` / `dnf_available(root)`。
- `prepare_page.py`：standard/minimal 清单读取、状态判断、"是否显示 Packages 页"两处判断，全部改走 `package_removal`，Fedora 下 `is_supported()` 恒 True → 进入 Packages 页。
- `packages_page.py`：Fedora 下把勾选结果写成 ks 片段（写在 custom-disk 根目录，非 squashfs 里），即使清空也写文件以便持久化。
- 新增 `commands/remove-packages`：在 chroot 里用 `systemd-nspawn ... dnf remove -y` 批量移除，支持 `@<文件>` 传入列表（自动去 `-`、跳过 `%`/注释）。
- `generate_page.py`：压缩 squashfs 之前调用 `_remove_fedora_packages_from_live_root()`——纯 live 盘执行 dnf remove；Anaconda 盘跳过（交给安装器的 ks 片段）；fast 模式（复用 squashfs）跳过；dnf 缺失或失败仅警告不阻断。
- 判断 live 盘有没有 Anaconda 用 `has_anaconda()`（查 `usr/bin/anaconda`、`liveinst` 等），别靠 ISO 名字猜。

实测（远程测试机）：`is_supported=True`、`has_anaconda=False`、`dnf_available=True`、`read_removable_packages()` 正确解析 ks 片段；`remove-packages` 脚本 stub 测试三种输入（@文件/直接参数/空列表）均正确；离线 chroot 里 `dnf remove --assumeno bash-completion` 能正常解析（未实际删除用户项目）。deb 升到 `2026.12.29-fedora1` 构建安装成功。**未在真实 Generate 流程里端到端删包**（会改用户项目，故未跑）。

---

## B7. Arch 系（archiso）ISO 支持与"家族由用户选"（2026-12-16）

**新家族 `arch`**：Arch Linux / Manjaro / 其他 archiso 镜像。测试 ISO 是用户自建 `arch-mini` 项目产出的 Manjaro Base，卷标 `MANJARO_MINI`。

**用户决策（动手前问清，不要猜）**：
- 支持范围 = 全部对齐 Fedora（包移除 + 内核选择 + 引导更新）。
- 卷标 = 允许改，且**卷标与 UUID 联动**（改卷标时同步 archiso 的 `<uuid>.uuid` 标记文件和 grub/syslinux 的 `archisosearchuuid=`）。
- 内核 = 允许切换（接受"内核与 initramfs 版本可能不匹配"的风险）。
- **家族来源 = 用户在 Project 页下拉框显式选择，彻底删除自动检测**（用户为降复杂度明确要求）。

**archiso 布局（和 Debian/Fedora 都不同）**：
- `arch/x86_64/airootfs.sfs`：xz 压缩的 squashfs，**直接就是 root 文件系统树**（走 Debian 式 tree 分支：unsquashfs 解包、mksquashfs 回压，无 mount、无嵌套 ext4）。
- `arch/boot/x86_64/vmlinuz` + `initramfs.img`：固定名、无版本号（mkinitcpio），不像 Fedora 的 `vmlinuz-<version>`。
- 引导参数：`archisobasedir=arch archisosearchuuid=<uuid>`；`boot/<uuid>.uuid` 是定位 rootfs 的标记文件（本例 `2026-12-16-03-29-17-00.uuid`）。
- **致命坑**：`arch/x86_64/airootfs.sha512` 记录 rootfs 校验和，重压 squashfs 后**必须重算**，否则 archiso 启动校验失败进不去。

**关键实现**：
- `constants.py` 加 `DISTRO_FAMILY_ARCH='arch'`；`iso_utilities.detect_distro_family()` 退化为"返回 model 里用户选的值"（兼容桩），**所有调用点（project_page 挂载 ISO、extract_page 分析）已删除**——家族完全来自 Project 页 combo + 配置文件 `[Project] distro_family`。
- `model.py`：casper 候补加 `arch/boot/x86_64`、squashfs_dir 加 `arch/x86_64`、squashfs_file 加 `airootfs.sfs`/`airootfs.img`；新增 Arch Section：`airootfs_sha512_file_name`、`archiso_uuid_file_name`（动态 set）、`arch_packages_remove_file_name='arch-packages-remove.txt'`。
- `project_page.ui`：Custom Disk 区块加一行 `GtkComboBoxText`（`project_page__distro_family_combo`，选项 Debian/Fedora/Arch），rows 9→10，加进 GtkSizeGroup；py 里 `on_changed__...` handler 直接写 `model.project.distro_family` 并 `configuration.save()`（不走 fields/IsoFields，最简）。
- `package_removal.py`：加 `is_arch()`/`uses_snippet_format()`（fedora+arch 都用 `-包名` 片段）；`get_removal_file_path()` 的 arch 分支必须像 fedora 一样放 **custom-disk 根目录**（曾误走 debian 的 squashfs 子目录分支，单测抓到）。
- `prepare_page.py`：新增 `_create_pacman_package_details_list()`——离线读 `var/lib/pacman/local/*/desc` 的 `%NAME%`/`%VERSION%`（674 个包），无需 pacman 命令和网络；manifest 跳过分支改为 `in ('fedora','arch')`；initrd 扫描模式也加 arch。
- `commands/remove-packages`：自动识别 chroot 里的 dnf 或 pacman；pacman 用 `pacman -R --noconfirm --nodeps`（离线安全、忽略依赖关系）。
- `generate_page.py`：`_remove_fedora_packages_from_live_root()` 改名 `_remove_packages_from_live_root()`，覆盖 fedora+arch；新增 `_update_archiso_checksum()`（重算 sha512）、`_update_archiso_boot_identity()`（改卷标时重命名 uuid 标记 + 重写两处 `archisosearchuuid=`）；`_for_each_boot_configuration_file()` 扫描目录加 `syslinux`（Arch 的 isolinux.cfg 在此）。
- `boot_tab.py`：补 `boot=` 参数的判断从 `!= 'fedora'` 改为 `not in ('fedora','arch')`——archiso 用 `archisobasedir=`，加 `boot=` 会破坏引导。
- `options_page.py`：识别引导配置的扫描目录，Arch 额外加 `syslinux`（isolinux.cfg 在此）和 `arch/boot`；grep 模式用宽松版（含 initrd）。否则 ISO Boot 页/boot_tab 找不到 Arch 的两份引导配置。

**验证（远程测试机）**：deb 升到 `2026.12.30-fedora1` 构建安装成功；已装代码验证：家族桩返回 arch、pacman 解析 674 包、sha512 计算与原 ISO 文件**完全一致**、layout 识别全对（casper=`arch/boot/x86_64`、squashfs=`arch/x86_64/airootfs.sfs`、sha512、uuid 标记）、UI combo 的 XML/handler 静态匹配。**未实测**：GUI 里真实选家族 + 完整 Generate 出 ISO + 新 ISO 真机启动（需在桌面环境点 GUI，SSH 无 display 跑不了 Gtk）。压缩默认仍是 GZIP（用户可在 Compression 页改 xz 对齐原 ISO；sha512 会重算，不影响可启动性）。

---

## C. 本机环境限制

- 开发机是 Windows + Git Bash，工作区 `D:\GitHub\cubic_omni`。顶层路径一律用绝对路径；`rpm` / `makepkg` / 容器构建无法在本机实跑。
- 本机可做的验证：YAML 用 `python` + `pyyaml` 解析、Python 用 `py_compile`、模板替换与文件清单覆盖用 `sed` / `tar` 模拟。
- 本机**做不到**的：`rpmbuild`、`makepkg`、真实 ISO 定制流程——这些只能在对应 CI 容器或用户的 Linux 机器上最终验证，交付时要如实说明未实测。
- 用户提到 `/mnt/A2/fedora-mini/custom-root` 这种 chroot 路径在本机不可访问，涉及该目录的问题一律问用户，不要在 Git Bash 里猜路径探查。

---

## D. 接手半成品与双家族共存（早期核心链路）

> 本章来自 12.1–12.20 早期开发记录，对策均已固化在当前代码。本会话未逐条重跑 ISO 流程，只核对了关键脚本/字符串仍存在。

### D1. 接手半成品先全量 `git diff`

开工时仓库里有一份未提交的"半成品"改动，看似完成了 Fedora 支持，实则埋了 5 个致命问题：

1. `extract-root` / `compress-root` / `unmount-iso` / `start-console` 被**无条件替换成 Fedora 版**，Ubuntu 项目当场不可用；
2. `extract-root` 在只读 squashfs 挂载内 `mount -o loop,rw` 内层 ext4 —— backing file 在只读文件系统上，**chroot 写入不落盘**；
3. `compress-root` 引用已卸载路径，且只回写内层镜像、不重建 squashfs 结构；
4. `packages_page.py` 丢了 `number_of_packages_total / number_of_packages_to_remove` 两行 → NameError；
5. `configuration.py` 的 `Application._load_model` 被改成读 Project 段（还出现两个同名方法定义），应用级配置加载失效。

**原则**：接手半成品第一件事是 `git diff` 全量读一遍。"看起来对"的半成品往往破坏了另一条路径。最终修复方式是命令内部按 `blkid -o value -s TYPE` + `unsquashfs -l` 自动探测，两套逻辑同存，并用假 ISO 做 5 布局 E2E 矩阵回归。

### D2. 命令脚本与 polkit 策略必须同步维护

- **chroot 改动不落盘**：内层 ext4 挂载点不能落在只读 squashfs mount 内。修法是把 squashfs 解到可写的 `custom-temp`，再挂载内层镜像，并用 `blkid` 确认是 ext2/3/4 才挂（否则给明确错误）。
- **Extract 页"解压时长时间卡住"（真卡死）**：日志显示最后一步是 `unmount_fedora_root`。根因是新增的 `commands/unmount-root` 没配 polkit action，`pkexec` 回落到默认 `org.freedesktop.policykit.exec`（auth_admin），弹窗被主窗口遮挡 / 后台线程拿不到交互，同步等待就成了"卡死"。**这对 Debian 流程也是回归。**
- **双保险修法**：① 补 policy 与 `exec.path`；② `unmount_fedora_root()` 先判断挂载信息文件是否存在，不存在直接返回，完全不碰 pkexec。
- **纪律**：新增 `commands/` 脚本必须同步补 polkit 策略。早期是 16 actions / 17 commands，漏 1 个就能挂死一条主流程；写完立刻对数量。**当前代码已是 17 actions / 17 commands**，改命令时别再破坏这个对应。

### D3. 静默失败与 `result` 为 `None`

- **分析转圈无错误**：上游遗留 `### TODO: Display error and stop spinner.` —— 分析失败不写 ERROR 状态。修法是失败时置 ERROR + 提示"无法识别磁盘上的 Linux 文件系统"；同时为 Fedora 家族放宽判定（只要求 squashfs，引导文件可选，UKI 场景不阻塞）。
- **`execute_synchronous` 的返回值可能为 `None`**（零输出 / 超时 / spawn 失败）。典型崩溃：Fedora 45 UKI 配置没有 `linux.*vmlinuz` 匹配 → `find` 无输出 → `AttributeError: 'NoneType' object has no attribute 'split'`；而且崩在 `GLib.idle_add` 回调里，boot 树没建立，后续 `leave()` 又拿 `files_tree=None` 二次崩溃。修法是 `if result: ...split() else: []`，Fedora 搜索模式加 `initrd`，`get_required_file_paths()` 在树未建时返回 `[]`。
- **纪律**：凡 `result.xxx` 必须判空；当前 `processor.py` 里 `result = result.strip() if result else None`（第 136、195 行）就是这条约定的落点。
- **日志是排查基石**：从命令行启动 `cubic-omni 2>&1 | tee run.log`，stderr 带时间戳实时输出；配套补了长时命令原始输出实时打印 + 每 3 秒 MB 级监控。

### D4. 镜像文件名不代表格式

- Fedora 45 的 `LiveOS/squashfs.img` 名字骗人，实际是 **EROFS**，直接 unsquashfs 报 `Can't find a valid SQUASHFS superblock`。
- 修法：`blkid -o value -s TYPE` 按 squashfs / erofs / ext4 分支处理（`file` 命令兜底）。当前 `commands/extract-root` 里已有多处 `blkid` 探测与 `repack_mode` 记录。
- 5 种布局的分派（squashfs 直接根树 / squashfs 内嵌 ext4 / EROFS 内嵌 ext4 / EROFS-squashfs 直接根树 / 裸 ext2-4）不要简化成二选一；每种布局都要有真实夹具做 E2E 回归。

### D5. `getcwd()` 失败与慢盘假象

- `rsync: [Receiver] getcwd(): No such file or directory`：用户在 **custom-root 挂载目录里**的终端启动了程序，提取时先卸载旧挂载，继承的工作目录消失。修法是应用启动即 `chdir` 到家目录，且**所有** `track_progress` 显式传 `working_directory=os.path.sep`。**永远不要相信继承的 CWD。**
- "10% 后不动"多是慢盘假象（USB / SMR 常见数分钟停顿）。区分方法：两次 `du -sm custom-temp`，在涨就是慢。EROFS / 裸 ext4 的树拷贝由 `cp -a` 改为 `rsync --info=progress2`（cp 完全不吐进度），squashfs 提取每 3 秒报 MB。
- 测试夹具要贴近真实尺寸：`checkisomd5` 曾在过小的沙箱镜像上误报 FAIL（分片边界），换 60 MB+ 才可靠。

### D6. 其它早期小坑速记

| 坑 | 说明 / 对策 |
|---|---|
| casper 探测模式太窄 | 补 `images/pxeboot`、`boot`、`initramfs-*`、`vmlinuz0`、`vmlinuz-*`；只 glob 一层，别漏 `/isolinux/vmlinuz0` |
| 版本号解析崩 | Fedora 版本含 `fc45/x86_64`，改为提取数字段成元组，让 vmlinuz 与 initramfs 可配对 |
| 删除挂载中的目录失败 | 删 custom-root / custom-temp 前调 `unmount-root`（delete / finish / 重提取三处都加） |
| 配置双键丢失 | `Configuration` 布局段拆 `_load_layout` / `_save_layout`，Debian 键全量读写，Fedora 家族才追加 `liveos_directory` 等键 |
| 同名翻译重复 | `zh_CN.txt` 按键去重（保留首次出现），否则 `= ` 分隔行互相覆盖 |
| 打包共存 | 改包名不够：`usr/share/cubic→cubic-omni`、二进制名、desktop、图标 png/svg + status symbolic、man、补全、polkit action id 前缀、`~/.config/cubic-omni/`；漏一项 dpkg 报 overwrite |
| 版本号太低 | 官方已有 2026.09.110 系列，顶条版本要抬高，否则 apt 会"升级回"官方 |
| `dh_link` 把绝对链接规范化成相对 | 与仓库里的绝对链接 blob 不一致，属正常，不是源码/二进制漂移 |

---

## E. 引导契约与卷标以镜像内配置为准

> 同一原则贯穿多个坑：**ESP 镜像 `efiboot.img` 内嵌的引导配置改不动**，所以只能让外部可改的部分去迁就配置，而不是反过来。

### E1. GRUB `/initrd` not found 与 dracut by-label

- **GRUB `file '/initrd' not found`**：Boot 页把配置里的 `initrd=` 重写成 `/{casper}/{新名}`，而 casper 为空 → 路径变根目录 `/initrd`；`COMPRESSION_EXTENSIONS` 又漏了 zstd → Fedora 的 zst initramfs 新名无扩展名。修法是未识别引导目录时**不改写引导配置**（保留原文件与路径），并补 `zstandard/zstd → zst` 映射。
- **dracut `by-label/... does not exist` → emergency shell**：Cubic 默认把自定义版本号追加到卷标；Ubuntu casper 是扫描式找盘（对卷标不敏感），而 Fedora dracut dmsquash-live **严格按标签定位 live 介质**。
- **方向反转的修法**：不改引导配置去迁就卷标，而是生成时扫描磁盘配置里 `root=live:CDLABEL/LABEL` 与 `--label` 实际引用的标签，取出现最多者作为 ISO 的 `-V`。新项目 Fedora 家族默认卷标保持原值。
- **验证坑**：旧工程配置里存的是历史值，日志里应先看到 `The custom volume id was automatically corrected ...`；用 `isoinfo -d -i xxx.iso | grep "Volume id"` 与配置对比，比看启动现象可靠。

### E2. 媒体校验与 SELinux 的两处逃生门

- **`Media check failed ... halt in 12 hours`**：Fedora 媒体内嵌 MD5 校验区，grub `default="1"` 是"测试介质"条目；重打包内容变了、xorriso 不重建校验区 → `checkisomd5` 必然 fail。修法是生成后调 `implantisomd5` 重新植入（依赖 `isomd5sum`），并自动移除 `rd.live.check`。沙箱验证过 `xorriso → implantisomd5 → checkisomd5` = PASS。
- **PID1 刷 `Permission denied` → `Failed to allocate manager object`**：树布局提取（erofs → rsync）会丢 SELinux 安全上下文；Ubuntu 宿主内核未启用 SELinux，`security.selinux` 这个 xattr 根本写不进去 → live 启动时 systemd 打标签全线被拒。修法是对 `root=live:` 的内核命令行（`linux/linuxefi/kernel/append`）注入 `enforcing=0`：幂等、尊重用户已有的 `enforcing=`/`selinux=`、只作用于 Fedora 家族、best-effort 不阻断生成。
- **原则**：跨发行版 remaster 时，宿主 LSM 能力决定 xattr / 标签能否保留，这类丢失必须在引导参数层留"逃生门"。ESP 内嵌配置无法注入，UEFI 路径若还有问题要单独出 `mcopy` 级补丁。

### E3. 内核选择必须写到 loader 真实路径

- **选了内核 7.3，生成的 ISO 还是旧内核**：引导目录未识别时直接跳过内核复制，而内核选择正好在这一步。修法是把选定内核写到**配置实际引用的 loader 路径**：解析 grub/isolinux 里的绝对路径（`/boot/x86_64/loader/linux|initrd`、`/images/pxeboot/*`）+ 常见回退路径，逐个 pkexec 覆盖；路径不变 → BIOS 与 EFI 内嵌配置都自动指向新内核。
- **快速模式追加坑**：勾选"复用已压缩文件系统"时连内核写入也一起跳过 → 换内核再次失效。修法是快速模式只跳过压缩步骤，引导文件（内核、标签、SELinux / 媒体检查参数）**永远重新处理**。
- **已知边界**：chroot 里 `dnf install kernel` 生成的 initramfs 不一定含 `dmsquash-live`，可能起不来 live；代码和 README 给了 `dracut --add dmsquash-live --force ...` 提示。
- **历史提交**（`57fee9c`、`4943417`、`ef21c68`）：`commands/rebuild-live-initramfs` 在 chroot 里用目标内核版本重建带 `dmsquash-live livenet` 的 live initramfs 再写进 ISO；重建前从 vmlinuz 文件名还原完整发布号并核对 `/lib/modules`，写入后直接解析 cpio 确认含 `dmsquash-live`，不含就中止生成。别轻易"优化"掉。

### E4. 单层 Live squashfs 与 live-rw 50 分钟卡死（2027-01-01）

- **现象**：升级内核 / 装 XFCE 后重打包的 Fedora 45 live ISO，在 Hyper-V / VirtualBox 都卡在 `Job dev-mapper-live\x2drw.device/start running (2min 29s / 50min)`；原基础 ISO 正常启动。`vmlinuz` 与 initrd 同版本、initrd 里 `dmsquash-live` 模块齐全，不是驱动或模块缺失。
- **根因（引导参数层的第三处逃生门）**：`commands/extract-root` 对"直接含根树、无内嵌 `LiveOS/rootfs.img`"的 squashfs/EROFS 走 tree 分支（不写 `.cubic_omni_mounts`），`commands/compress-root` 于是直接 `mksquashfs custom-root` 生成**单层根树 `LiveOS/squashfs.img`**。此时 `dmsquash-live-root` 走 OverlayFS 分支、**不创建 `/dev/mapper/live-rw`**，但 initrd 内 `dracut-dmsquash-generator` 默认仍按 dm-snapshot 生成 waits-on-live-rw 的 `sysroot.mount`，`JobRunningTimeoutSec=3000`（= 50 分钟）。`dmsquash-live-root` 写 `/xor_overlayfs` + `daemon-reload` 让 generator 改用的那一步在此链路未生效；缺的是内核命令行的 `rd.overlay=1`。旧实现只校验 initrd 含 `dmsquash-live`，不校验 squashfs 布局与 dm 设备是否匹配，所以坏 ISO 仍被判 Success。
- **已固化对策（`generate_page.py`）**：
  - 新增 `_generated_fedora_squashfs_needs_overlay()`：对生成的 `LiveOS/squashfs.img` 直接跑 `unsquashfs -l` 检查是否含 `rootfs.img`/`ext3fs.img`；不含即判定单层根树。直接查生成的镜像而非 extract 阶段挂载信息文件，因此快速模式、重复 Generate 也准确；`unsquashfs` 输出为 None 时按 D3 判空返回 False。
  - 新增 `_add_overlay_boot_parameter()`：仅 Fedora 家族、仅 `root=live:` 的内核行（`linux/linuxefi/kernel/append`），幂等追加 `rd.overlay=1`，尊重已有的 `rd.overlay=`；与 `enforcing=0`、`rd.live.check` 移除同在 `update_disk_and_installer_info()` 与 `_correct_live_boot_parameters()` 里 best-effort 调用。
  - `update_file_system_size()`：单层布局下删除残留并跳过写入 `LiveOS/filesystem.size`（该值由 `du custom-root` 算出，与新 squashfs 不匹配，且单层布局本不需要它）。
  - 新增 `_correct_fedora_initrd_paths()`：修复 BIOS `boot/grub2/grub.cfg` 中 `initrd /images/pxeboot/initrd` 少 `.img` 的悬空路径（仅当同路径 + `.img` 确实存在时补，幂等）；`_identify_fedora_loader_targets()` 记录该缺失提示。
- **验证**：`python3 -m py_compile` 通过；6 组内存 mock 用例验证单层/双层分派、3 类引导配置注入、`.img` 补全、幂等、尊重已有 `rd.overlay`、`filesystem.size` 删除/保留、`result=None` 判空。**未在本机做真实 Generate 与 ISO 实机启动**（需在 Linux 桌面环境完成）。
- **另注**：`enforcing=0` 来自 `_correct_selinux_boot_parameters()`，不是基础 ISO 构建脚本引入；50min 来自 `JobRunningTimeoutSec=3000`，给 `/etc/fstab` 加 `x-systemd.device-timeout` 无效。

### E5. 首次解压报 "Unable to identify the Linux file system" 与 combo 刷新竞态（2027-01-01）

- **现象**：新建项目第一次解压 Fedora ISO 时，Extract 页 `Analyze the ISO layout` 报 `The distro family is ......... debian` → `Is error? True` → 弹 "Error. Unable to identify the Linux file system on this disk."；关掉重开后再解压就正常。
- **根因**：`project_page.py` 的 `display_original_fields()` / `display_custom_fields()` 把 `block_*_handlers()` / `unblock_*_handlers()` 用 `displayer.idle_add()`（即 `GLib.idle_add`）**延迟**到主循环空闲，而 `set_text()` / `distro_family_combo.set_active()` 是**同步**执行。于是程序化刷新控件时 handler 尚未被阻塞，`changed` 回调会中途触发（`on_changed__project_page__distro_family_combo` 写 model + `configuration.save()`），并且连串刷新的 idle block/unblock 与用户操作 combo 之间存在竞态窗口，导致用户在 Project 页选的 Fedora 与最终模型/配置里的家族值不一致。家族始终由用户显式选择（见 B7），不能自动检测。
- **修法**：把 `display_original_fields()` / `display_custom_fields()` 的 `displayer.idle_add(block/unblock_*_handlers)` 改为**同步** `block_*_handlers()` / `unblock_*_handlers()`，确保"先阻塞、再同步刷新控件、最后解除阻塞"原子完成；`extract_page.py` 在分析失败时新增 `_detect_likely_family()` 仅作**提示**（检测 `LiveOS/`、`images/pxeboot`、`arch/x86_64` 标志），告诉用户回 Project 页把家族改成 Fedora/Arch，不自动修改 model。
- **验证**：真实 GTK Builder 模拟 `connect_signals` 全流程证实：新项目首次 `display_custom_fields` 不再提前写 `debian` 到 `cubic.conf`；用户选 Fedora 后 model/combo/config 一致；后续刷新不回退。`py_compile` 通过。**未做 GUI 实机解压回归**（需桌面环境，请用户实测）。
- **补充（omni4，同一"第一次报错、重开就好"现象的第二个根因）**：即使家族已选对（日志 `The distro family is ... fedora`），首次解压仍可能报 `Is error? True`；日志关键是 `Check if the mount point is mounted → /.../source-disk → Is mounted? False` 紧接 `Analyze → /.../custom-disk`。`extract_page.enter('next')` 在 `source-disk` 未挂载时按 2024.02.86 迁移兼容逻辑回退到 `custom-disk`，而新建项目的 `custom-disk` 只有 `.disk/release_notes_url`，没有任何 `LiveOS/`/`casper/`，于是 `analyze_iso_layout()` 全 Empty → 失败。
  - **"选 ISO 后自动跳到挂载界面"的真相（journalctl 实证）**：选 ISO 时 `project_page.selected_original_iso_file_path()` → `mount_original_iso()` 立即调用 `pkexec commands/mount-iso` 把 ISO loop 挂到项目目录下的 `source-disk`，这是设计使然（供 `initialize_original_from_iso()` 读 `.discinfo`/`.disk/info` 及后续分析、复制、解压）。17:19:14 挂载**成功**（`loop0: detected capacity change`、`ISO 9660 Extensions`），但项目目录位于 `/run/media/may/A1`（udisks2 挂载的可移动卷 `/dev/nbd0`）下，`/run/media/` 是 Cinnamon/Nemo 监视的路径，于是 17:19:15 桌面自动启动 `app-cinnamon-nemo` 弹出文件管理器窗口显示挂载的 ISO——这就是用户看到的"挂载界面"（策略 `allow_active=yes`，无 polkit 密码弹窗）。随后 17:19:21 `run-media-may-A1-1-source\x2ddisk.mount: Deactivated successfully`，挂载在 7 秒后被卸载（此时并无 Cubic 的 `pkexec unmount-iso`，下一次是 17:25:34），与 Nemo/udisks2 对该卷生命周期的介入同属一段事件；到 17:19:32 Extract 分析时 `os.path.ismount()` 已为 False。重开时 Project 页重新挂载且自动弹出/卸载时序已过，挂载能保持到分析，故恢复正常。
  - **修法（omni4）**：`extract_page.py` 新增 `_ensure_original_iso_mounted()`，分析前对原始 ISO 做幂等 best-effort 重挂并核实 `is_mounted(mount_point, original_iso_file_path)`，仅在确实不可用时才回退 `custom-disk`；`project_page.mount_original_iso()` 记录挂载失败的输出与退出状态。家族依旧由用户显式选择，不自动检测。
  - **规避建议**：项目目录不要放在 `/run/media/`（udisks2 可移动卷）下，改放家目录如 `~/cubic-projects/xxx`，即可避免 Nemo 自动弹出挂载窗口及挂载生命周期冲突。

### E6. GUI 图标资源缺失（灰色缺图占位符）与 fork 图标命名不一致（2027-01-01）

- **现象**：Fedora 45 实机安装 RPM 后，Start 页中央显示灰色"缺文件"三角占位符而不是 Cubic-Omni 橙红立方体 logo；各页 `cubic-*-symbolic` 小图标也不显示。
- **排查结论（不是漏打包）**：三平台包均完整包含 `usr/share/cubic-omni/assets/*` 与 `usr/share/icons/hicolor/**/cubic-omni*`。真正原因是 fork 按 A4/兼容性把图标文件改名为 `cubic-omni`、`cubic-omni-*-symbolic.svg`，`displayer.py` 的动态图标表也同步改成 `cubic-omni-*`，但 **12 个 `.ui` 文件里 39 处 `<property name="icon-name">` 仍引用上游旧名** `cubic` / `cubic-bullet-symbolic` / `cubic-blank-symbolic` / `cubic-error-symbolic` / `cubic-information-symbolic`。`Gtk.IconTheme.lookup_icon()` 实测：`cubic`、`cubic-bullet-symbolic` → NOT FOUND，`cubic-omni`、`cubic-omni-bullet-symbolic` → 正常命中。
- **修法（omni5）**：把 12 个 `.ui` 中全部 39 处旧图标名替换为 `cubic-omni` 对应名（`cubic` → `cubic-omni`，`cubic-*-symbolic` → `cubic-omni-*-symbolic`）。不动图标文件本身（保持与上游 cubic 共存，见 A4）。
- **验证**：Fedora 45 实机重启后抓屏确认 Start 页 logo 正常显示；`compression_page.ui` 的相对 pixbuf `../../assets/compression-grid.svg` 实测可解析（无需改）；21 个 `.ui` XML 语法校验通过；`grep` 复核无残留旧图标名。
- **教训**：fork 改名时，除打包文件、desktop、polkit action id 外，**UI `.ui` 中的 `icon-name` 字符串**也是必须同步的清单项（静态 grep 可一次性核对）。

---

## F. 可复用的排查方法

1. **一切从 `run.log` 开始**：终端启动应用（stderr 自动带时间戳实时输出），或拿项目目录 `cubic.*.log`。绝大多数"卡住"用日志 1 分钟定位。
2. **区分慢与死**：两次 `du -sm custom-temp`（增长=盘慢），不要凭 UI 进度条臆断；配合 `ps/iostat/df`。
3. **沙箱 E2E 矩阵**：每种布局都造真实夹具（`mkfs.ext4` / erofs / squashfs，别用太小镜像验校验区），跑 提取→写标记→重打包→解包比对标记 全链路。每改命令必回归矩阵。
4. **引导问题按层拆**：GRUB 层（initrd 找不到）→ dracut 根设备层（by-label）→ 媒体校验层（checkisomd5）→ PID1/systemd 层（Permission denied）。截图逐字转写 + `isoinfo` 卷标 + 配置引用值三方对齐后再动手。
5. **截图 OCR 不可全信**：`nn/mm`、`45/245` 这类误读会误导判断；引导问题优先要 `isoinfo` 的实际内容。

---

## G. 发布与凭据卫生

- **release 发错包**：用"与 main 树逐 blob sha 对比"确认过 12.18 的 deb 才是与 main 一致的那个，之前手滑传过旧包。**发 release 前一定先比对源码。**
- **GitHub 清产物**：trees API 里 `drop` 条目要显式 `"sha": null` 才真删；早期用"过滤列表"方式删失败了一半。
- **网络抖动**：`raw.githubusercontent` 曾偶发不可达（curl 报 GnuTLS/000）；验证走 `api.github.com/repos/.../contents/...`，git 也偶尔 TLS 失败，重试即可——这与"网页打不开就停下问用户"的规则不冲突：那是查文档内容，这里是已知 flaky 的 API 操作。
- **凭据卫生**：token 在对话里出现过两次，推送 / 发布完成后必须立即在 GitHub 撤销重建。

---

## H. 翻译选项加了但很多没翻译

翻译机制由 `cubic/utilities/i18n.py` + `cubic/i18n/zh_CN.txt`（`原文 = 译文`）实现。用户点"切换语言"时 `navigator.on_clicked_language_menu_button()` 调 `toggle_language()` + `translate_widgets(model.builder)`。排查这类问题要分清**词条缺失**和**机制 bug（词条有也不生效）**两层。

### H1. 四类"有词条也不显示中文"的机制坑（2026-12-15 修复）

| 现象 | 根因 | 对策 |
|---|---|---|
| 大部分按钮/标签翻了，**tooltip 全是英文** | `translate_widgets()` 原来只遍历 `label/title/text` 三个属性，漏了 `tooltip-text`（43 处）等属性；且 GTK 属性名用连字符而非下划线 | 属性列表补 `tooltip-text`/`placeholder-text`/`tooltip-markup` |
| `files_tab.py` 的文件操作提示全英文 | 该模块没 import i18n，8 条消息走 `label.set_text()` 直接写入，绕过 `tr()` | import i18n 并给消息包 `tr()`；**文件路径/文件名是用户数据，不能翻** |
| `kernel 6.8` / `Rebuilding ... kernel ...` 永远英文 | 动态 f-string 拼好后整句查词典，词典里只有模板 `kernel {n}` | 新增 `i18n.tr_template(text, **values)`：先翻模板再填值；相关页 import i18n 后改用 |
| 切换语言有时不生效、切回英文串味 | `initialize()` 里 `inverse_translations = {}` 漏了 `global`，重置落在局部变量 | 补 `global inverse_translations` |
| 内核页（Kernel source / Refresh list / Notes 那一大段）与文件页标签全英文 | `kernel_tab.ui`、`files_tab.ui` 是**延迟加载**的（进 Options / Files 页时才 `add_from_file`），晚于用户点语言按钮那次 `translate_widgets()`，永远错过翻译 | `translate_widgets(builder, objects=...)` 支持只翻指定对象；新增 `i18n.translate_new_objects(builder, before_set)`，两个类在 `add_from_file` 前后取差集立即翻译 |
| `Faster` / `Slower` / `Original Disk...` 等 `.ui` 里带换行的 label 不翻 | `.ui` 文本写成 `Faster\n`、`\nSlower`，`tr()` 用带换行的原值查词典，而词典键是 strip 后的 | `tr()` 加 strip 兜底：原值查不到就查 `value.strip()`，再把首尾空白贴回译文；双向都做 |

**关键纪律**：`translate_widgets()` 只在点语言按钮那一刻跑一次。此后新出现的文本有三类会漏，必须分别处理：
1. **运行时写入的文本**（`update_label` / `insert_box_label` / 直接 `.set_text()`）：`update_label` 已内置 `tr()`；其它调用点必须手动包 `tr()` 或 `tr_template()`。
2. **延迟加载的整个 UI**（KernelTab / FilesTab）：加载后立即调 `i18n.translate_new_objects()`。
3. **动态步骤消息里的数字/复数词**（`Found one initrd file`）：这类通用词（one/file）不放进全局词典——会污染反向表、和 UI 里 `File` 标签冲突。在调用模块内做局部映射（如 `prepare_page._localize_count_parts()`）。

### H2. 词典冲突与双向表

- `toggle_language()` 用 `{译文: 原文}` 做反向表切回英文。**多个原文映射到同一译文会串味**（例如 `Testing.` 与 `Testing testing testing.` 都译成"正在测试。"）。维护词典时保证译文唯一，冲突时给译文做区分性微调。
- 品牌从 `Cubic` 改成 `Cubic-Omni` 后，旧键 `Cubic - Select ...` 已无代码引用却仍留在词典里，与新键译文相同 → 冲突。这类废弃键直接删。
- 批量新增词条后跑一次冲突检查（`defaultdict(list)` 按译文归集原文），比逐个肉眼看可靠。

### H3. 用 Bing 有头浏览器批量翻译（省 token）

用户要求翻译走 `D:\翻译工作流复用指南\translation-tools`，不直接消耗模型 token。流程：待翻文本写 `sources.json` → `prepare_any.py` 分批（哨兵 `ZZNLZZ` 代内部换行、每批 ≤1000 字符）→ 有头 Edge（`--remote-debugging-port=9222` + Bing translator）→ `translate.mjs`（CDP 灌入/读回、行数与占位符校验）→ 检查 `results_0.json` → 写回词典。

- 第 1 轮 25 条：`kernel {n}` 被 Bing 原样返回，手工改成"内核 {n}"。
- 第 2 轮 26 条（动态步骤消息 + kernel note）：`{n}`/`{p}`/`{s}` 占位符和 `<span>` markup **Bing 都能原样保留**，无需哨兵保护；`files` 被译成"文件们"，手工改成"文件"。

每轮复用同一个 `edge-profile`，翻译完用 PowerShell 按命令行含 `9222` + `cubic_omni` 关掉 Edge 调试实例。旧轮次的 `sources.json` 备份成 `sources_roundN.json` 再覆盖。

---

## 失败日志速查

下表是本机实际出现过的报错原文（或关键片段）。当前代码已修复；再看到时先确认是不是旧代码，按对应章节排查，不要从头重新推导。

| 报错原文 / 关键片段 | 实际根因 | 已固化对策 | 详情 |
|---|---|---|---|
| 提取页卡死，最后一步日志是 `unmount_fedora_root` | 新增命令漏配 polkit action，pkexec 回落 auth_admin，弹窗被遮挡 | 补 policy + exec.path；无挂载信息文件时直接返回不碰 pkexec | [E2](#d2-命令脚本与-polkit-策略必须同步维护) |
| 状态灯一直转、界面无错误，日志 `casper directory is Empty / Is error? True` | 上游 TODO：分析失败不写 ERROR 状态 | 失败置 ERROR + 提示；Fedora 家族放宽判定 | [E3](#d3-静默失败与-result-为-none) |
| `AttributeError: 'NoneType' object has no attribute 'split'`（Boot 页） | `execute_synchronous` 零输出返回 `None`，UKI 无 vmlinuz 匹配 | `if result: ...split() else: []`；树未建时返回 `[]` | [E3](#d3-静默失败与-result-为-none) |
| `rsync: [Receiver] getcwd(): No such file or directory` | 在 custom-root 挂载目录里启动程序，旧挂载被卸载导致 CWD 消失 | 启动即 `chdir` 家目录；所有 `track_progress` 显式 `working_directory=/` | [E5](#d5-getcwd-失败与慢盘假象) |
| `Can't find a valid SQUASHFS superblock`（`LiveOS/squashfs.img`） | 该文件实际是 EROFS，文件名骗人 | `blkid -s TYPE` 按 squashfs/erofs/ext4 分支，`file` 兜底 | [E4](#d4-镜像文件名不代表格式) |
| chroot 里改了文件，生成后 ISO 里没变 | 内层 ext4 挂在只读 squashfs mount 内，写入不落盘 | 先解到可写 custom-temp 再挂内层镜像 | [E2](#d2-命令脚本与-polkit-策略必须同步维护) |
| GRUB `file '/initrd' not found` | casper 为空导致路径变 `/initrd`；zstd 映射缺失 | 未识别引导目录时不改写配置；补 `zst` 映射 | [F1](#e1-grub-initrd-not-found-与-dracut-by-label) |
| `dracut: /dev/disk/by-label/... does not exist` → emergency shell | dracut 严格按标签定位 live 介质，版本号被追加到卷标 | 扫描配置引用值，自动生成 ISO 卷标向其看齐 | [F1](#e1-grub-initrd-not-found-与-dracut-by-label) |
| `Media check failed ... halt in 12 hours` | 重打包后 MD5 校验区失效，默认项是"测试介质" | 生成后 `implantisomd5` 重植，移除 `rd.live.check` | [F2](#e2-媒体校验与-selinux-的两处逃生门) |
| PID1 刷 `Permission denied` / `Failed to allocate manager object` | 树布局提取丢 SELinux xattr，宿主内核未启用 SELinux 写不回标签 | 内核命令行注入 `enforcing=0`，幂等且尊重用户配置 | [F2](#e2-媒体校验与-selinux-的两处逃生门) |
| 选了新内核，ISO 还是旧内核（含快速模式） | 引导目录未识别 / 复用 squashfs 时跳过了内核写入 | 写入配置实际引用的 loader 路径；快速模式只跳过压缩 | [F3](#e3-内核选择必须写到-loader-真实路径) |
| `==> ERROR: Could not resolve all dependencies.`（加 `-> rsync` / `squashfs-tools` / `libisoburn` / `rpm`） | makepkg 默认校验 depends，容器没装运行时依赖 | source PKGBUILD 后用 `pacman -S --needed` 装依赖；以 builder 用户跑 makepkg | [A2](#a2-arch-makepkg-默认校验-depends) |
| `File name too long`（Linux checkout `usr/bin/cubic-omni`） | 该文件曾以 git 模式 `120000` 提交，blob 是启动脚本内容 | checkout 前 `core.symlinks false` + 校验普通文件；彻底修复按 README 的 git 命令 | [A1](#a1-usrbincubic-omni-曾被误提交为-symlink) |
| `error: cannot open Packages database in .../var/lib/rpm` | rpmdb 实际在 `lib/sysimage/rpm`（真实目录），`rpm --root` 找不到 | 4 路径 × 3 写法的 `--dbpath` 候选查询，共 13 次 | [B](#b-fedora-系-rpmdb-路径坑本机最大一处) |
| 能读到 1697 行但解析出 0 个包、警告"未找到 rpmdb" | `query_format` 用字面 `\\t`，rpm 6 不展开，输出字面量被按真 tab 的解析器全跳过 | 改用真 tab/换行 `chr(9)`/`chr(10)`，解析器兼容字面 `\\t`；dbpath 用 `/usr/lib/sysimage/rpm` | [B5](#b5-真正的根因queryformat-的字面-t-让-1697-个包全被跳过rpm-6) |
| `Error. Number of installed packages found 0` 且流程卡住 | 警告分支落入后续 `else` 被覆盖成 ERROR | 重构 `if / elif`，软警告不阻断，仅移除列表为空 | [B4](#b4-重构过程中踩的三个回归坑) |
| 包名全是 `%{NAME}` | `query_format` 误写 `%%{NAME}`，作为 `%s` 参数不会还原 | 改为单百分号 `%{NAME}` | [B4](#b4-重构过程中踩的三个回归坑) |
| 同一条 rpmdb 警告打印两遍 | helper 与调用处各打印一次 | 去掉 helper 里的打印 | [B4](#b4-重构过程中踩的三个回归坑) |

---

## 交接检查清单

在本机接手时按顺序确认：

1. `git status --short` 干净；`git rev-list --left-right --count HEAD...origin/main` 为 `0 0`。
2. 遇到任何路径 / 目录位置问题，先问用户要查的确切路径，不要在本机猜路径探查，更不要写死一堆候选路径反复试。
3. 三个 `build-*.yml` 都在，各带 `workflow_dispatch`、`retention-days: 1`；没有遗留的合并版 `build.yml`。
4. 每个 workflow 都有：`core.symlinks false`、`usr/bin/cubic-omni` 普通文件校验；Arch 额外有 checkout 前装 git。
5. `packaging/` 下两个模板的 `@VERSION@` / `@RELEASE@` / `@SOURCE@` 占位符仍在；`polkit` 不是 `policykit-1`。
6. `prepare_page.py` 里 rpmdb 候选含 `lib/sysimage/rpm`，`query_format` 是单百分号，软警告分支是 `if / elif` 不被覆盖；`zh_CN.txt` 警告键与代码逐字一致。
7. 改动命令脚本时同步核对 polkit action 数量与 `commands/` 数量一致（当前 17/17）；新增命令必须有对应 action + `exec.path`，且有"无挂载信息就早返回"的保护。
8. 不要破坏双家族共存：任何命令改动都要在 Debian 与 Fedora 两条路径上验证；5 布局 E2E 矩阵是底线，尤其别把家族判断写死成二选一。
9. 生成侧的幂等修正不要丢：卷标向配置看齐、`enforcing=0`、`rd.overlay=1`（单层根树）、`filesystem.size` 清理、`rd.live.check` 移除、`implantisomd5` 重植、内核写入 loader 真实路径、BIOS `initrd` 路径补 `.img`、快速模式只跳过压缩。Project 页刷新控件必须先同步 block handler 再 `set_active`/`set_text`（E5），勿改回 `idle_add`。
10. 发 release 前用逐 blob sha 与 main 比对；token 用后立即撤销；清理 GitHub 产物时 `drop` 要带 `"sha": null`。
11. 改动后跑本机可做的验证（YAML 解析、`py_compile`、模板替换）；容器构建 / ISO 流程明确标注"未在本机实测"，请用户在对应 Linux 机器上验证。
12. 任何需要展开 / 解包的验证，先停下问用户要临时目录，不要自行用 `/tmp` 或项目目录；用户指定后再做，结束后清理自己产生的文件。

## B8. Manjaro 官方 ISO 的四层 squashfs（2026-12-16）

- 用户给的测试 ISO：`/mnt/E/迅雷下载/manjaro-i3-25.0.3-250609-linux612.iso`（3.8G）。与之前自建 Manjaro Base 的 `archiso` 单层 `airootfs.sfs` 完全不同。
- 目录是 `manjaro/x86_64/`，里面有四层：`rootfs.sfs`（基础系统）、`desktopfs.sfs`（桌面应用/overlay）、`mhwdfs.sfs`（MHWD 驱动包仓库）、`livefs.sfs`（live 专用包 + calamares 配置），每层各有一个 `.md5`。
- 引导参数：`misobasedir=manjaro misolabel=MANJARO_I3_2503`；内核在 `/BOOT/VMLINUZ_X86_64`，initramfs 是 `/BOOT/INITRAMFS_X86_64.IMG`。**没有 `.uuid` 标记文件**，卷标靠 `misolabel=` 传给 `/dev/disk/by-label/`。
- 启动逻辑（查 ISO 内 `hooks/miso`，不要猜）：overlay lowerdir 顺序是 `livefs:mhwdfs:desktopfs:rootfs`（左高右低），`checksum=y` 时逐层 `md5sum -c <layer>.md5`，因此重压哪层就要重算哪层的 md5。`manjaro-tools-iso` 的 profile 把包分成 Packages-Root / Desktop / Mhwd / Live 四份，正好对应四层。
- 实现：新增 `MANJARO_LAYERS` 常量和 model 字段；extract 逐层 unsquashfs 到独立目录；generate 逐层 mksquashfs + 重算 md5；Terminal 页新增层选择器；console 用 `active_root_directory` 进入所选层。包列表/移除仍只针对 rootfs 层，引导扫描加入 `BOOT/GRUB`，`misolabel=` 与卷标同步。
- 版本 `2026.12.31-fedora1` 构建安装成功；远程验证四层与 md5 文件齐全。完整 GUI Generate + 新 ISO 启动仍未实测（SSH 无 display）。

## B9. 切换 Manjaro 分层时虚拟环境重入导致 `Argument 0 does not allow None`（2026-12-16）

- 现象：Terminal 页切换层选择器时，日志先出现 `Subscription to virtual environment entered signal already exists`，随后 `TypeError: Argument 0 does not allow None as a value`，apport 还因 `/var/crash` 权限不足抛出次生错误。
- 根因：切换处理器在旧虚拟环境尚未完成退出时就 `exit_virtual_environment()` + `enter_virtual_environment()`。旧的 D-Bus `PropertiesChanged` 订阅和 `GLib.child_watch_add` 还在，新的 spawn 尚未给全局 `pseudo_terminal` 赋值；迟到的信号进入 `_entered_virtual_environment()`，把 `None` 传给 `Vte.Terminal.set_pty()`，PyGObject 报 `Argument 0 does not allow None as a value`（方法参数从 0 计数，指 `pty`）。
- 修复：按用户决定收敛为"仅 rootfs 可定制"——setup 时只把 rootfs 加入层选择器并隐藏它，切换处理器只把选中项复位为 rootfs，不再退出/重入虚拟环境。同时在 `console.py` 里对 `pseudo_terminal is None` 和 `process_id is None` 加防御性早返回，避免任何竞态把 `None` 传给 Vte/GLib。
- 版本 `2026.12.31-fedora2`；已构建安装到远程测试机并确认代码落地。
- **注意：上面"仅 rootfs"的收敛是错误决定，后来已撤销。** 用户澄清"仅 rootfs 可定制"只是对现状的描述而非需求，层选择器必须恢复。真正根因与最终修复见 B10。

## B10. `Argument 0 does not allow None` 的真正根因：退出回调竞态（2026-12-16）

- 现象：恢复层选择器后，切换层仍报 `TypeError: Argument 0 does not allow None as a value`，且日志紧跟在 `Send bytes to terminal ... You have exited the virtual environment` 之后；apport 因 `/var/crash` 权限不足抛次生错误。fedora2~fedora7 反复加局部 `None` 防御都没根治。
- 定位方法（不要靠猜）：
  - 用对照测试确认报错文本来源：`GLib.spawn_close_pid(None)` / `GLib.source_remove(None)` / `GObject.signal_handler_disconnect(None, h)` 都产生 `Argument 0 does not allow None as a value`（参数从 0 计数，指第一个参数）。项目自身代码里没有直接调这些，说明异常来自 GLib/PyGObject 内部对信号与子进程的处理。
  - PyGObject 的 `gi/_ossighelper.py` 里有 `GLib.source_remove(source_id)`；切换层时频繁 kill/spawn 子进程会让 SIGCHLD/wakeup 处理与 D-Bus 订阅拆除发生竞态。
- 真正根因：切换处理器连续 `exit` + `enter`。旧虚拟环境的 `exited_virtual_environment` 回调可能在新环境 spawn 完成（`current_process_id` 更新）**之前**触发，此时按 pid 比较的守卫还拦不住；旧回调带着新的 `reenter=True` 又调用一次 `_enter_virtual_environment()`，造成重复 spawn 与订阅/子进程信号冲突。
- 最终修复（`console.py`）：引入 `environment_generation` 代际哨兵——
  - `enter_virtual_environment()` 开头 `environment_generation += 1`；
  - `watch_virtual_environment()` 在 `spawn_finish()` 成功后给该 pty 打上 `pseudo_terminal.generation = environment_generation`；
  - `exited_virtual_environment()` 发现 `pty.generation != environment_generation` 就判定为过期回调并早返回，再叠加原有 pid 守卫。
  - 另装 `_cubic_excepthook`，把任何未捕获异常的**完整堆栈**写到 `/home/a/cubic_traceback.log`，避免再次只能靠猜。
- 验证：真实 console 模块 + display :10 + 假 pkexec/start-console，25 轮高频 enter/exit 切换，未捕获异常 0。已安装 `2026.12.31-fedora8`，AST 校验通过，守卫代码确认落地。
- 待用户实测：在 GUI 里真实切换层下拉框确认不再报错（SSH 无交互式 GUI，无法由助手完成）。


## B11. 放弃 Manjaro 四层定制，改为四合一单镜像 + chroot 内核升级可选（2026-12-16）

- 背景：用户最初选择"四层都可分别定制"，但实测发现只有 `rootfs` 层是完整系统（有 `/bin/bash`），`desktopfs`/`mhwdfs`/`livefs` 都是 overlay 增量层，单独作为 chroot 根目录时 systemd-nspawn 报 `exec(/bin/bash...) failed`，触发 entered/exited 回调无限重入（这就是切换层时死循环的根因，而非 B9/B10 的信号竞态）。用户最终决定务实处理：去掉四层定制，把四层合并成一个镜像；明确要求"不重新生成启动镜像和脚本，之前能启动就不要动"。
- 关键调研结论（不要靠猜）：
  - Manjaro `buildiso` 的四层为 `rootfs`（基础系统）、`desktopfs`（桌面/应用）、`mhwdfs`（MHWD 驱动）、`livefs`（仅 Live/Calamares）；overlay lowerdir 顺序 `livefs:mhwdfs:desktopfs:rootfs`，无 whiteout 文件。
  - `hooks/miso` 的 `miso_mount_handler` 用 `for sfs in livefs mhwdfs desktopfs rootfs` **只挂载实际存在的 sfs**。因此只保留一个 `rootfs.sfs` 时，原 initramfs 与 grub 均无需改动即可启动——这是"不动启动镜像和脚本"能成立的前提。
  - 引导参数 `misobasedir=manjaro misolabel=...`；grub 引用固定名 `/boot/vmlinuz-x86_64` 与 `/boot/initramfs-x86_64.img`。
- 实现：
  - 新增命令 `commands/merge-manjaro-layers`，按 rootfs→desktopfs→mhwdfs→livefs 顺序 `unsquashfs -force` 叠加到 `custom-root`（无 whiteout，覆盖等价于 overlay）。
  - `extract_page.py`：Manjaro 分支改为调用上述命令合并解包到单一 `custom-root`；`_analyze_manjaro_layout` 只 include `rootfs.sfs` 及其 md5。
  - `generate_page.py`：只把 `custom-root` 压成单个 `rootfs.sfs`；新增 `_remove_extra_manjaro_layers()` 删除其余三层 sfs/md5；`_update_manjaro_checksums()` 只重算 `rootfs.md5`；内核目标名的清理也覆盖 `initramfs*`。
  - `prepare_page.py`：`calculate_vmlinuz_file_name()` / `calculate_initrd_file_name()` 在 Manjaro 布局下返回固定名 `vmlinuz-x86_64` / `initramfs-x86_64.img`，使 Kernel 页选中的内核（含 chroot 里 pacman 升级后 `mkinitcpio` 生成的 `vmlinuz-6.x` / `initramfs-6.x.img`）写回 grub 引用的启动名。
  - `terminal_page.py`：层选择下拉框隐藏、切换处理器改为 no-op；`configuration.py`：层状态不再含 `directory` 字段。
  - chroot 升级内核后需用户在 chroot 内执行 `mkinitcpio -P` 生成 initramfs，才能在 Kernel 页选到新内核。
- 版本 `2027.01.01-fedora1`，已构建安装到远程测试机。远程 POC 已确认四层合并视图完整（bash、1150 个 pacman 包数据库、桌面应用齐全，约 7.3G）；用户要求不再由助手验证完整 Generate/启动，改由用户手动验证。
