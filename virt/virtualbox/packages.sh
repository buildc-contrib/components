source /ctx/lib/packages.helper.sh

version="$(dnf5 repoquery -q --latest-limit=1 --qf '%{version}\n' VirtualBox-server)"
if [ -z "$version" ]; then
    echo "no VirtualBox-server in the enabled repositories" >&2
    exit 1
fi

tools=()
rpm -q rpm-build > /dev/null || tools+=(rpm-build)
if [ ${#tools[@]} -gt 0 ]; then
    dnf5 install -y "${tools[@]}"
fi

stub=/tmp/virtualbox-kmod-stub
mkdir -p "$stub"
cat > "$stub/VirtualBox-kmod.spec" << SPEC
Name: VirtualBox-kmod
Version: ${version}
Release: 0
Summary: Empty stand-in for the VirtualBox kernel modules the image builds
License: Apache-2.0
BuildArch: noarch
%description
Satisfies VirtualBox-server's requirement on VirtualBox-kmod. The image builds
the VirtualBox kernel modules for its own kernel.
%files
SPEC
rpmbuild -bb --define "_topdir ${stub}" "$stub/VirtualBox-kmod.spec"
dnf5 install -y "$stub"/RPMS/noarch/VirtualBox-kmod-*.rpm
rm -rf "$stub"

install_packages "VirtualBox-${version}" "VirtualBox-kmodsrc-${version}"

if [ ${#tools[@]} -gt 0 ]; then
    dnf5 remove -y --noautoremove "${tools[@]}"
fi
