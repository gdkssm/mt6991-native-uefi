OUTPUT_FORMAT("elf64-littleaarch64")
OUTPUT_ARCH(aarch64)
ENTRY(EntryProbe)

SECTIONS
{
  . = 0;
  __image_start = .;
  .text : ALIGN(16) { KEEP(*(.text.entry)) *(.text*) }
  .rodata : ALIGN(16) { *(.rodata*) }
  .probe_record : ALIGN(8) { KEEP(*(.probe_record)) }
  .data : ALIGN(16) { *(.data*) }
  .bss (NOLOAD) : ALIGN(16) { *(.bss*) *(COMMON) }
  __image_end = .;
  ASSERT(SIZEOF(.probe_record) == 64, "EntryProbeRecord layout changed")
  ASSERT(EntryProbeRecord >= __image_start && EntryProbeRecord + SIZEOF(.probe_record) <= __image_end, "probe record is outside the linked image")
  ASSERT(EntryProbeRecord - EntryProbe <= 0x100000, "probe record exceeds ADR range")
  /DISCARD/ : { *(.comment*) *(.note*) *(.eh_frame*) }
}
