; Thresholds are generated once per shape by the checked REU math module.
gradient_build:
    lda #1
    sta pc_action
    ldy #$18
    lda #$90
    jsr reu_workspace
    lda #2
    jsr module_load
    bcs gradient_module_failed
    jsr $cb00
    jmp gradient_workspace_restore
gradient_module_failed:
    lda #0
    sta gradient_count
    lda foreground
    sta gradient_low
gradient_workspace_restore:
    ldy #$18
    lda #$91
    jmp reu_workspace
gradient_color:
    lda px
    sta gradient_position
    lda px+1
    sta gradient_position+1
    lda gradient_mode
    cmp #2
    bne gradient_find
    lda py
    sta gradient_position
    lda #0
    sta gradient_position+1
gradient_find:
    ldx #0
gradient_find_next:
    cpx gradient_count
    beq gradient_color_ready
    lda gradient_position
    sec
    sbc gradient_threshold_lo,x
    lda gradient_position+1
    sbc gradient_threshold_hi,x
    bcc gradient_color_ready
    inx
    bne gradient_find_next
gradient_color_ready:
    txa
    clc
    adc gradient_low
    rts
