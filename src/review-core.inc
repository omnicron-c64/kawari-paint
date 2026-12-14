; Feedback obeys the viewport; document clipping only obeys page dimensions.
; Restore the exact captured popup rectangle, including overlapped chrome.
menu_restore:
    ldx #$91
    jsr menu_region_copy
    lda #0
    sta ui_menu
    sta menu_cache_valid
    rts

; Low RAM contains resident requesters. KERNAL text I/O borrows it temporarily;
; save it at VRAM $fa00, never in the document or undo. Disk leave rebuilds
; the disposable brush/display bytes from the authoritative CPU shadow/cache.
low_save:
    lda #0
    beq low_context
low_restore:
    lda #1
low_context:
    sta low_read
    lda #0
    sta ptr
    sta $d035
    sta $d036
    sta $d039
    lda #$fa
    sta $d03a
    lda #1
    sta $d03f
    lda #2
    sta ptr+1
    ldy #0
low_byte:
    lda low_read
    bne low_get
    lda (ptr),y
    sta $d03b
    jmp low_next
low_get:
    lda $d03b
    sta (ptr),y
low_next:
    iny
    bne low_byte
    inc ptr+1
    lda ptr+1
    cmp #7
    bne low_byte
    lda #0
    sta $d03f
    rts
low_read: .byte 0

relocate_extras:
    ldx #0
relocate_extra_byte:
    cpx #224
    bcs relocate_skip_2
    lda $6900,x
    sta $0200,x
relocate_skip_2:
    cpx #52
    bcc relocate_skip_3
    lda $6a00,x
    sta $0300,x
relocate_skip_3:
    lda $6b00,x
    sta $0400,x
    lda $6c00,x
    sta $0500,x
    cpx #192
    bcs relocate_skip_6
    lda $6d00,x
    sta $0600,x
relocate_skip_6:
    jsr relocate_palette_byte
    lda $6e00,x
    sta $cf00,x
    cpx #250
    bcs relocate_skip_f
    lda $6f00,x
    sta $ff00,x
relocate_skip_f:
    inx
    bne relocate_extra_byte
    rts


; A core without the optional auxiliary CPU still supports quarter turns.
rotate_fallback:
    lda new_width
    sta worker_header+8
    lda new_height
    sta worker_header+9
    lda #0
    sta worker_lease
    lda #$34
    sta $01
    jsr rotate_cpu
    lda #$35
    sta $01
    jmp worker_commit
rotation_source:
    lda brush_height
    sec
    sbc #1
    sbc brush_col
    jsr cache_row_a
    ldy worker_row
    jmp cache_get

rotate_cpu_store:
    ldy #0
    sta (work_ptr),y
    inc work_ptr
    bne rotate_cpu_stored
    inc work_ptr+1
rotate_cpu_stored:
    rts

rotate_arm_checked:
    jsr inside
    bcs rotate_arm_canvas
    rts
rotate_arm_canvas:
    jmp rotate_arm

rotate_region_bottom:
    lda brush_region_y
    clc
    adc brush_region_height
    cmp #182
    bcs rotate_region_done
    inc brush_region_height
rotate_region_done:
    rts
