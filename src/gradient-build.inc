pc_gradient_build:
    jsr range_offset
    lda range_records,x
    sta gradient_low
    lda range_records+1,x
    sec
    sbc gradient_low
    sta gradient_count
    beq pc_gradient_done
    lda gradient_max
    sec
    sbc gradient_min
    sta pc_extent
    lda gradient_max+1
    sbc gradient_min+1
    sta pc_extent+1
    ora pc_extent
    beq pc_gradient_flat
    lda #1
    sta pc_step
pc_gradient_threshold:
    lda pc_extent
    sta math_a
    lda pc_extent+1
    sta math_a+1
    lda pc_step
    sta math_b
    lda #0
    sta math_b+1
    jsr math_mul
    lda gradient_count
    sec
    sbc #1
    clc
    adc math_result
    sta math_a
    lda math_result+1
    adc #0
    sta math_a+1
    lda gradient_count
    sta math_b
    jsr math_div
    ldx pc_step
    dex
    lda math_result
    clc
    adc gradient_min
    sta gradient_threshold_lo,x
    lda math_result+1
    adc gradient_min+1
    sta gradient_threshold_hi,x
    inc pc_step
    lda gradient_count
    cmp pc_step
    bcs pc_gradient_threshold
pc_gradient_done:
    rts
pc_gradient_flat:
    lda #0
    sta gradient_count
    rts
pc_extent: .word 0
pc_step: .byte 0
