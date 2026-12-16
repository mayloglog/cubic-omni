# Cubic-Fedora

> Languages: **English** | [中文](docs/README.zh-CN.md)

---

## English

**Cubic-Fedora** (Cubic_fedora) is a fork of [Cubic — Custom Ubuntu ISO Creator](https://github.com/PJ-Singh-001/Cubic), maintained by [maylog](https://github.com/mayloglog/cubic_fedora).

The original Cubic was written by PJ Singh to customize Ubuntu/Debian based Live ISOs. Cubic-Fedora keeps every capability of the original and adds support for **Fedora and Arch family Live ISOs** (Fedora/RHEL and Arch/Manjaro archiso images). It also has its own package name and branding, so it can be installed side by side with the original `cubic` package.

> Credits: this project is based on PJ Singh's [Cubic](https://github.com/PJ-Singh-001/Cubic) (GPL-3.0). Thanks to the original author and the community for their continued work.

### Main changes

#### 1. Fedora family Live ISO support

The original Cubic only supports the Debian family (casper) layout. Fedora live images use the dracut `dmsquash-live` scheme, and the root file system can be organized in several different ways. Cubic-Fedora introduces the concept of a "distribution family" (`debian` / `fedora` / `arch`): the family is selected explicitly on the Project page, and the work is dispatched according to the real format of the image:

| Source image format (auto detected) | Extraction | Generation |
|---|---|---|
| squashfs that directly contains the root tree (Debian family) | unsquashfs into custom-root | repack with mksquashfs |
| squashfs named `airootfs.sfs` with the archiso layout (Arch / Manjaro) | unsquashfs into custom-root | repack with mksquashfs; recalculate `airootfs.sha512` |
| squashfs with an embedded ext4 root image (`LiveOS/ext3fs.img` / `rootfs.img`, classic Fedora) | unpack into staging, mount the embedded ext4 image read-write onto custom-root | unmount → new mksquashfs from staging |
| **EROFS image with an embedded ext4 root image** (newer Fedora) | read-only mount EROFS → copy into staging → mount the embedded image read-write | same as above |
| **EROFS / squashfs that directly contains the root tree** (newer layouts such as Fedora 45) | copy the directory tree into custom-root (no mounting) | mksquashfs |
| bare ext2/3/4 root image | copy into staging, then mount read-write | written back unchanged (format preserved) |

Other adaptations:

- Boot directory probing supports `images/pxeboot`, `isolinux` and `boot`; kernel file names support `vmlinuz0`, `vmlinuz-*`, `initrd0.img` and `initramfs-*`
- Kernel version parsing is compatible with Fedora suffixes (for example `6.12.4-300.fc45.x86_64`); the complete release is preserved so that dracut finds the matching `/lib/modules` directory
- Package list queries use `rpm --root` (Fedora family) or `dpkg-query` (Debian family), depending on the detected family
- The Packages page works for Fedora family disks too (it is no longer skipped just because the Debian installer manifest is absent). The package removal list is stored as a Kickstart exclusion snippet (`%packages -pkg`): on Anaconda-based disks it is applied during installation, while on pure live disks (no Anaconda) Generate applies it directly to the live root file system with `dnf remove` before compression
- Boot parameters are corrected automatically during generation: SELinux enforcing mode is switched to permissive (`enforcing=0`, because a Debian host cannot keep the SELinux labels stored in the ext4 extended attributes and PID 1 would abort with "Permission denied"), and `rd.live.check` is removed to avoid false "media damaged" results. Both changes are idempotent and do not affect user-defined parameters
- The media check MD5 (`implantisomd5`) is embedded again after generation: the default Fedora live boot entry is "Test this media" (`rd.live.check`), which relies on the checksum area embedded in the ISO; recompressing the content without updating the checksum makes the machine halt with a checksum error, so this version re-embeds it automatically
- The volume label is corrected automatically during generation: the `root=live:CDLABEL/LABEL` labels actually referenced by the boot configurations are scanned and the custom label is aligned with them (the configuration embedded in the ESP image `efiboot.img` cannot be rewritten, so the configuration wins). This applies to every disk that boots through a live root, including dracut-based Debian family images; disks without a live root keep the original label
- initramfs files compressed with Zstandard (zstd) are supported
- **Kernel selection now works for Fedora**: the selected vmlinuz / initramfs are copied over the loader paths that the boot configurations actually reference (for example `/boot/x86_64/loader/linux|initrd` and `/images/pxeboot/vmlinuz|initrd.img`). The paths stay the same, so both BIOS and UEFI (including the configuration embedded in `efiboot.img`) point at the replaced files
- **Manually choose the ISO kernel or the chroot kernel**: the Options → Kernel page now has a source selector and a "Refresh list" button; the kernels found in the original ISO and in the chroot `/boot` are listed separately, and the selection of each source is remembered independently. When scanning a Fedora ISO, unconventional kernel file names referenced by the boot configurations (such as `/boot/x86_64/loader/linux`) are parsed, and the relative `initrd=initrd.img` form used by isolinux is supported
- **Automatic live initramfs rebuild and verification**: for any disk whose boot configuration uses `root=live:...` (Fedora family and dracut-based Debian family images such as Ubuntu-Mini), selecting a chroot kernel makes Cubic rebuild a live initramfs with `dmsquash-live livenet` inside the chroot using dracut before copying it to the ISO. Before the rebuild the complete kernel release is restored from the vmlinuz file name (for example `7.3.4-300.fc45.x86_64`) and checked against `/lib/modules`, and a dracut failure is no longer reported as success. After writing, the gzip/xz/bzip2/zstd/lz4 compressed cpio archives are parsed directly to confirm that every initrd contains `dmsquash-live`; if not, generation is aborted and the commands needed to fix it are shown, so no ISO that stops in dracut is produced. Disks without `root=live:` (standard casper/initramfs-tools images) keep the original behavior
- **Fast generation mode**: even when "reuse the compressed Linux file system" is selected, live-root disks still apply the selected kernel to the boot files; note that `/usr/lib/modules` inside the squashfs still holds the old kernel module tree, so use the normal generation flow for a complete and usable ISO
- **GitHub Actions**: packaging is split into three independent workflows — `.github/workflows/build-deb.yml` (`.deb` for Debian/Ubuntu), `.github/workflows/build-rpm.yml` (`.rpm` for Fedora/RHEL/openSUSE) and `.github/workflows/build-arch.yml` (Arch `.pkg.tar.zst`). Each runs on push, pull request and tag, can also be started manually with **Run workflow**, and uploads its own artifact. The RPM spec and `PKGBUILD` are kept as templates in `packaging/`. Every workflow disables symlink checkout and verifies that `usr/bin/cubic-fedora` is a regular executable Python script, so it also builds from trees where that file was accidentally committed with git mode `120000`. To fix the repository itself, run `git rm --cached usr/bin/cubic-fedora`, then `git add usr/bin/cubic-fedora`, `git update-index --chmod=+x usr/bin/cubic-fedora`, commit and push
- When the boot directory cannot be recognized (for example UKI images), the original boot files and configurations are kept and nothing is rewritten
- When SELinux on the host is Enforcing, it is switched to Permissive before entering the chroot and restored afterwards
- All long running commands (rsync / unsquashfs / mksquashfs and so on) specify a working directory explicitly, which immunizes them against `getcwd()` failures caused by an unmounted start directory

#### 2. Arch family Live ISO support (archiso / Arch Linux / Manjaro)

The `arch` family covers Arch Linux, Manjaro and other archiso based images. The family is chosen by the user on the Project page (`Debian / Ubuntu`, `Fedora / RHEL`, `Arch / Manjaro`) and stored in the project configuration; it is never guessed from the ISO name or file layout.

- The archiso layout is recognized automatically: `arch/x86_64/airootfs.sfs` (an xz compressed squashfs that directly contains the root tree), `arch/boot/x86_64/vmlinuz` and `initramfs.img` (fixed names without version suffixes), plus `boot/<uuid>.uuid` markers and the `archisobasedir=arch archisosearchuuid=<uuid>` boot parameters. `airootfs.img` is accepted as an alternative rootfs name
- Installed packages are read offline from `var/lib/pacman/local/*/desc` (`%NAME%` / `%VERSION%`), so the Packages page works without running `pacman` or using the network
- Package removal writes an `arch-packages-remove.txt` snippet in the custom disk root (`%packages`, `-package`, `%end`) and is applied to the live root before repacking with `pacman -R --noconfirm --nodeps`
- Kernel selection writes the chosen kernel/initramfs to the fixed archiso boot paths. The Debian casper `boot=` parameter is never added, because archiso boots through `archisobasedir=`
- `airootfs.sha512` is recalculated after the squashfs is repacked; otherwise archiso fails its boot-time checksum verification
- Changing the volume label also renames the `boot/<uuid>.uuid` marker and rewrites `archisosearchuuid=` in both GRUB and syslinux configurations. Boot configuration scanning includes `syslinux` and `arch/boot`
- Verified on the remote test machine against a Manjaro Base ISO: layout detection, 674 offline pacman packages, checksum recalculation and configuration rewriting all matched. Generating a new ISO and booting it still needs a desktop GUI session
- Manjaro official ISOs built by `manjaro-tools-iso` use four layered squashfs images (`rootfs.sfs`, `desktopfs.sfs`, `mhwdfs.sfs`, `livefs.sfs`) overlaid as `livefs:mhwdfs:desktopfs:rootfs`. Cubic-Fedora merges all four layers into one complete root file system, repacks them as a single `rootfs.sfs`, and removes the other three layers. The ISO's original initramfs and grub configuration are kept unchanged (the miso hook only mounts the sfs images that exist, so a single image still boots); only `rootfs.md5` is recalculated. A kernel upgraded inside the chroot can be selected on the Kernel tab and is written to the fixed boot names `vmlinuz-x86_64` / `initramfs-x86_64.img`. Boot handling scans `boot/grub`, keeps `misobasedir=`, and synchronizes `misolabel=` with the chosen volume id

#### 3. Side by side installation with the original cubic

- Package name `cubic-fedora`, installation path `/usr/share/cubic-fedora/`, command `/usr/bin/cubic-fedora`
- The polkit policy, desktop file, man page, bash completion and icons all use their own names (action id prefix `cubic-fedora.`)
- Separate application configuration directory (`~/.config/cubic-fedora/`)

#### 4. User interface and localization

- All visible text is branded as **Cubic-Fedora**, and the wording about "Ubuntu" is changed to "Fedora"
- A lightweight i18n mechanism was added: the translations are stored as **plain text** in `cubic/i18n/zh_CN.txt` (`original = translation`, one entry per line), can be edited by hand and need no compilation
- The interface starts in English; the `···` menu → "Switch Language / 切换语言" switches between English and Chinese immediately (bidirectional mapping)
- The About dialog now shows the fork repository and author information (the original author PJ Singh is credited as well)

#### 5. Stability improvements

- Extraction progress is visible in real time: the unsquashfs percentage, the rsync percentage and an MB level monitor every 3 seconds; all logs are echoed live when the application is started from the command line
- Analysis failures are reported properly (the original version silently kept spinning)
- Debian specific artifacts are skipped (`README.diskdefines`, `.disk/info`, filesystem.size/manifest)

### Documentation

- [Build documentation (deb / rpm / arch)](docs/BUILD.md)
  - [Build the .deb (Debian / Ubuntu)](docs/BUILD-DEB.md)
  - [Build the .rpm (Fedora / RHEL / openSUSE)](docs/BUILD-RPM.md)
  - [Build the Arch package (Arch / Manjaro / EndeavourOS)](docs/BUILD-ARCH.md)
- [中文文档](docs/README.zh-CN.md)
- [本机开发踩坑记录（中文）](docs/PITFALLS.zh-CN.md)

### Usage overview

```bash
cubic-fedora                                  # or start "Cubic-Fedora" from the application menu
```

1. Choose the project directory → select the distribution family (Debian / Fedora / Arch) → choose the original ISO
2. Extract (the image format is detected automatically) → customize (chroot terminal)
3. Generate (repacked in the matching format automatically) → finish

> Tip: after installing a new kernel inside the chroot terminal (for example with `dnf install kernel-core`), go back to the Options → Kernel page and switch the source to "Chroot kernel (custom root /boot)". If the new kernel is not listed, click "Refresh list" to scan again, select the kernel version and generate again.
>
> When a chroot kernel is selected, Cubic automatically enters the chroot during the generation phase, rebuilds a live initramfs that contains `dmsquash-live livenet` with the target kernel release, and only then writes it to the ISO. There is no need to run dracut by hand, and the ISO no longer stops at `root=live:... is not handled` because the default "installed system" initramfs lacks the live modules.
>
> The live dracut modules must be installed in the chroot. If the generation reports that a module is missing, run the following inside the chroot terminal of the Terminal page:
> ```bash
> dnf install -y dracut dracut-live dracut-squash dracut-config-generic
> ```
> and generate again. After the rebuild, Cubic parses the initramfs contents directly to confirm that the `dmsquash-live` module is present (and verifies it again with `lsinitrd` when that tool is installed on the host).

### License

- The code of the original project is licensed under GPL-3.0 and is copyright PJ Singh
- The modifications of this branch are released under GPL-3.0 as well; the modified parts are copyright maylog
- See `debian/copyright` for details

---

