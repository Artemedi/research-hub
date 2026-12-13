#!/usr/bin/env bash
# Synthetic qualification only. No project data, host mounts or network pulls.
set -euo pipefail
test "$(id -u)" -ne 0
test "$(podman info --format '{{.Host.Security.Rootless}}')" = true
podman --version
dir=$(mktemp -d)
image="localhost/research-probe:$(basename "$dir" | tr '[:upper:]' '[:lower:]')"
trap 'rm -rf "$dir"; podman image rm "$image" >/dev/null 2>&1 || true' EXIT
cat > "$dir/probe.c" <<'C'
#include <errno.h>
#include <fcntl.h>
#include <linux/capability.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <net/if.h>

int main(void) {
    struct __user_cap_header_struct h = { _LINUX_CAPABILITY_VERSION_3, 0 };
    struct __user_cap_data_struct caps[2] = {0};
    if (syscall(SYS_capget, &h, caps)) return 1;
    for (int i = 0; i < 2; i++)
        if (caps[i].effective || caps[i].permitted || caps[i].inheritable) return 2;
    if (prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) != 1) return 3;
    if (open("/write-test", O_CREAT | O_WRONLY, 0600) >= 0 || errno != EROFS) return 4;
    struct if_nameindex *interfaces = if_nameindex();
    if (!interfaces || !interfaces[0].if_index || interfaces[1].if_index ||
        interfaces[0].if_index != if_nametoindex("lo")) return 5;
    puts("SYNTHETIC rootfs=ro caps=empty no_new_privs=1 interfaces=lo");
    return 0;
}
C
cc -static -Wall -Wextra -Werror -o "$dir/probe" "$dir/probe.c"
printf 'FROM scratch\nCOPY probe /probe\n' > "$dir/Containerfile"
podman build --network=none --pull=never -t "$image" "$dir"
podman run --rm --pull=never --network=none --read-only --cap-drop=ALL \
    --security-opt=no-new-privileges --pids-limit=32 --memory=128m --cpus=1 "$image" /probe
