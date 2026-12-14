; Integer midpoint circles and Zingl bounding-box ellipses.
; Signed 32-bit error terms prevent overflow at full 320x200 dimensions.
circle_engine:
        lda end_x
        sec
        sbc anchor_x
        sta g_x
        lda end_x+1
        sbc anchor_x+1
        sta g_x+1
        bpl circle_dx_ready
        lda #0
        sec
        sbc g_x
        sta g_x
        lda #0
        sbc g_x+1
        sta g_x+1
circle_dx_ready:
        lda end_y
        sec
        sbc anchor_y
        bcs circle_dy_ready
        eor #$ff
        clc
        adc #1
circle_dy_ready:
        sta g_y
        lda #0
        sta g_y+1
    lda g_x+0
    sta math_a+0
    lda g_x+1
    sta math_a+1
    lda g_x+0
    sta math_b+0
    lda g_x+1
    sta math_b+1
    jsr geometry_mul
    lda g_result+0
    sta g_sum+0
    lda g_result+1
    sta g_sum+1
    lda g_result+2
    sta g_sum+2
    lda g_result+3
    sta g_sum+3
    lda g_y+0
    sta math_a+0
    lda g_y+1
    sta math_a+1
    lda g_y+0
    sta math_b+0
    lda g_y+1
    sta math_b+1
    jsr geometry_mul
    clc
    lda g_sum+0
    adc g_result+0
    sta g_sum+0
    lda g_sum+1
    adc g_result+1
    sta g_sum+1
    lda g_sum+2
    adc g_result+2
    sta g_sum+2
    lda g_sum+3
    adc g_result+3
    sta g_sum+3
    lda #0
    sta g_radius+0
    sta g_radius+1
    lda #0
    sta g_bit
    lda #1
    sta g_bit+1
circle_sqrt:
    lda g_radius+0
    sta g_candidate+0
    lda g_radius+1
    sta g_candidate+1
    lda g_candidate
    ora g_bit
    sta g_candidate
    lda g_candidate+1
    ora g_bit+1
    sta g_candidate+1
    lda g_candidate+0
    sta math_a+0
    lda g_candidate+1
    sta math_a+1
    lda g_candidate+0
    sta math_b+0
    lda g_candidate+1
    sta math_b+1
    jsr geometry_mul
    lda g_result+3
    eor #$80
    sta g_cmp
    lda g_sum+3
    eor #$80
    cmp g_cmp
    bne circle_square_cmp_end
    lda g_sum+2
    cmp g_result+2
    bne circle_square_cmp_end
    lda g_sum+1
    cmp g_result+1
    bne circle_square_cmp_end
    lda g_sum+0
    cmp g_result+0
    bne circle_square_cmp_end
circle_square_cmp_end:
    bcc circle_sqrt_skip
    lda g_candidate+0
    sta g_radius+0
    lda g_candidate+1
    sta g_radius+1
circle_sqrt_skip:
    lsr g_bit+1
    ror g_bit
    lda g_bit
    ora g_bit+1
    bne circle_sqrt
    lda g_radius+0
    sta g_x+0
    lda g_radius+1
    sta g_x+1
    lda #0
    sta g_y+0
    sta g_y+1
    lda #1
    sec
    sbc g_radius
    sta g_error
    lda #0
    sbc g_radius+1
    sta g_error+1
circle_loop:
    lda #0
    sta g_octant
circle_octants:
    lda g_octant
    and #4
    beq circle_no_swap
    lda g_y+0
    sta g_ox+0
    lda g_y+1
    sta g_ox+1
    lda g_x+0
    sta g_oy+0
    lda g_x+1
    sta g_oy+1
    jmp circle_signs
circle_no_swap:
    lda g_x+0
    sta g_ox+0
    lda g_x+1
    sta g_ox+1
    lda g_y+0
    sta g_oy+0
    lda g_y+1
    sta g_oy+1
circle_signs:
    lda g_octant
    and #1
    beq circle_positive_x
    lda #0
    sec
    sbc g_ox
    sta g_ox
    lda #0
    sbc g_ox+1
    sta g_ox+1
circle_positive_x:
    lda g_octant
    and #2
    beq circle_positive_y
    lda #0
    sec
    sbc g_oy
    sta g_oy
    lda #0
    sbc g_oy+1
    sta g_oy+1
circle_positive_y:
    clc
    lda g_ox+0
    adc anchor_x+0
    sta g_ox+0
    lda g_ox+1
    adc anchor_x+1
    sta g_ox+1
    clc
    lda g_oy
    adc anchor_y
    sta g_oy
    lda g_oy+1
    adc #0
    sta g_oy+1
    jsr g_plot
    inc g_octant
    lda g_octant
    cmp #8
    beq circle_step
    jmp circle_octants
circle_step:
        inc g_y
        bne circle_y_ready
        inc g_y+1
circle_y_ready:
        lda g_error+1
        bmi circle_add_y
        lda g_x
        bne circle_x_low
        dec g_x+1
circle_x_low:
        dec g_x
        lda g_x
        asl a
        sta g_twice
        lda g_x+1
        rol a
        sta g_twice+1
        sec
        lda g_error
        sbc g_twice
        sta g_error
        lda g_error+1
        sbc g_twice+1
        sta g_error+1
circle_add_y:
        lda g_y
        asl a
        sta g_twice
        lda g_y+1
        rol a
        sta g_twice+1
        inc g_twice
        bne circle_add_ready
        inc g_twice+1
circle_add_ready:
        clc
        lda g_error
        adc g_twice
        sta g_error
        lda g_error+1
        adc g_twice+1
        sta g_error+1
circle_keep_x:
    lda g_x+1
    bmi g_shape_done
    lda g_x
    sec
    sbc g_y
    lda g_x+1
    sbc g_y+1
    bcc g_shape_done
    jmp circle_loop
g_shape_done:
    rts
; Signed output coordinates must be clipped before narrowing Y.
g_plot:
    lda geometry_filled
    beq g_plot_outline
    jmp g_collect
g_plot_outline:
    lda preview_mode
    bne g_plot_single
    lda pen_radius
    beq g_plot_single
    lda g_oy+1
    beq g_plot_positive
    cmp #$ff
    bne g_shape_done
    lda #0
    sec
    sbc pen_radius
    cmp g_oy
    bcc g_plot_narrow
    beq g_plot_narrow
    rts
g_plot_positive:
    lda #200
    clc
    adc pen_radius
    cmp g_oy
    bcc g_shape_done
    beq g_shape_done
    jmp g_plot_narrow
g_plot_single:
    lda g_oy+1
    bne g_shape_done
    lda g_oy
    cmp #200
    bcs g_shape_done
g_plot_narrow:
    lda g_oy
    sta py
    lda g_ox
    sta px
    lda g_ox+1
    sta px+1
    jmp geometry_dot
ellipse_engine:
    lda anchor_x
    sec
    sbc end_x
    lda anchor_x+1
    sbc end_x+1
    bcs ellipse_reverse_x
    lda anchor_x+0
    sta g_left+0
    lda anchor_x+1
    sta g_left+1
    lda end_x+0
    sta g_right+0
    lda end_x+1
    sta g_right+1
    jmp ellipse_sorted_x
ellipse_reverse_x:
    lda end_x+0
    sta g_left+0
    lda end_x+1
    sta g_left+1
    lda anchor_x+0
    sta g_right+0
    lda anchor_x+1
    sta g_right+1
ellipse_sorted_x:
    lda g_right+0
    sta g_a+0
    lda g_right+1
    sta g_a+1
    sec
    lda g_a+0
    sbc g_left+0
    sta g_a+0
    lda g_a+1
    sbc g_left+1
    sta g_a+1
    lda anchor_y
    cmp end_y
    bcc ellipse_sorted_y
    lda end_y
ellipse_sorted_y:
    sta g_top
    lda anchor_y
    cmp end_y
    bcs ellipse_bottom
    lda end_y
ellipse_bottom:
    sec
    sbc g_top
    sta g_b
    lda #0
    sta g_b+1
    lda g_a
    ora g_a+1
    beq ellipse_degenerate
    lda g_b
    bne ellipse_init
ellipse_degenerate:
    jmp geometry_line
ellipse_init:
    lda g_a+0
    sta math_a+0
    lda g_a+1
    sta math_a+1
    lda g_a+0
    sta math_b+0
    lda g_a+1
    sta math_b+1
    jsr geometry_mul
    lda g_result+0
    sta g_asq+0
    lda g_result+1
    sta g_asq+1
    lda g_result+2
    sta g_asq+2
    lda g_result+3
    sta g_asq+3
    lda g_b+0
    sta math_a+0
    lda g_b+1
    sta math_a+1
    lda g_b+0
    sta math_b+0
    lda g_b+1
    sta math_b+1
    jsr geometry_mul
    lda g_result+0
    sta g_bsq+0
    lda g_result+1
    sta g_bsq+1
    lda g_result+2
    sta g_bsq+2
    lda g_result+3
    sta g_bsq+3
    lda g_asq+0
    sta g_stepy+0
    lda g_asq+1
    sta g_stepy+1
    lda g_asq+2
    sta g_stepy+2
    lda g_asq+3
    sta g_stepy+3
    lda g_bsq+0
    sta g_stepx+0
    lda g_bsq+1
    sta g_stepx+1
    lda g_bsq+2
    sta g_stepx+2
    lda g_bsq+3
    sta g_stepx+3
    asl g_stepy
    rol g_stepy+1
    rol g_stepy+2
    rol g_stepy+3
    asl g_stepx
    rol g_stepx+1
    rol g_stepx+2
    rol g_stepx+3
    asl g_stepy
    rol g_stepy+1
    rol g_stepy+2
    rol g_stepy+3
    asl g_stepx
    rol g_stepx+1
    rol g_stepx+2
    rol g_stepx+3
    asl g_stepy
    rol g_stepy+1
    rol g_stepy+2
    rol g_stepy+3
    asl g_stepx
    rol g_stepx+1
    rol g_stepx+2
    rol g_stepx+3
    lda g_a+0
    sta g_candidate+0
    lda g_a+1
    sta g_candidate+1
    lda g_candidate
    bne g_dec_150
    dec g_candidate+1
g_dec_150:
    dec g_candidate
    lda g_candidate+0
    sta math_a+0
    lda g_candidate+1
    sta math_a+1
    lda g_bsq+0
    sta math_b+0
    lda g_bsq+1
    sta math_b+1
    jsr geometry_mul
    asl g_result
    rol g_result+1
    rol g_result+2
    rol g_result+3
    asl g_result
    rol g_result+1
    rol g_result+2
    rol g_result+3
    lda #0
    sta g_dx+0
    sta g_dx+1
    sta g_dx+2
    sta g_dx+3
    sec
    lda g_dx+0
    sbc g_result+0
    sta g_dx+0
    lda g_dx+1
    sbc g_result+1
    sta g_dx+1
    lda g_dx+2
    sbc g_result+2
    sta g_dx+2
    lda g_dx+3
    sbc g_result+3
    sta g_dx+3
    lda g_asq+0
    sta g_dy+0
    lda g_asq+1
    sta g_dy+1
    lda g_asq+2
    sta g_dy+2
    lda g_asq+3
    sta g_dy+3
    asl g_dy
    rol g_dy+1
    rol g_dy+2
    rol g_dy+3
    asl g_dy
    rol g_dy+1
    rol g_dy+2
    rol g_dy+3
    lda g_b
    and #1
    sta g_parity
    beq ellipse_dy_ready
    asl g_dy
    rol g_dy+1
    rol g_dy+2
    rol g_dy+3
ellipse_dy_ready:
    lda g_dx+0
    sta g_err+0
    lda g_dx+1
    sta g_err+1
    lda g_dx+2
    sta g_err+2
    lda g_dx+3
    sta g_err+3
    clc
    lda g_err+0
    adc g_dy+0
    sta g_err+0
    lda g_err+1
    adc g_dy+1
    sta g_err+1
    lda g_err+2
    adc g_dy+2
    sta g_err+2
    lda g_err+3
    adc g_dy+3
    sta g_err+3
    lda g_parity
    beq ellipse_err_ready
    clc
    lda g_err+0
    adc g_asq+0
    sta g_err+0
    lda g_err+1
    adc g_asq+1
    sta g_err+1
    lda g_err+2
    adc g_asq+2
    sta g_err+2
    lda g_err+3
    adc g_asq+3
    sta g_err+3
ellipse_err_ready:
    lda g_b
    clc
    adc #1
    lsr a
    clc
    adc g_top
    sta g_y0
    sec
    sbc g_parity
    sta g_y1
    lda #0
    sta g_y0+1
    sta g_y1+1
ellipse_loop:
    jsr ellipse_points
    lda g_err+0
    sta g_e2+0
    lda g_err+1
    sta g_e2+1
    lda g_err+2
    sta g_e2+2
    lda g_err+3
    sta g_e2+3
    asl g_e2
    rol g_e2+1
    rol g_e2+2
    rol g_e2+3
    lda g_e2+3
    eor #$80
    sta g_cmp
    lda g_dy+3
    eor #$80
    cmp g_cmp
    bne ellipse_cmpy_end
    lda g_dy+2
    cmp g_e2+2
    bne ellipse_cmpy_end
    lda g_dy+1
    cmp g_e2+1
    bne ellipse_cmpy_end
    lda g_dy+0
    cmp g_e2+0
    bne ellipse_cmpy_end
ellipse_cmpy_end:
    bcc ellipse_no_y
    inc g_y0
    bne g_inc_227
    inc g_y0+1
g_inc_227:
    lda g_y1
    bne g_dec_228
    dec g_y1+1
g_dec_228:
    dec g_y1
    clc
    lda g_dy+0
    adc g_stepy+0
    sta g_dy+0
    lda g_dy+1
    adc g_stepy+1
    sta g_dy+1
    lda g_dy+2
    adc g_stepy+2
    sta g_dy+2
    lda g_dy+3
    adc g_stepy+3
    sta g_dy+3
    clc
    lda g_err+0
    adc g_dy+0
    sta g_err+0
    lda g_err+1
    adc g_dy+1
    sta g_err+1
    lda g_err+2
    adc g_dy+2
    sta g_err+2
    lda g_err+3
    adc g_dy+3
    sta g_err+3
ellipse_no_y:
    lda g_dx+3
    eor #$80
    sta g_cmp
    lda g_e2+3
    eor #$80
    cmp g_cmp
    bne ellipse_cmpx_end
    lda g_e2+2
    cmp g_dx+2
    bne ellipse_cmpx_end
    lda g_e2+1
    cmp g_dx+1
    bne ellipse_cmpx_end
    lda g_e2+0
    cmp g_dx+0
    bne ellipse_cmpx_end
ellipse_cmpx_end:
    bcs ellipse_step_x
    lda g_err+0
    sta g_tmp+0
    lda g_err+1
    sta g_tmp+1
    lda g_err+2
    sta g_tmp+2
    lda g_err+3
    sta g_tmp+3
    asl g_tmp
    rol g_tmp+1
    rol g_tmp+2
    rol g_tmp+3
    lda g_dy+3
    eor #$80
    sta g_cmp
    lda g_tmp+3
    eor #$80
    cmp g_cmp
    bne ellipse_cmpnew_end
    lda g_tmp+2
    cmp g_dy+2
    bne ellipse_cmpnew_end
    lda g_tmp+1
    cmp g_dy+1
    bne ellipse_cmpnew_end
    lda g_tmp+0
    cmp g_dy+0
    bne ellipse_cmpnew_end
ellipse_cmpnew_end:
    bcc ellipse_no_x
    beq ellipse_no_x
ellipse_step_x:
    inc g_left
    bne g_inc_260
    inc g_left+1
g_inc_260:
    lda g_right
    bne g_dec_261
    dec g_right+1
g_dec_261:
    dec g_right
    clc
    lda g_dx+0
    adc g_stepx+0
    sta g_dx+0
    lda g_dx+1
    adc g_stepx+1
    sta g_dx+1
    lda g_dx+2
    adc g_stepx+2
    sta g_dx+2
    lda g_dx+3
    adc g_stepx+3
    sta g_dx+3
    clc
    lda g_err+0
    adc g_dx+0
    sta g_err+0
    lda g_err+1
    adc g_dx+1
    sta g_err+1
    lda g_err+2
    adc g_dx+2
    sta g_err+2
    lda g_err+3
    adc g_dx+3
    sta g_err+3
ellipse_no_x:
    lda g_right
    sec
    sbc g_left
    lda g_right+1
    sbc g_left+1
    bcc ellipse_tips
    jmp ellipse_loop
ellipse_tips:
    lda g_y0
    sec
    sbc g_y1
    sta g_tmp
    lda g_y0+1
    sbc g_y1+1
    bne ellipse_done
    lda g_tmp
    cmp g_b
    bcs ellipse_done
    lda g_left
    bne g_dec_273
    dec g_left+1
g_dec_273:
    dec g_left
    inc g_right
    bne g_inc_274
    inc g_right+1
g_inc_274:
    inc g_y0
    bne g_inc_275
    inc g_y0+1
g_inc_275:
    lda g_y1
    bne g_dec_276
    dec g_y1+1
g_dec_276:
    dec g_y1
    jsr ellipse_points
    inc g_left
    bne g_inc_278
    inc g_left+1
g_inc_278:
    lda g_right
    bne g_dec_279
    dec g_right+1
g_dec_279:
    dec g_right
    jmp ellipse_tips
ellipse_done:
    rts
ellipse_points:
    lda g_right+0
    sta g_ox+0
    lda g_right+1
    sta g_ox+1
    lda g_y0+0
    sta g_oy+0
    lda g_y0+1
    sta g_oy+1
    jsr g_plot
    lda g_left+0
    sta g_ox+0
    lda g_left+1
    sta g_ox+1
    lda g_y0+0
    sta g_oy+0
    lda g_y0+1
    sta g_oy+1
    jsr g_plot
    lda g_left+0
    sta g_ox+0
    lda g_left+1
    sta g_ox+1
    lda g_y1+0
    sta g_oy+0
    lda g_y1+1
    sta g_oy+1
    jsr g_plot
    lda g_right+0
    sta g_ox+0
    lda g_right+1
    sta g_ox+1
    lda g_y1+0
    sta g_oy+0
    lda g_y1+1
    sta g_oy+1
    jsr g_plot
    rts
g_result: .byte 0,0,0,0
g_sum: .byte 0,0,0,0
g_x: .byte 0,0
g_y: .byte 0,0
g_radius: .byte 0,0
g_bit: .byte 0,0
g_candidate: .byte 0,0
g_error: .byte 0,0
g_twice: .byte 0,0
g_ox: .byte 0,0
g_oy: .byte 0,0
g_octant: .byte 0
g_cmp: .byte 0
g_left: .byte 0,0
g_right: .byte 0,0
g_a: .byte 0,0
g_b: .byte 0,0
g_top: .byte 0
g_parity: .byte 0
g_asq: .byte 0,0,0,0
g_bsq: .byte 0,0,0,0
g_stepx: .byte 0,0,0,0
g_stepy: .byte 0,0,0,0
g_dx: .byte 0,0,0,0
g_dy: .byte 0,0,0,0
g_err: .byte 0,0,0,0
g_e2: .byte 0,0,0,0
g_tmp: .byte 0,0,0,0
g_y0: .byte 0,0
g_y1: .byte 0,0

