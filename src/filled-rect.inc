; Filled rectangle: packed CPU rows plus Kawari block fill per visible row.
; Only the two partial boundary bytes need separate VRAM writes.
draw_filled_rect:
    lda worker_busy
    beq filled_rect_idle
    rts
filled_rect_idle:
    lda anchor_x
    sta px
    lda anchor_x+1
    sta px+1
    lda anchor_y
    sta py
    jsr point_inside
    bcs filled_first_inside
    rts
filled_first_inside:
    lda end_x
    sta px
    lda end_x+1
    sta px+1
    lda end_y
    sta py
    jsr point_inside
    bcs filled_second_inside
    rts
filled_second_inside:
    lda anchor_y
    cmp end_y
    bcc filled_y_sorted
    lda end_y
filled_y_sorted:
    sta fill_row
    lda anchor_y
    cmp end_y
    bcs filled_y_bottom
    lda end_y
filled_y_bottom:
    sta fill_bottom
    lda anchor_x
    sec
    sbc end_x
    lda anchor_x+1
    sbc end_x+1
    bcs filled_reverse_x
    lda anchor_x
    sta fill_left
    lda anchor_x+1
    sta fill_left+1
    lda end_x
    sta fill_right
    lda end_x+1
    sta fill_right+1
    jmp filled_x_ready
filled_reverse_x:
    lda end_x
    sta fill_left
    lda end_x+1
    sta fill_left+1
    lda anchor_x
    sta fill_right
    lda anchor_x+1
    sta fill_right+1
filled_x_ready:
    lda gradient_mode
    ora shade_mode
    beq filled_effects_off
    lda layer_erase
    bne filled_effects_off
    lda tool
    cmp #5
    beq filled_effects_go
    cmp #9
    beq filled_effects_go
    cmp #10
    bne filled_effects_off
filled_effects_go:
    jmp gradient_span
filled_effects_off:
    lda fb_active
    beq filled_normal
    jmp (fb_span_vector)
filled_normal:
    jsr layer_can_paint
    bcc filled_layer_allowed
    rts
filled_layer_allowed:
    lda fill_left
    and #1
    sta fill_left_odd
    lda fill_left+1
    lsr a
    lda fill_left
    ror a
    sta fill_byte_x
    lda fill_right+1
    lsr a
    lda fill_right
    ror a
    sec
    sbc fill_byte_x
    clc
    adc #1
    sta fill_count
    lda fill_right
    and #1
    eor #1
    sta fill_right_even
    lda ink
    jsr duplicate_nibble
    sta fill_packed
filled_row:
    ldx fill_row
    lda row_lo,x
    clc
    adc fill_byte_x
    sta addr
    sta ptr
    lda row_hi,x
    adc #0
    sta addr+1
    clc
    adc #$40
    sta ptr+1
    ldy #0
    lda (ptr),y
    and #$f0
    sta fill_save_left
    ldy fill_count
    dey
    lda (ptr),y
    and #15
    sta fill_save_right
    ldy #0
    lda fill_packed
filled_shadow:
    sta (ptr),y
    iny
    cpy fill_count
    bne filled_shadow
    lda fill_left_odd
    beq filled_fix_right
    lda fill_save_left
    ora ink
    ldy #0
    sta (ptr),y
filled_fix_right:
    lda fill_right_even
    beq filled_accelerate
    lda fill_packed
    and #$f0
    ora fill_save_right
    ldy fill_count
    dey
    sta (ptr),y
filled_accelerate:
    jsr layer_cover_span
    jmp filled_row_done
filled_row_done:
    lda fill_row
    cmp fill_bottom
    beq filled_done
    inc fill_row
    jmp filled_row
filled_done:
    rts

fill_left: .word 0
fill_right: .word 0
fill_row: .byte 0
fill_bottom: .byte 0
fill_byte_x: .byte 0
fill_count: .byte 0
fill_left_odd: .byte 0
fill_right_even: .byte 0
fill_save_left: .byte 0
fill_save_right: .byte 0
fill_packed: .byte 0
