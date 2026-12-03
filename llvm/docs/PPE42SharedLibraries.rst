PPE42 shared modules
===================

PPE42 supports a restricted, eager-binding ELF32 shared-module ABI. This is a
bare-metal interface: creating a shared object does not install a dynamic loader
in SBE, PK or IOTA. The SBE Forge ``test_shared_library`` application demonstrates
loading a module into two distinct SRAM slots and resolving its imports.

Building a module
-----------------

Use the same PPE42 calling convention, soft-float setting and instruction
features as the host firmware::

  clang --target=powerpc-unknown-elf -mcpu=ppe42 -msoft-float \
    -fPIC -msdata=none -ffreestanding -fno-builtin -fno-stack-protector \
    -fno-unwind-tables -fno-asynchronous-unwind-tables -O2 -c module.c
  ld.lld -shared -z text -z now --hash-style=sysv \
    -z max-page-size=16 module.o -o module.so

Clang also forwards ``-shared`` to the bare-metal PowerPC linker. Use
``-nostdlib`` and supply any required runtime routines explicitly. No startup
objects are supplied for shared output. No new PPE42-specific ELF flag or
relocation number is introduced.

Code-generation rules
---------------------

* Both ``-fpic`` and ``-fPIC`` compute their GOT base locally in callee-saved R30.
  R2 and R13 retain the firmware's SDA2/SDA meanings; PIC accesses do not use
  SDA relocations, including for explicitly named small-data sections.
* PIC-base acquisition uses ``bl``. The generic PowerPC ``bcl 20,31`` idiom
  violates the PPE42 requirement that branch instruction bits 11:13 are zero.
* Non-local direct calls and compiler-generated libcalls load a function
  pointer from the GOT and branch via CTR. This avoids generic PPC32 PLT call
  stubs and lazy resolvers, which use nonexistent R11/R12. Local, non-preemptible
  calls remain direct.
* Static relocation-model firmware keeps its existing calling and addressing
  sequences. Do not apply PIC-mode SDA rules to static host firmware.

Loader contract and limits
--------------------------

A loader must copy PT_LOAD segments, zero their additional memory, honor their
alignment, and apply relocations before making the module executable. The
minimal demonstration resolves R_PPC_RELATIVE, R_PPC_ADDR32 and R_PPC_GLOB_DAT
using the ELF32 big-endian RELA addends and dynamic symbol table. It rejects
unresolved strong symbols, unsupported relocations and text relocations. Binding
is eager; there is no PLT resolver. Standard symbol-preemption policies are the
responsibility of a more general loader; the demo uses module-local definitions
and a small explicit table of host exports.

The demonstration is deliberately not a production dlopen implementation. It
supports no DT_NEEDED dependency loading, TLS, IFUNC, constructors/destructors,
exceptions, unloading, or GNU symbol versioning. It uses the SysV hash table to
bound its dynamic symbol table. It neither provides memory protection nor
isolates an untrusted module. Additional instruction-cache synchronization may
be required when porting the loader to a different processor.

Generic PowerPC PLT and out-of-range branch thunks remain unsuitable for PPE42.
Use compiler-generated GOT calls for imports, audit hand-written assembly, and
keep direct calls within the processor's relative-branch range. SBE's SRAM-sized
images are within that range. Do not link arbitrary generic PowerPC objects into
a PPE42 module and assume their generated stubs are safe.

Validation
----------

The shared toolchain CI runs small/large PIC code-generation regressions at
multiple optimization levels, checks bare-metal ``-shared`` driver routing, and
links both PIC models with ``-z text``, rejecting JMP_SLOT and TEXTREL output.
SBE Forge adds an ISA audit of the linked module. Upload the module separately
from the firmware, as described in the application README. Execution and runtime
relocation checks are a separate simulator/hardware step:
the expected output is ``shared library PASS: 73 79 73``.
