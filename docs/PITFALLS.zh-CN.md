# Cubic-Fedora 本机开发避坑指南（中文）

> 适用对象：在本机（Windows + Git Bash，工作区 `D:\GitHub\cubic_fedora`）继续推进本项目的自己 / 其他 AI 开发助手。
> 本文只记录**本机实际踩过并修复的坑**与**当前代码中已固化的对策**，不重复 README 的基础用法，也不猜测未在本机验证的行为。
> 内容来源两部分：**早期（12.1–12.20）核心链路开发**的踩坑记录（现已固化，本会话未逐条重跑），以及**本机本会话**打包 / rpmdb 的实测修复。后者分析了对应代码仍然存在，未实测的章节会明确标注。
> 对应代码状态：`main` HEAD `a29bf94`，与 `origin/main` 同步；版本来自 `debian/changelog` 首行（`2026.12.28`，release `1`）。
> 仓库：`https://github.com/mayloglog/cubic_fedora.git`，分支 `main`。

---

## 快速索引

| 现象 / 需求 | 归类 | 章节 |
|---|---|---|
| 交接时先看什么、路径问题怎么处理 | 协作规则 | [给 AI 开发助手的硬性规则](#给-ai-开发助手的硬性规则) |
| 接手半成品 / 改坏了 Ubuntu 主流程 | 接手纪律 | [D](#d-接手半成品与双家族共存早期核心链路) |
| 提取卡死、chroot 改动不落盘、polkit 弹窗遮挡 | 命令与权限 | [D2](#d2-命令脚本与-polkit-策略必须同步维护) |
| 分析转圈、命令零输出崩溃、`getcwd()` 失败 | 静默失败 | [D3](#d3-静默失败与-result-为-none) |
| `Can't find a valid SQUASHFS superblock`、EROFS 名字骗人 | 镜像格式 | [D4](#d4-镜像文件名不代表格式) |
| `GRUB file '/initrd' not found`、dracut by-label 进 emergency | 引导契约 | [E](#e-引导契约与卷标以镜像内配置为准) |
| `Media check failed` halt、PID1 `Permission denied` | 媒体校验 / SELinux | [E2](#e2-媒体校验与-selinux-的两处逃生门) |
| 选了新内核 ISO 还是旧的、快速模式内核失效 | 内核选择 | [E3](#e3-内核选择必须写到-loader-真实路径) |
| 怎么排查"卡住"、怎么回归、怎么转写截图 | 排查方法 | [F](#f-可复用的排查方法) |
| release 传错包、token 泄露、GitHub API 抖动 | 发布卫生 | [G](#g-发布与凭据卫生) |
| `usr/bin/cubic-fedora` 被当成符号链接、CI "File name too long" | Git 树历史 | [A1](#a1-usrbincubic-fedora-曾被误提交为-symlink) |
| Arch 构建 `Could not resolve all dependencies` | makepkg 依赖校验 | [A2](#a2-arch-makepkg-默认校验-depends) |
| Debian 上写的 `policykit-1` 在 Fedora/Arch 装不上 | 发行版包名差异 | [A3](#a3-policykit-1-与-polkit-的包名差异) |
| 打包漏了补全 / 图标 / man / LICENSE | 打包清单 | [A4](#a4-打包模板要覆盖全部安装文件) |
| 三平台包要能单独选择构建 | 工作流 | [A5](#a5-三个打包工作流拆成独立文件) |
| Prepare 页 `cannot open Packages database`、软件包列表 0 | rpmdb 路径 | [B](#b-fedora-系-rpmdb-路径坑本机最大一处) |
| `%%{NAME}` 假包名、警告后又报 0 包、警告打印两遍 | 重构回归 | [B4](#b4-重构过程中踩的三个回归坑) |
| 本机是 Windows，跑不了 `rpmbuild` / `makepkg` | 环境限制 | [C](#c-本机环境限制) |
| 切了语言但很多文本还是英文（tooltip / 文件页消息 / 动态消息） | i18n 机制 | [H](#h-翻译选项加了但很多没翻译) |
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
- **日志是排查基石**：从命令行启动 `cubic-fedora 2>&1 | tee run.log`，stderr 带时间戳实时输出；配套补了长时命令原始输出实时打印 + 每 3 秒 MB 级监控。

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
| 打包共存 | 改包名不够：`usr/share/cubic→cubic-fedora`、二进制名、desktop、图标 png/svg + status symbolic、man、补全、polkit action id 前缀、`~/.config/cubic-fedora/`；漏一项 dpkg 报 overwrite |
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

**关键纪律**：`translate_widgets()` 只在点语言按钮那一刻跑一次。此后运行时新写入的文本必须自己走 `tr()`——`displayer.update_label()` 内部已内置 `tr()`，但直接 `.set_text()` / `.set_label()` 的地方要手动包，否则词典里有也不翻。

### H2. 词典冲突与双向表

- `toggle_language()` 用 `{译文: 原文}` 做反向表切回英文。**多个原文映射到同一译文会串味**（例如 `Testing.` 与 `Testing testing testing.` 都译成"正在测试。"）。维护词典时保证译文唯一，冲突时给译文做区分性微调。
- 品牌从 `Cubic` 改成 `Cubic-Fedora` 后，旧键 `Cubic - Select ...` 已无代码引用却仍留在词典里，与新键译文相同 → 冲突。这类废弃键直接删。
- 批量新增词条后跑一次冲突检查（`defaultdict(list)` 按译文归集原文），比逐个肉眼看可靠。

### H3. 用 Bing 有头浏览器批量翻译（省 token）

用户要求翻译走 `D:\翻译工作流复用指南\translation-tools`，不直接消耗模型 token。流程：待翻文本写 `sources.json` → `prepare_any.py` 分批（哨兵 `ZZNLZZ` 代内部换行、每批 ≤1000 字符）→ 有头 Edge（`--remote-debugging-port=9222` + Bing translator）→ `translate.mjs`（CDP 灌入/读回、行数与占位符校验）→ 检查 `results_0.json` → 写回词典。本次 25 条一次翻完、无超时；`kernel {n}` 被 Bing 原样返回，手工修正为"内核 {n}"。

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
7. 改动命令脚本时同步核对 polkit action 数量与 `commands/` 数量一致（当前 17/17）；新增命令必须有对应 action + `exec.path`，且有"无挂载信息就早返回"的保护。
8. 不要破坏双家族共存：任何命令改动都要在 Debian 与 Fedora 两条路径上验证；5 布局 E2E 矩阵是底线，尤其别把家族判断写死成二选一。
9. 生成侧的幂等修正不要丢：卷标向配置看齐、`enforcing=0`、`rd.live.check` 移除、`implantisomd5` 重植、内核写入 loader 真实路径、快速模式只跳过压缩。
10. 发 release 前用逐 blob sha 与 main 比对；token 用后立即撤销；清理 GitHub 产物时 `drop` 要带 `"sha": null`。
11. 改动后跑本机可做的验证（YAML 解析、`py_compile`、模板替换）；容器构建 / ISO 流程明确标注"未在本机实测"，请用户在对应 Linux 机器上验证。
