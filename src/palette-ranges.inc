; Canonical settings, independent of displayed cycle phase and painting undo.
cycle_tick:
    lda range_cycle
    bne pr_wide_auto_0
    jmp cycle_tick_done
pr_wide_auto_0:
    lda module_active
    beq cycle_live
    cmp #5
    bne cycle_tick_done
cycle_live:
    lda cycle_ready
    bne cycle_clock
    jsr pal_yuv_probe
    ldx #47
cycle_capture:
    txa
    clc
    adc #$a0
    jsr pal_overlay_read
    sta cycle_yuv,x
    dex
    bpl cycle_capture
    lda #0
    sta cycle_phase
    sta cycle_clock_count
    inc cycle_ready
cycle_clock:
    jsr range_offset
    inc cycle_clock_count
    lda cycle_clock_count
    cmp range_records+2,x
    bcc cycle_tick_done
    lda #0
    sta cycle_clock_count
    lda range_records+1,x
    sec
    sbc range_records,x
    sta cycle_size
    inc cycle_size
    lda range_records+3,x
    bne cycle_reverse
    inc cycle_phase
    lda cycle_phase
    cmp cycle_size
    bcc cycle_apply
    lda #0
    sta cycle_phase
    beq cycle_apply
cycle_reverse:
    lda cycle_phase
    bne cycle_decrease
    lda cycle_size
    sta cycle_phase
cycle_decrease:
    dec cycle_phase
    jmp cycle_apply
cycle_suspend:
    lda cycle_ready
    beq cycle_tick_done
    lda #0
    sta cycle_phase
    jsr cycle_apply
    lda #0
    sta cycle_ready
cycle_tick_done:
    rts
cycle_apply:
    jsr range_offset
    lda range_records,x
    sta cycle_low
    sta cycle_dest
    lda range_records+1,x
    sta cycle_high
    sec
    sbc cycle_low
    clc
    adc #1
    sta cycle_size
cycle_slot:
    lda cycle_dest
    sec
    sbc cycle_phase
    bcc cycle_wrap
    cmp cycle_low
    bcs cycle_source
cycle_wrap:
    clc
    adc cycle_size
cycle_source:
    sta cycle_src
    lda #0
    sta cycle_channel
cycle_rgb:
    lda cycle_src
    asl a
    asl a
    clc
    adc cycle_channel
    tay
    lda pal_rgb_shadow,y
    pha
    lda cycle_dest
    asl a
    asl a
    clc
    adc cycle_channel
    adc #$40
    sta pal_address
    pla
    jsr pal_overlay_write
    lda pal_yuv_on
    beq cycle_next_channel
    lda cycle_channel
    asl a
    asl a
    asl a
    asl a
    clc
    adc cycle_src
    tay
    lda cycle_yuv,y
    pha
    lda cycle_channel
    asl a
    asl a
    asl a
    asl a
    clc
    adc cycle_dest
    adc #$a0
    sta pal_address
    pla
    jsr pal_overlay_write
cycle_next_channel:
    inc cycle_channel
    lda cycle_channel
    cmp #3
    bne cycle_rgb
    inc cycle_dest
    lda cycle_high
    cmp cycle_dest
    bcs cycle_slot
    rts
cycle_yuv: .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
shade_direction: .byte 0
shade_value: .byte 0
