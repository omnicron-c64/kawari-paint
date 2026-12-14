; Per-row extrema reuse disk workspace (no file operation runs during a gesture); no VRAM ownership is borrowed.
g_minlo = $c800
g_minhi = $c900
g_maxlo = $ca00
g_maxhi = $cb00
g_valid = $cc00
g_fill_init:
    lda geometry_filled
    beq g_fill_done
    lda #0
    ldx #0
g_fill_clear:
    sta g_valid,x
    inx
    cpx #200
    bne g_fill_clear
g_fill_done:
    rts
g_collect:
    lda g_oy+1
    bne g_fill_done
    lda g_oy
    cmp #200
    bcs g_fill_done
    tax
    lda g_valid,x
    bne g_collect_min
    lda #1
    sta g_valid,x
    lda g_ox
    sta g_minlo,x
    sta g_maxlo,x
    lda g_ox+1
    sta g_minhi,x
    sta g_maxhi,x
    rts
g_collect_min:
    lda g_ox
    sec
    sbc g_minlo,x
    lda g_ox+1
    sbc g_minhi,x
    bvc g_collect_min_sign
    eor #$80
g_collect_min_sign:
    bpl g_collect_max
    lda g_ox
    sta g_minlo,x
    lda g_ox+1
    sta g_minhi,x
g_collect_max:
    lda g_maxlo,x
    sec
    sbc g_ox
    lda g_maxhi,x
    sbc g_ox+1
    bvc g_collect_max_sign
    eor #$80
g_collect_max_sign:
    bpl g_fill_done
    lda g_ox
    sta g_maxlo,x
    lda g_ox+1
    sta g_maxhi,x
    rts
g_fill_finish:
    lda geometry_filled
    beq g_fill_done
    jsr geometry_gradient
    lda #0
    sta g_fill_row
    sta g_fill_min
    lda #63
    sta g_fill_max
g_fill_next:
    ldx g_fill_row
    lda g_valid,x
    beq g_fill_skip
g_fill_y_ready:
    lda g_minlo,x
    sta fill_left
    lda g_minhi,x
    sta fill_left+1
    bmi g_fill_left_clip
    bne g_fill_left_ready
    lda fill_left
    cmp g_fill_min
    bcs g_fill_left_ready
g_fill_left_clip:
    lda g_fill_min
    sta fill_left
    lda #0
    sta fill_left+1
g_fill_left_ready:
    lda g_maxhi,x
    bmi g_fill_skip
    cmp #1
    bcc g_fill_right_copy
    bne g_fill_right_clip
    lda g_maxlo,x
    cmp g_fill_max
    bcc g_fill_right_copy
    beq g_fill_right_copy
g_fill_right_clip:
    lda #1
    sta fill_right+1
    lda g_fill_max
    sta fill_right
    jmp g_fill_span
g_fill_right_copy:
    lda g_maxlo,x
    sta fill_right
    lda g_maxhi,x
    sta fill_right+1
g_fill_span:
    lda fill_right
    sec
    sbc fill_left
    lda fill_right+1
    sbc fill_left+1
    bcc g_fill_skip
    lda g_fill_row
    sta fill_row
    sta fill_bottom
    jsr geometry_span
g_fill_skip:
    inc g_fill_row
    lda g_fill_row
    cmp #200
    beq g_fill_complete
    jmp g_fill_next
g_fill_complete:
    rts
g_fill_row: .byte 0
g_fill_min: .byte 0
g_fill_max: .byte 63
