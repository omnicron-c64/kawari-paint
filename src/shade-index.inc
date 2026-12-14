shade_index:
    sta shade_value
    jsr range_offset
    lda shade_value
    cmp range_records,x
    bcc shade_unchanged
    cmp range_records+1,x
    bcc shade_inside
    bne shade_unchanged
shade_inside:
    ldy shade_direction
    bne shade_lower
    cmp range_records+1,x
    beq shade_unchanged
    clc
    adc #1
    clc
    rts
shade_lower:
    cmp range_records,x
    beq shade_unchanged
    sec
    sbc #1
    clc
    rts
shade_unchanged:
    sec
    rts
