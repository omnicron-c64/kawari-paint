; Filled conics already collected clipped-Y row extrema in saved workspace.
gradient_conic_bounds:
    lda gradient_mode
    bne pr_wide_auto_4
    jmp gradient_conic_done
pr_wide_auto_4:
    lda #255
    sta gradient_min
    sta gradient_min+1
    lda #0
    sta gradient_max
    sta gradient_max+1
    ldx #0
gradient_conic_row:
    lda $cc00,x
    bne pr_wide_auto_6
    jmp gradient_conic_next
pr_wide_auto_6:
    lda gradient_mode
    cmp #2
    bne pr_wide_auto_8
    jmp gradient_conic_y
pr_wide_auto_8:
    lda $c900,x
    bmi gradient_conic_zero
    cmp gradient_min+1
    bcc gradient_conic_min
    bne gradient_conic_right
    lda $c800,x
    cmp gradient_min
    bcs gradient_conic_right
gradient_conic_min:
    lda $c900,x
    sta gradient_min+1
    lda $c800,x
    sta gradient_min
    jmp gradient_conic_right
gradient_conic_zero:
    lda #0
    sta gradient_min
    sta gradient_min+1
gradient_conic_right:
    lda $cb00,x
    bpl pr_wide_auto_10
    jmp gradient_conic_next
pr_wide_auto_10:
    cmp #1
    bcs pr_wide_auto_12
    jmp gradient_conic_compare
pr_wide_auto_12:
    bne gradient_conic_clip
    lda $ca00,x
    cmp #64
    bcs pr_wide_auto_16
    jmp gradient_conic_compare
pr_wide_auto_16:
gradient_conic_clip:
    lda #63
    sta gradient_max
    lda #1
    sta gradient_max+1
    beq pr_wide_auto_18
    jmp gradient_conic_next
pr_wide_auto_18:
