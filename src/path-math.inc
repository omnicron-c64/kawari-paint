; Intersection floor X and remainder flag using unsigned hardware MUL/DIV.
path_intersection:
    ldx p_lo
    lda p_row
    sec
    sbc p_y,x
    sta math_a
    lda #0
    sta math_a+1
    sta p_negative
    ldy p_hi
    lda p_xlo,y
    sec
    sbc p_xlo,x
    sta math_b
    lda p_xhi,y
    sbc p_xhi,x
    sta math_b+1
    bpl path_dx_ready
    inc p_negative
    lda #0
    sec
    sbc math_b
    sta math_b
    lda #0
    sbc math_b+1
    sta math_b+1
path_dx_ready:
    jsr math_mul
    lda math_result
    sta math_a
    lda math_result+1
    sta math_a+1
    ldy p_hi
    ldx p_lo
    lda p_y,y
    sec
    sbc p_y,x
    sta math_b
    lda #0
    sta math_b+1
    jsr math_div
    lda #0
    sta p_fraction
    lda $d02f
    ora $d030
    beq path_fraction_ready
    inc p_fraction
path_fraction_ready:
    ldx p_lo
    lda p_negative
    bne path_intersection_negative
    lda p_xlo,x
    clc
    adc math_result
    sta p_cross
    lda p_xhi,x
    adc math_result+1
    sta p_cross+1
    rts
path_intersection_negative:
    lda p_xlo,x
    sec
    sbc math_result
    sta p_cross
    lda p_xhi,x
    sbc math_result+1
    sta p_cross+1
    lda p_cross
    sec
    sbc p_fraction
    sta p_cross
    lda p_cross+1
    sbc #0
    sta p_cross+1
    rts
