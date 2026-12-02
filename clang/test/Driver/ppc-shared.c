// RUN: %clang -### --target=powerpc-unknown-elf -mcpu=ppe42 -msoft-float -fPIC -shared -nostdlib %s 2>&1 | FileCheck %s --check-prefix=SHARED
// RUN: %clang -### --target=powerpc-unknown-elf -mcpu=ppe42 -msoft-float -fPIC -shared %s 2>&1 | FileCheck %s --check-prefix=STARTUP
// RUN: %clang -### --target=powerpc-unknown-elf -mcpu=ppe42 -msoft-float -nostdlib %s 2>&1 | FileCheck %s --check-prefix=STATIC
// SHARED: "-mrelocation-model" "pic"
// SHARED: "{{.*}}ld.lld" "-shared" "-Bdynamic" "-m" "elf32ppc"
// SHARED-NOT: "crt0.o"
// SHARED-NOT: "-lc"
// STARTUP: "{{.*}}ld.lld" "-shared" "-Bdynamic"
// STARTUP-NOT: "crt0.o"
// STARTUP-NOT: "crtbegin.o"
// STATIC: "{{.*}}ld.lld" "-Bstatic" "-m" "elf32ppc"
int value;
