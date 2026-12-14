.include "build/resident-equates.inc"
.org $cb00
pc_entry:
    lda pc_action
    beq pc_convert
    jmp pc_gradient_build
pc_convert:
    lda pal_yuv_on
    bne pal_far_51
    rts
pal_far_51:
    lda pal_slot
    asl a
    asl a
    sta pal_reg
    lda #128
    sta pal_sum
    lda #0
    sta pal_sum+1
    sta pal_index
pal_rgb_read:
    jsr pal_read
    ldx pal_index
    sta pal_rgb,x
    ldy pal_weights,x
    jsr pc_mul8
    clc
    lda math_result
    adc pal_sum
    sta pal_sum
    lda math_result+1
    adc pal_sum+1
    sta pal_sum+1
    inc pal_reg
    inc pal_index
    lda pal_index
    cmp #3
    bcc pal_rgb_read
    ; Integer Rec.601 Y and signed U,V, scaled from the six-bit RGB values.
    ldx #1
pal_uv:
    ldy pal_uv_sources,x
    lda pal_rgb,y
    sec
    sbc pal_sum+1
    php
    bcs pal_uv_abs
    eor #255
    clc
    adc #1
pal_uv_abs:
    ldy pal_uv_weights,x
    jsr pc_mul8
    ldx pal_uv_index
    lda math_result+1
    sta pal_uv_values,x
    plp
    lda #0
    rol a
    sta pal_uv_sign,x
    dec pal_uv_index
    ldx pal_uv_index
    bpl pal_uv
    lda #1
    sta pal_uv_index
    ; Hue from atan(min/max); exact quadrant, 65-entry angle table.
    lda pal_uv_values
    cmp pal_uv_values+1
    bcs pal_u_major
    lda pal_uv_values
    ldy pal_uv_values+1
    jsr pc_ratio
    lda #64
    sec
    sbc pal_angle
    bcs pal_angle_ready
pal_u_major:
    lda pal_uv_values+1
    ldy pal_uv_values
    jsr pc_ratio
    lda pal_angle
pal_angle_ready:
    ldx pal_uv_sign
    bne pal_positive_u
    eor #255
    clc
    adc #129
pal_positive_u:
    ldx pal_uv_sign+1
    bne pal_positive_v
    eor #255
    clc
    adc #1
pal_positive_v:
    sta pal_phase
    ; Euclidean chroma magnitude via integer square root of U*U + V*V.
    lda pal_uv_values
    tay
    jsr pc_mul8
    lda math_result
    sta pal_square
    lda math_result+1
    sta pal_square+1
    lda pal_uv_values+1
    tay
    jsr pc_mul8
    clc
    lda math_result
    adc pal_square
    sta pal_square
    lda math_result+1
    adc pal_square+1
    sta pal_square+1
    lda #1
    sta pal_odd
    lda #0
    sta pal_magnitude
pal_sqrt:
    sec
    lda pal_square
    sbc pal_odd
    sta pal_square
    lda pal_square+1
    sbc #0
    bcc pal_sqrt_done
    sta pal_square+1
    inc pal_magnitude
    inc pal_odd
    inc pal_odd
    bne pal_sqrt
pal_sqrt_done:
    lda pal_magnitude
    ldy #50
    jsr pc_mul8
    clc
    lda math_result
    adc #31
    sta math_a
    lda math_result+1
    adc #0
    sta math_a+1
    lda #63
    sta math_b
    jsr math_div
    lda math_result
    cmp #16
    bcc pal_amp_ok
    lda #15
pal_amp_ok:
    sta pal_amplitude
    ldx pal_sum+1
    lda pal_gamma,x
    pha
    lda #63
    sec
    sbc pal_black
    tay
    pla
    jsr pc_mul8
    lda math_result
    clc
    adc #128
    lda math_result+1
    adc pal_black
    sta pal_luma
    lda pal_slot
    clc
    adc #$a0
    sta pal_address
    lda pal_luma
    jsr pal_overlay_write
    lda pal_slot
    clc
    adc #$b0
    sta pal_address
    lda pal_phase
    jsr pal_overlay_write
    lda pal_slot
    clc
    adc #$c0
    sta pal_address
    lda pal_amplitude
    jmp pal_overlay_write
pc_mul8:
    sta math_a
    sty math_b
    lda #0
    sta math_a+1
    sta math_b+1
    jmp math_mul
pc_ratio:
    sty math_b
    ldy #0
    sty math_b+1
    sty math_a+1
    asl a
    rol math_a+1
    asl a
    rol math_a+1
    asl a
    rol math_a+1
    asl a
    rol math_a+1
    asl a
    rol math_a+1
    asl a
    rol math_a+1
    sta math_a
    lda math_b
    beq pal_no_chroma
    jsr math_div
    ldx math_result
    lda pal_atan,x
    sta pal_angle
    rts
pal_no_chroma:
    lda #0
    sta pal_angle
    rts
pal_weights: .byte 77,150,29
pal_uv_sources: .byte 2,0
pal_uv_weights: .byte 126,225
pal_rgb: .byte 0,0,0
pal_sum: .word 0
pal_square: .word 0
pal_uv_values: .byte 0,0
pal_uv_sign: .byte 0,0
pal_uv_index: .byte 1
pal_gamma:
.incbin "build/palette-gamma.bin"
pal_atan:
.incbin "build/palette-atan.bin"
.include "src/gradient-build.inc"
pc_end:
