; Forty 8 KB pages at the top of the REU form the application arena.
; Undo owns the prefix below this arena. Owners 1..7 are pinned resources.
reu_alloc:
    sta rk_owner
    sty rk_count
    cmp #1
    bcc reu_alloc_bad
    cmp #16
    bcs reu_alloc_bad
    tax
    lda reu_obj_pages,x
    bne reu_alloc_bad
    lda reu_kernel_ready
    beq reu_alloc_bad
    tya
    beq reu_alloc_bad
    cmp #57
    bcs reu_alloc_bad
    ldx #55
reu_alloc_existing_owner:
    lda reu_page_owner,x
    cmp rk_owner
    beq reu_alloc_bad
    dex
    bpl reu_alloc_existing_owner
    lda #0
    sta rk_run
    ldx #0
reu_alloc_scan:
    lda reu_page_owner,x
    beq reu_alloc_free_page
    lda #0
    sta rk_run
    beq reu_alloc_next
reu_alloc_free_page:
    lda rk_run
    bne reu_alloc_extend
    stx rk_start
reu_alloc_extend:
    inc rk_run
    lda rk_run
    cmp rk_count
    beq reu_alloc_commit
reu_alloc_next:
    inx
    cpx #56
    bcc reu_alloc_scan
reu_alloc_bad:
    sec
    rts
reu_alloc_commit:
    ldx rk_owner
    lda rk_start
    sta reu_obj_start,x
    lda rk_count
    sta reu_obj_pages,x
    tay
    ldx rk_start
    lda rk_owner
reu_alloc_mark:
    sta reu_page_owner,x
    inx
    dey
    bne reu_alloc_mark
    ldx rk_start
    clc
    rts
reu_free:
    cmp #12
    bcc reu_alloc_bad
    cmp #16
    bcs reu_alloc_bad
    sta rk_owner
    tax
    lda reu_obj_pages,x
    beq reu_alloc_bad
    cmp #57
    bcs reu_alloc_bad
    sta rk_count
    lda reu_obj_start,x
    cmp #56
    bcs reu_alloc_bad
    sta rk_start
    clc
    adc rk_count
    cmp #57
    bcs reu_alloc_bad
    tax
    cpx #56
    beq reu_free_start_check
    lda reu_page_owner,x
    cmp rk_owner
    beq reu_alloc_bad
reu_free_start_check:
    ldx rk_start
    beq reu_free_span_check
    dex
    lda reu_page_owner,x
    cmp rk_owner
    beq reu_alloc_bad
reu_free_span_check:
    ldx rk_start
    ldy rk_count
reu_free_check:
    lda reu_page_owner,x
    cmp rk_owner
    bne reu_alloc_bad
    inx
    dey
    bne reu_free_check
    ldx rk_start
    ldy rk_count
    lda #0
reu_free_pages:
    sta reu_page_owner,x
    inx
    dey
    bne reu_free_pages
    ldx rk_owner
    sta reu_obj_pages,x
    clc
    rts

; Resolve a handle into the hardware REU address registers. No transfer starts.
reu_object_address:
    sta rk_owner
    tax
    bne reu_far_200
    jmp reu_alloc_bad
reu_far_200:
    cpx #16
    bcc reu_far_201
    jmp reu_alloc_bad
reu_far_201:
    lda reu_obj_pages,x
    bne reu_far_100
    jmp reu_alloc_bad
reu_far_100:
    cmp #57
    bcc reu_object_count_ok
    jmp reu_alloc_bad
reu_object_count_ok:
    lda reu_obj_start,x
    cmp #56
    bcc reu_far_8
    jmp reu_alloc_bad
reu_far_8:
    clc
    adc reu_obj_pages,x
    cmp #57
    bcc reu_object_bounds_ok
    jmp reu_alloc_bad
reu_object_bounds_ok:
    lda reu_obj_pages,x
    tay
    lda reu_obj_start,x
    tax
reu_object_owner_check:
    lda reu_page_owner,x
    cmp rk_owner
    beq reu_object_owner_ok
    jmp reu_alloc_bad
reu_object_owner_ok:
    inx
    dey
    bne reu_object_owner_check
    ldx rk_owner
    lda reu_obj_start,x
    pha
    lsr a
    lsr a
    lsr a
    clc
    adc reu_arena_bank
    sta $df06
    pla
    asl a
    asl a
    asl a
    asl a
    asl a
    sta $df05
    lda #0
    sta $df04
    clc
    rts

.include "src/reu-object.inc"
reu_total_slots: .word 0
reu_history_slots: .word 0
reu_arena_bank: .byte 0
reu_kernel_ready: .byte 0
reu_fault: .byte 0
module_busy: .byte 0
module_active: .byte 0
module_error: .byte 0
module_id: .byte 0
module_load_count: .word 0
layer_layout_version: .byte 1
rk_owner: .byte 0
rk_count: .byte 0
rk_run: .byte 0
rk_start: .byte 0
rk_cpu: .word 0
rk_offset: .word 0
rk_length: .word 0
rk_command: .byte 0
rk_object_offset: .word 0
rk_end: .word 0
rk_limit: .word 0
rk_left: .word 0
rk_sum1: .byte 0
rk_sum2: .byte 0
rk_zero: .byte 0
rk_opaque: .byte 255
reu_page_owner:
.incbin "build/zero56.bin"
reu_obj_start:
.incbin "build/zero16.bin"
reu_obj_pages:
.incbin "build/zero16.bin"
reu_pinned_sizes: .byte 8,5,5,5,5,4,4,5,5,5,5
.include "build/module-tables.inc"
cold_missing_text: .text "PROGRAM DISK: RETRY"
.byte 0
reu_data_end:
