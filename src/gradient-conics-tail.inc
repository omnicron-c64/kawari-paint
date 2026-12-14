gradient_conic_compare:
    lda $cb00,x
    cmp gradient_max+1
    bcc gradient_conic_next
    bne gradient_conic_max
    lda $ca00,x
    cmp gradient_max
    bcc gradient_conic_next
gradient_conic_max:
    lda $cb00,x
    sta gradient_max+1
    lda $ca00,x
    sta gradient_max
    jmp gradient_conic_next
gradient_conic_y:
    lda gradient_min+1
    beq gradient_conic_y_max
    stx gradient_min
    lda #0
    sta gradient_min+1
gradient_conic_y_max:
    stx gradient_max
gradient_conic_next:
    inx
    cpx #200
    beq pr_wide_auto_2
    jmp gradient_conic_row
pr_wide_auto_2:
    jmp gradient_build
gradient_conic_done:
    rts
