source /ctx/lib/kernel-helpers.sh
source /ctx/lib/sign-helpers.sh
source /usr/libexec/kernel-devel-helpers.sh

version="$(rpm -q --qf '%{version}' VirtualBox-kmodsrc)"

need=(gcc make elfutils-libelf-devel)
tools=()
for p in "${need[@]}"; do
    rpm -q "$p" > /dev/null || tools+=("$p")
done
if [ ${#tools[@]} -gt 0 ]; then
    dnf5 install -y "${tools[@]}"
fi

kver="$(kver)"
kernel_devel_install
src=/tmp/virtualbox-kmod
mkdir -p "$src"
tar -xf "/usr/share/VirtualBox-kmod-${version}/VirtualBox-kmod-${version}.tar.xz" -C "$src" --strip-components=1
kdir="/usr/src/kernels/${kver}"
dest="/usr/lib/modules/${kver}/extra/VirtualBox"
install -d "$dest"
# vboxnetflt and vboxnetadp link against the symbols that vboxdrv exports.
for module in vboxdrv vboxnetflt vboxnetadp; do
    if [ "$module" != vboxdrv ]; then
        cp "$src/vboxdrv/Module.symvers" "$src/$module/"
    fi
    make -C "$kdir" M="$src/$module" KERN_DIR="$kdir" KERN_VER="$kver" -j"$(nproc)" modules
    install -m 0644 "$src/$module/$module.ko" "$dest/"
done
depmod -a "$kver"
if mok_signing_available; then
    sign_modules_under "$dest" "${kdir}/scripts/sign-file"
else
    echo "No MOK key supplied, so the VirtualBox modules are unsigned and Secure Boot will not load them."
fi
rm -rf "$src"
kernel_devel_remove
dnf5 remove -y --noautoremove VirtualBox-kmodsrc

if [ ${#tools[@]} -gt 0 ]; then
    dnf5 remove -y --noautoremove "${tools[@]}"
fi
