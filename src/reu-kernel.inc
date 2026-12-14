; Required REU kernel. The current document stays in main RAM.
reu_kernel_init:
    lda reu_kernel_ready
    cmp #1
    bne reu_kernel_cold
    rts
reu_kernel_cold:
    lda reu_present
    bne reu_far_0
    jmp reu_required
reu_far_0:
    lda capacity+1
    bne reu_size_ok
    lda capacity
    cmp #16
    bcs reu_far_1
    jmp reu_required
reu_far_1:
reu_size_ok:
    lda capacity
    sta reu_total_slots
    lda capacity+1
    sta reu_total_slots+1
    lsr a
    lda capacity
    ror a
    sec
    sbc #7
    sta capacity
    sta reu_history_slots
    sta reu_arena_bank
    lda #0
    sta capacity+1
    sta reu_history_slots+1
    lda #0
    ldx #55
reu_map_clear:
    sta reu_page_owner,x
    dex
    bpl reu_map_clear
    ldx #15
reu_objects_clear:
    sta reu_obj_pages,x
    sta reu_obj_start,x
    dex
    bpl reu_objects_clear
    lda #2
    sta reu_kernel_ready
    lda #1
    sta rk_owner
reu_pin:
    ldx rk_owner
    ldy reu_pinned_sizes-1,x
    txa
    jsr reu_alloc
    bcc reu_far_2
    jmp reu_required
reu_far_2:
    inc rk_owner
    lda rk_owner
    cmp #12
    bcc reu_pin
    ; Initialize four blank layer records, each 32000 pixels + 8000 mask
    ; bytes, padded to five pages. Layer zero begins as opaque background.
    lda #2
    sta rk_owner
reu_layer_zero:
    lda rk_owner
    jsr reu_object_address
    lda #<rk_zero
    sta $df02
    lda #>rk_zero
    sta $df03
    lda #0
    sta $df07
    sta $df09
    lda #$a0
    sta $df08
    lda #$80
    sta $df0a
    lda #$90
    sta $df01
    inc rk_owner
    lda rk_owner
    cmp #6
    bcc reu_layer_zero
    lda #2
    jsr reu_object_address
    lda $df05
    clc
    adc #$7d
    sta $df05
    lda $df06
    adc #0
    sta $df06
    lda #<rk_opaque
    sta $df02
    lda #>rk_opaque
    sta $df03
    lda #$40
    sta $df07
    lda #$1f
    sta $df08
    lda #$90
    sta $df01
    lda #0
    sta $df0a
    lda #1
    sta module_id
reu_cache_image:
    ldx module_id
    cpx #5
    beq reu_cache_packed
    cpx #7
    bne reu_cache_plain
reu_cache_packed:
    jsr boot_unpack
    bcc reu_cache_unpacked
    jmp reu_required
reu_cache_unpacked:
    ldx module_id
    lda #0
    sta rk_cpu
    lda #$80
    bne reu_cache_source
reu_cache_plain:
    lda module_boot_lo,x
    sta rk_cpu
    lda module_boot_hi,x
reu_cache_source:
    sta rk_cpu+1
    lda #0
    sta rk_offset
    lda module_source_hi,x
    sta rk_offset+1
    lda module_length_lo,x
    sta rk_length
    lda module_length_hi,x
    sta rk_length+1
    lda #$90
    jsr reu_dma
    inc module_id
    lda module_id
    cmp #7
    bcc reu_cache_image
    jsr relocate_ui_events
    lda #1
    sta reu_kernel_ready
    rts
reu_required:
    lda #<reu_required_text
    sta ui_str
    lda #>reu_required_text
    sta ui_str+1
    lda #0
    sta $d037
    sta $d015
    sta $d020
    sta $d021
    ldx #0
reu_error_clear:
    lda #32
    sta $0400,x
    sta $0500,x
    sta $0600,x
    sta $0700,x
    lda #1
    sta $d800,x
    sta $d900,x
    sta $da00,x
    sta $db00,x
    inx
    bne reu_error_clear
    ldy #0
reu_error_print:
    lda (ui_str),y
    beq reu_error_ready
    and #63
    sta $05c0,y
    iny
    bne reu_error_print
reu_error_ready:
    ldy #0
reu_error_help:
    lda reu_required_help,y
    beq reu_error_show
    and #63
    sta $0610,y
    iny
    bne reu_error_help
reu_error_show:
    lda #$1b
    sta $d011
startup_halt:
    jmp startup_halt
reu_required_text: .text "512 KB REU REQUIRED"
    .byte 0
reu_required_help: .text "ENABLE REU AND RESTART"
    .byte 0

; Bounded system-arena DMA. Main-RAM and offset/length are internal records.
reu_dma:
    sta rk_command
    lda rk_cpu
    sta $df02
    lda rk_cpu+1
    sta $df03
    lda rk_offset
    sta $df04
    lda rk_offset+1
    sta $df05
    lda reu_arena_bank
    sta $df06
    lda rk_length
    sta $df07
    lda rk_length+1
    sta $df08
    lda #0
    sta $df09
    sta $df0a
    lda rk_command
    sta $df01
    rts

; Save/restore all shared workspace; nested chrome and modal module slots
; have independent backing addresses inside the pinned system allocation.
reu_workspace:
    sta rk_command
    sty rk_offset+1
    lda #0
    sta rk_offset
    sta rk_cpu
    sta rk_length
    lda #$c8
    sta rk_cpu+1
    lda #7
    sta rk_length+1
    lda rk_command
    jmp reu_dma
reu_chrome_open:
    lda reu_kernel_ready
    cmp #1
    beq reu_chrome_ready
    jmp module_rejected
reu_chrome_ready:
    ldy #$10
    lda #$90
    jsr reu_workspace
    lda #1
    jsr module_load
    bcc reu_chrome_ok
    jsr reu_chrome_close
    jsr module_report_error
    sec
    rts
reu_chrome_ok:
    clc
    rts
reu_chrome_close:
    ldy #$10
    lda #$91
    jmp reu_workspace
palette_editor:
    lda #8
    jmp project_open
palette_module_close:
    jmp project_close
module_report_error:
    lda module_error
    beq module_report_done
    lda #<module_error_text
    sta ui_notice
    lda #>module_error_text
    sta ui_notice+1
    jmp render_status
module_report_done:
    rts
module_error_text: .text "MODULE CACHE ERROR"
    .byte 0

module_load:
    tax
    cmp #1
    bcs reu_far_4
    jmp module_rejected
reu_far_4:
    cmp #9
    bcc reu_far_5
    jmp module_rejected
reu_far_5:
    cpx #7
    bcc module_warm
    lda cold_cached-7,x
    bne module_warm
    jmp module_rejected
module_warm:
    lda reu_kernel_ready
    cmp #1
    beq reu_far_6
    jmp module_rejected
reu_far_6:
    lda module_busy
    beq reu_far_7
    jmp module_rejected
reu_far_7:
    inc module_busy
    stx module_id
    lda #0
    sta module_error
    sta rk_cpu
    sta rk_offset
    sta rk_offset+1
    ldx module_id
    lda module_source_hi,x
    sta rk_offset+1
    lda module_dest_hi,x
    sta rk_cpu+1
    lda module_length_lo,x
    sta rk_length
    sta rk_left
    lda module_length_hi,x
    sta rk_length+1
    sta rk_left+1
    lda rk_length
    ora rk_length+1
    beq module_invalid_size
    cpx #3
    beq module_large_size
    cpx #5
    beq module_large_size
    cpx #7
    beq module_large_size
    lda rk_length+1
    cmp #7
    bcc module_size_limit_ok
    bne module_invalid_size
    lda rk_length
    bne module_invalid_size
module_size_limit_ok:
    cpx #1
    beq module_size_ok
    lda rk_length+1
    cmp #4
    bne module_invalid_size
    lda rk_length
    bne module_invalid_size
module_size_ok:
    jmp module_size_transfer
module_large_size:
    cpx #7
    bne module_large_default
    lda rk_length+1
    cmp #$20
    bcc module_size_transfer
    bne module_invalid_size
    lda rk_length
    bne module_invalid_size
    jmp module_size_transfer
module_large_default:
    lda rk_length+1
    cmp #$34
    bcc module_size_transfer
    bne module_invalid_size
    lda rk_length
    bne module_invalid_size
    jmp module_size_transfer
module_invalid_size:
    lda #0
    sta module_busy
    lda #2
    sta module_error
    sec
    rts
module_size_transfer:
    lda #$91
    jsr reu_dma
    lda rk_cpu
    sta work_ptr
    lda rk_cpu+1
    sta work_ptr+1
    lda #0
    sta rk_sum1
    sta rk_sum2
    ldy #0
module_verify:
    lda (work_ptr),y
    clc
    adc rk_sum1
    sta rk_sum1
    clc
    adc rk_sum2
    sta rk_sum2
    inc work_ptr
    bne module_verify_count
    inc work_ptr+1
module_verify_count:
    lda rk_left
    bne module_verify_low
    dec rk_left+1
module_verify_low:
    dec rk_left
    lda rk_left
    ora rk_left+1
    bne module_verify
    ldx module_id
    lda rk_sum1
    cmp module_checksum1,x
    bne module_corrupt
    lda rk_sum2
    cmp module_checksum2,x
    bne module_corrupt
    inc module_load_count
    bne module_load_good
    inc module_load_count+1
module_load_good:
    lda #0
    sta module_busy
    lda ui_notice
    cmp #<module_error_text
    bne module_loaded_return
    lda ui_notice+1
    cmp #>module_error_text
    bne module_loaded_return
    lda #0
    sta ui_notice
    sta ui_notice+1
module_loaded_return:
    clc
    rts
module_corrupt:
    lda #3
    sta module_error
    lda #0
    sta module_busy
    sec
    rts
module_rejected:
    lda #1
    sta module_error
    sec
    rts

; Reject corrupt ring metadata before any transfer can reach the arena.
reu_history_guard:
    lda capacity
    cmp reu_history_slots
    bne reu_history_bad
    lda capacity+1
    cmp reu_history_slots+1
    bne reu_history_bad
    lda next_slot+1
    cmp reu_history_slots+1
    bcc reu_history_count
    bne reu_history_bad
    lda next_slot
    cmp reu_history_slots
    bcs reu_history_bad
reu_history_count:
    lda undo_count+1
    cmp reu_history_slots+1
    bcc reu_history_good
    bne reu_history_bad
    lda undo_count
    cmp reu_history_slots
    bcc reu_history_good
    beq reu_history_good
reu_history_bad:
    lda #1
    sta reu_fault
    sec
    rts
reu_history_good:
    clc
    rts
reu_slot_guard:
    lda slot+1
    cmp reu_history_slots+1
    bcc reu_history_good
    bne reu_history_bad
    lda slot
    cmp reu_history_slots
    bcc reu_history_good
    bcs reu_history_bad
reu_kernel_end:
