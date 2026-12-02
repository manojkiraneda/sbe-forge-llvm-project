; RUN: llc -mtriple=powerpc-unknown-elf -mcpu=ppe42 -mattr=+soft-float -relocation-model=pic -verify-machineinstrs < %s | FileCheck %s --check-prefixes=COMMON,LARGE --implicit-check-not='@PLT' --implicit-check-not='bcl 20, 31'
; RUN: sed 's/!"PIC Level", i32 2/!"PIC Level", i32 1/' %s | llc -mtriple=powerpc-unknown-elf -mcpu=ppe42 -mattr=+soft-float -relocation-model=pic -verify-machineinstrs | FileCheck %s --check-prefixes=COMMON,SMALL --implicit-check-not='@PLT' --implicit-check-not='bcl 20, 31'
; RUN: llc -mtriple=powerpc-unknown-elf -mcpu=ppe42 -mattr=+soft-float -relocation-model=pic -O0 -verify-machineinstrs < %s | FileCheck %s --check-prefix=COMMON --implicit-check-not='@PLT' --implicit-check-not='bcl 20, 31'

@imported_data = external global i32
@local_data = internal global i32 7
@small_data = global i32 9, section ".sdata"
declare i32 @imported_function(i32)
declare void @llvm.memcpy.p0.p0.i32(ptr noalias nocapture writeonly, ptr noalias nocapture readonly, i32, i1 immarg)

; COMMON-LABEL: imported_call:
; COMMON: bl {{.*}}
; COMMON: mflr 30
; LARGE: lwz {{[0-9]+}}, .LC{{[0-9]+}}-.LTOC(30)
; SMALL: lwz {{[0-9]+}}, imported_function@got(30)
; COMMON: mtctr
; COMMON: bctrl
; COMMON: blr
define i32 @imported_call(i32 %x) {
  %v = load i32, ptr @imported_data, align 4
  %sum = add i32 %v, %x
  %r = call i32 @imported_function(i32 %sum)
  ret i32 %r
}

; Generated libcalls have ExternalSymbol operands rather than GlobalAddress.
; COMMON-LABEL: copy:
; COMMON: mtctr
; COMMON: bctrl
; COMMON: blr
define void @copy(ptr %dst, ptr %src, i32 %size) {
  call void @llvm.memcpy.p0.p0.i32(ptr %dst, ptr %src, i32 %size, i1 false)
  ret void
}

; R2/R13 must not replace the GOT even with an explicitly small-data section.
; COMMON-LABEL: address:
; LARGE: lwz {{[0-9]+}}, .LC{{[0-9]+}}-.LTOC(30)
; SMALL: lwz {{[0-9]+}}, small_data@got(30)
; COMMON: blr
define ptr @address() {
  ret ptr @small_data
}

; Local direct calls remain direct, preserving the ordinary intra-module ABI.
; COMMON-LABEL: local_call:
; COMMON: bl local_function
; COMMON: blr
define i32 @local_call(i32 %x) {
  %r = call i32 @local_function(i32 %x)
  %v = add i32 %r, 1
  ret i32 %v
}
define internal i32 @local_function(i32 %x) noinline {
  %v = load volatile i32, ptr @local_data
  %r = add i32 %v, %x
  ret i32 %r
}

!llvm.module.flags = !{!0}
!0 = !{i32 7, !"PIC Level", i32 2}
