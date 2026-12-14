; Packed modules 5/7 are last-use bootstrap images. All earlier sources whose
; RAM overlaps $8000 are already cached before this decoder borrows it.
boot_unpack:
    lda module_boot_lo,x
    sta work_ptr
    lda module_boot_hi,x
    sta work_ptr+1
    lda module_packed_lo,x
    sta bu_left
    lda module_packed_hi,x
    sta bu_left+1
    lda module_length_lo,x
    sta bu_out
    lda module_length_hi,x
    sta bu_out+1
    lda #0
    sta ptr
    lda #$80
    sta ptr+1
bu_token:
    jsr bu_get
    bcs bu_bad
    tax
    and #127
    clc
    adc #1
    sta bu_count
    txa
    bpl bu_literal
    inc bu_count
    inc bu_count
    jsr bu_get
    bcs bu_bad
    sta bu_distance
    jsr bu_get
    bcs bu_bad
    sta bu_distance+1
    ora bu_distance
    beq bu_bad
    lda ptr
    sec
    sbc bu_distance
    sta addr
    lda ptr+1
    sbc bu_distance+1
    cmp #$80
    bcc bu_bad
    sta addr+1
bu_match:
    ldy #0
    lda (addr),y
    jsr bu_emit
    bcs bu_bad
    inc addr
    bne bu_match_count
    inc addr+1
bu_match_count:
    dec bu_count
    bne bu_match
    beq bu_next
bu_literal:
    jsr bu_get
    bcs bu_bad
    jsr bu_emit
    bcs bu_bad
    dec bu_count
    bne bu_literal
bu_next:
    lda bu_out
    ora bu_out+1
    bne bu_token
    lda bu_left
    ora bu_left+1
    bne bu_bad
    clc
    rts
bu_bad:
    sec
    rts
bu_get:
    lda bu_left
    ora bu_left+1
    beq bu_bad
    lda bu_left
    bne bu_get_low
    dec bu_left+1
bu_get_low:
    dec bu_left
    ldy #0
    lda (work_ptr),y
    inc work_ptr
    bne bu_get_done
    inc work_ptr+1
bu_get_done:
    clc
    rts
bu_emit:
    pha
    lda bu_out
    ora bu_out+1
    beq bu_emit_bad
    lda bu_out
    bne bu_emit_low
    dec bu_out+1
bu_emit_low:
    dec bu_out
    pla
    ldy #0
    sta (ptr),y
    inc ptr
    bne bu_emit_done
    inc ptr+1
bu_emit_done:
    clc
    rts
bu_emit_bad:
    pla
    sec
    rts
bu_left: .word 0
bu_out: .word 0
bu_distance: .word 0
bu_count: .byte 0
