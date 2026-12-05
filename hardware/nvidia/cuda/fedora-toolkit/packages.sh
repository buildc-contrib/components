source /ctx/lib/cuda-toolkit.helper.sh

# shellcheck disable=SC2154 # repo.sh sets cuda_repo earlier in the same layer.
dnf5 install -y --enablerepo="$cuda_repo" --setopt=install_weak_deps=False \
    "$(cuda_toolkit_package "$OPT_VERSION")"
