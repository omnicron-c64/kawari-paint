pe_click:
    lda pointer_y
    cmp #190
    bcc pr_wide_auto_20
    jmp pe_done
pr_wide_auto_20:
    lda pal_held
    beq pr_wide_auto_22
    jmp pe_done
pr_wide_auto_22:
    lda #1
    sta pal_held
    jsr range_offset
    lda pointer_x
    cmp #64
    bcs pr_wide_auto_24
    jmp pe_done
pr_wide_auto_24:
    lda pointer_y
    cmp #162
    bcs pe_fill_click
    lda pointer_x
    cmp #128
    bcs pe_endpoints
    sec
    sbc #64
    lsr a
    lsr a
    lsr a
    lsr a
    sta range_index
    jmp pal_show
pe_endpoints:
    cmp #160
    bcs pe_high_click
    lda pal_slot
    sta range_records,x
    cmp range_records+1,x
    bcs pr_wide_auto_26
    jmp pe_show_after
pr_wide_auto_26:
    sta range_records+1,x
    jmp pe_show_after
pe_high_click:
    cmp #192
    bcc pr_wide_auto_28
    jmp pe_spread
pr_wide_auto_28:
    lda pal_slot
    sta range_records+1,x
    cmp range_records,x
    bcs pe_show_after
    sta range_records,x
    jmp pe_show_after
pe_fill_click:
    cmp #176
    bcs pe_cycle_click
    lda pointer_x
    cmp #160
    bcs pe_shade_click
    sec
    sbc #64
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    sta gradient_mode
    lda #0
    sta shade_mode
    beq pe_show_after
pe_shade_click:
    lda shade_mode
    eor #1
    sta shade_mode
    lda #0
    sta gradient_mode
    beq pe_show_after
pe_cycle_click:
    lda pointer_x
    cmp #104
    bcc pe_cycle_toggle
    cmp #112
    bcc pe_done
    cmp #136
    bcs pe_rate_up
    lda range_records+2,x
    cmp #1
    beq pe_done
    dec range_records+2,x
    bne pe_show_after
pe_rate_up:
    cmp #144
    bcc pe_done
    cmp #168
    bcs pe_direction
    lda range_records+2,x
    cmp #60
    beq pe_done
    inc range_records+2,x
    bne pe_show_after
pe_direction:
    cmp #176
    bcc pe_done
    lda range_records+3,x
    eor #1
    sta range_records+3,x
    jmp pe_show_after
pe_cycle_toggle:
    lda range_cycle
    eor #1
    sta range_cycle
pe_show_after:
    jmp pal_show
pe_done:
    rts
pe_spread:
    lda range_records,x
    sta pe_low
    lda range_records+1,x
    sec
    sbc pe_low
    sta pe_steps
    beq pe_done
    lda #0
    sta pe_channel
pe_end_color:
    lda pe_low
    asl a
    asl a
    clc
    adc pe_channel
    sta pal_reg
    jsr pal_read
    ldx pe_channel
    sta pe_start,x
    jsr range_offset
    lda range_records+1,x
    asl a
    asl a
    clc
    adc pe_channel
    sta pal_reg
    jsr pal_read
    ldx pe_channel
    sta pe_finish,x
    inc pe_channel
    lda pe_channel
    cmp #3
    bne pe_end_color
    lda #0
    sta pe_step
pe_spread_slot:
    lda #0
    sta pe_channel
pe_spread_channel:
    lda pe_steps
    sec
    sbc pe_step
    tay
    ldx pe_channel
    lda pe_start,x
    jsr pal_mul8
    lda math_result
    sta pe_sum
    lda math_result+1
    sta pe_sum+1
    ldx pe_channel
    lda pe_finish,x
    ldy pe_step
    jsr pal_mul8
    lda pe_steps
    lsr a
    clc
    adc math_result
    sta math_result
    lda math_result+1
    adc #0
    sta math_result+1
    lda math_result
    clc
    adc pe_sum
    sta math_a
    lda math_result+1
    adc pe_sum+1
    sta math_a+1
    lda pe_steps
    sta math_b
    lda #0
    sta math_b+1
    jsr math_div
    lda math_result
    sta pal_value
    lda pe_low
    clc
    adc pe_step
    sta pal_slot
    asl a
    asl a
    clc
    adc pe_channel
    sta pal_reg
    jsr pal_write
    inc pe_channel
    lda pe_channel
    cmp #3
    beq pr_wide_auto_30
    jmp pe_spread_channel
pr_wide_auto_30:
    jsr pal_yuv_slot
    inc pe_step
    lda pe_steps
    cmp pe_step
    bcc pr_wide_auto_32
    jmp pe_spread_slot
pr_wide_auto_32:
    jmp pal_show
pe_show:
    jsr range_offset
    lda range_records,x
    tay
    lda prefs_hex_chars,y
    sta pe_ranges+19
    lda range_records+1,x
    tay
    lda prefs_hex_chars,y
    sta pe_ranges+27
    lda range_records+2,x
    pha
    lsr a
    lsr a
    lsr a
    lsr a
    tay
    lda prefs_hex_chars,y
    sta pe_cycle_text+19
    pla
    and #15
    tay
    lda prefs_hex_chars,y
    sta pe_cycle_text+20
    lda #62
    ldy range_records+3,x
    beq pe_direction_ready
    lda #60
pe_direction_ready:
    sta pe_cycle_text+33
    lda #70
    ldy range_cycle
    beq pe_cycle_label
    lda #78
pe_cycle_label:
    sta pe_cycle_text+4
    lda #70
    cpy #0
    beq pe_cycle_label_two
    lda #32
pe_cycle_label_two:
    sta pe_cycle_text+5
    lda #0
    sta ui_text_fg
    lda #1
    sta ui_text_bg
    lda #32
    sta ui_text_x
    lda #152
    sta ui_text_y
    lda #<pe_ranges
    sta ui_str
    lda #>pe_ranges
    sta ui_str+1
    jsr ui_text
    lda #32
    sta ui_text_x
    lda #166
    sta ui_text_y
    lda #<pe_fills
    sta ui_str
    lda #>pe_fills
    sta ui_str+1
    jsr ui_text
    lda #32
    sta ui_text_x
    lda #180
    sta ui_text_y
    lda #<pe_cycle_text
    sta ui_str
    lda #>pe_cycle_text
    sta ui_str+1
    jsr ui_text
    ; Active range and fill/shade choices retain visible highlights.
    lda range_index
    clc
    adc #49
    sta pe_selected+1
    lda range_index
    asl a
    asl a
    asl a
    clc
    adc #32
    sta ui_text_x
    lda #152
    sta ui_text_y
    lda #3
    sta ui_text_fg
    lda #<pe_selected
    sta ui_str
    lda #>pe_selected
    sta ui_str+1
    jsr ui_text
    lda #32
    sta ui_byte_x
    lda #96
    sta ui_width
    lda #1
    sta ui_height
    ldx #173
    lda #$11
    jsr ui_box
    lda gradient_mode
    asl a
    asl a
    asl a
    asl a
    clc
    adc #32
    ldx shade_mode
    beq pe_fill_marker
    lda #80
pe_fill_marker:
    sta ui_byte_x
    lda #10
    sta ui_width
    lda #1
    sta ui_height
    ldx #173
    lda #$33
    jmp ui_box
pe_ranges: .text "R1  R2  R3  R4  LO 0    HI F    SPREAD"
.byte 0
pe_fills: .text "SOLID   HORIZ   VERT    SHADE"
.byte 0
pe_cycle_text: .text "CY OFF      - RATE 06 +      DIR > "
.byte 0
pe_selected: .text "R1"
.byte 0
pe_saved: .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
pe_low: .byte 0
pe_steps: .byte 0
pe_step: .byte 0
pe_channel: .byte 0
pe_start: .byte 0,0,0
pe_finish: .byte 0,0,0
pe_sum: .word 0
