#!/usr/bin/python3

########################################################################
#                                                                      #
# package_removal.py                                                   #
########################################################################
# Shared helpers for the "packages to remove" feature across the
# Prepare, Packages, and Generate pages.
#
# Debian family disks use the installer's filesystem.manifest-remove
# files. Fedora family live disks do not ship such files, so Cubic-Fedora
# stores the user's selections in a Kickstart exclusion snippet instead
# ("%packages" / "-<package>" / "%end"). Depending on the target disk the
# snippet is either consumed by Anaconda during installation, or applied
# directly to the live root file system with dnf remove during Generate.

import os

from cubic.utilities import model


def distro_family():
    """Return the current project's distribution family."""
    return getattr(model.project, 'distro_family', None)


def is_fedora():
    """Return True when the current project is a Fedora family disk."""
    return distro_family() == 'fedora'


def is_arch():
    """Return True when the current project is an Arch family disk."""
    return distro_family() == 'arch'


def uses_snippet_format():
    """
    Return True when the removal list is stored as a Kickstart-style
    snippet with "-<package>" lines (Fedora and Arch families). Debian
    family uses a plain package-name list instead.
    """
    return distro_family() in ('fedora', 'arch')


def is_supported(kind='standard'):
    """
    Return True when the package removal list is meaningful for the
    current project. Debian family disks need the matching installer
    manifest attribute; Fedora and Arch family disks always support it.
    """
    if uses_snippet_format():
        return True
    if kind == 'minimal':
        return bool(model.layout.minimal_remove_file_name)
    return bool(model.layout.standard_remove_file_name)


def get_removal_file_name(kind='standard'):
    """Return the file name used to persist a removal list for this project."""
    if is_fedora():
        if kind == 'minimal':
            return model.layout.ks_exclude_minimal_file_name
        return model.layout.ks_exclude_standard_file_name
    if is_arch():
        # Arch family uses a single snippet (no minimal install concept).
        return model.layout.arch_packages_remove_file_name
    if kind == 'minimal':
        return model.layout.minimal_remove_file_name
    return model.layout.standard_remove_file_name


def get_removal_file_path(kind='standard', disk_directory=None):
    """
    Return the full path of the removal list file.

    Fedora family: the Kickstart snippet lives at the root of the custom
    disk (the same place packages_page.py writes it). Debian family: the
    installer manifest lives inside the squashfs directory.
    """
    file_name = get_removal_file_name(kind)
    if not file_name:
        return None
    if disk_directory is None:
        disk_directory = model.project.custom_disk_directory
    if uses_snippet_format():
        # Fedora and Arch family snippets live at the root of the custom
        # disk (packages_page.py writes them there).
        return os.path.join(disk_directory, file_name)
    return os.path.join(disk_directory, model.layout.squashfs_directory, file_name)


def read_removable_packages(file_path):
    """
    Read a removal list, transparently handling both formats:
      * plain list, one package name per line (Debian family), and
      * Kickstart "%packages" snippet with "-<package>" lines (Fedora).
    """
    packages = []
    if not file_path or not os.path.isfile(file_path):
        return packages
    for line in file_utilities_read_lines(file_path):
        line = line.strip()
        if not line or line.startswith('%'):
            continue
        if line.startswith('#'):
            continue
        # Kickstart exclusion lines start with a dash.
        if line.startswith('-'):
            line = line[1:].strip()
        if line:
            packages.append(line)
    return packages


def file_utilities_read_lines(file_path):
    """Read text lines without importing file_utilities at module scope."""
    from cubic.utilities import file_utilities
    return file_utilities.read_lines(file_path)


def has_anaconda(root_directory):
    """
    Return True when the custom root contains an Anaconda installer.
    Such disks install packages from repositories, so Kickstart exclusions
    are the correct mechanism. Pure live disks (no Anaconda) are handled by
    removing packages from the live root file system with dnf instead.
    """
    if not root_directory:
        return False
    candidates = (
        'usr/bin/anaconda', 'usr/sbin/anaconda', 'bin/anaconda',
        'usr/bin/liveinst', 'usr/sbin/liveinst', 'usr/lib/anaconda',
    )
    for relative_path in candidates:
        if os.path.exists(os.path.join(root_directory, relative_path)):
            return True
    return False


def dnf_available(root_directory):
    """Return True when dnf (or dnf5) is available inside the custom root."""
    if not root_directory:
        return False
    for relative_path in ('usr/bin/dnf', 'usr/bin/dnf5', 'bin/dnf'):
        if os.path.exists(os.path.join(root_directory, relative_path)):
            return True
    return False


def pacman_available(root_directory):
    """Return True when pacman is available inside the custom root."""
    if not root_directory:
        return False
    for relative_path in ('usr/bin/pacman', 'bin/pacman'):
        if os.path.exists(os.path.join(root_directory, relative_path)):
            return True
    return False
