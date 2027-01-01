// Standalone fixed-address probe. Link .probe_record inside the entry's mapped,
// writable image range; EntryProbe itself uses no stack or external routines.
.section .text.entry, "ax"
.global EntryProbe
.type EntryProbe, %function
EntryProbe:
    adr     x9, EntryProbeRecord
    stp     x0, x1, [x9, #8]
    stp     x2, x3, [x9, #24]
    mov     x10, sp
    str     x10, [x9, #40]
    mrs     x10, CurrentEL
    str     x10, [x9, #48]
    mov     x11, xzr
    cmp     x10, #4
    b.ne    1f
    mrs     x11, SCTLR_EL1
1:
    str     x11, [x9, #56]
    dsb     sy
2:
    wfe
    b       2b
.size EntryProbe, . - EntryProbe

.section .probe_record, "aw", %progbits
.balign 8
.global EntryProbeRecord
.type EntryProbeRecord, %object
EntryProbeRecord:
    .quad   0x4550524f42453031 // "EPROBE01"
    .quad   0, 0                // x0, x1
    .quad   0, 0                // x2, x3
    .quad   0                   // SP at entry
    .quad   0                   // CurrentEL encoding
    .quad   0                   // SCTLR_EL1 when entered at EL1, else zero
.size EntryProbeRecord, . - EntryProbeRecord
