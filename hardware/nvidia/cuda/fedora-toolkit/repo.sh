source /ctx/lib/packages.helper.sh

fedora="$(rpm -E %fedora)"
# NVIDIA can open the repository of a new Fedora release before it publishes the toolkit there.
[ "$fedora" -le 44 ] || fedora=44
cuda_repo="cuda-fedora${fedora}-x86_64"
cuda_key=/etc/pki/rpm-gpg/RPM-GPG-KEY-nvidia-cuda
add_pinned_repo "$cuda_repo" \
    "https://developer.download.nvidia.com/compute/cuda/repos/fedora${fedora}/x86_64/cuda-fedora${fedora}.repo" \
    "$ASSET_REPO_KEY_URL" "$ASSET_REPO_KEY_SHA256" "$cuda_key" 1
