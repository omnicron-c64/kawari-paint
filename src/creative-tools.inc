choose_curve:
    lda #11
    jmp select_tool
choose_airbrush:
    lda #12
    jmp select_tool
; Return carry set if the two-stage curve owns this frame's input.
curve_dispatch:
    lda ui_menu
    bne curve_pass
    lda tool
    cmp #11
    beq curve_input
curve_pass:
    clc
    rts
curve_input:
    jsr inside
    bcs curve_inside
    jsr curve_cancel
    clc
    rts
curve_inside:
    lda curve_stage
    bne curve_bend
    lda buttons
    bne curve_endpoints
    lda preview_active
    beq curve_consumed
    jsr curve_erase
    lda #1
    sta curve_stage
    jmp curve_feedback
curve_endpoints:
    lda preview_active
    bne curve_endpoints_drag
    lda buttons
    sta curve_buttons
curve_endpoints_drag:
    jsr geometry_drag
curve_consumed:
    sec
    rts
curve_bend:
    lda buttons
    and #2
    beq curve_not_cancel
    jsr curve_cancel
    lda #1
    sta input_lock
    sec
    rts
curve_not_cancel:
    lda buttons
    bne curve_accept
    lda pointer_x
    cmp curve_control_x
    bne curve_move
    lda pointer_x+1
    cmp curve_control_x+1
    bne curve_move
    lda pointer_y
    cmp curve_control_y
    beq curve_consumed
curve_move:
    jsr curve_erase
curve_feedback:
    jsr curve_control
    lda #1
    sta preview_mode
    jsr draw_shape
    lda #0
    sta preview_mode
    sec
    rts
curve_accept:
    jsr curve_erase
    jsr curve_control
    jsr snapshot
    lda gesture_ink
    sta ink
    lda buttons
    pha
    lda curve_buttons
    sta buttons
    jsr draw_curve
    pla
    sta buttons
    lda #0
    sta curve_stage
    sta preview_active
    lda #1
    sta input_lock
    sec
    rts
curve_control:
    lda pointer_x
    cmp curve_control_x
    bne curve_invalidate
    lda pointer_x+1
    cmp curve_control_x+1
    bne curve_invalidate
    lda pointer_y
    cmp curve_control_y
    beq curve_control_same
curve_invalidate:
    lda #0
    sta curve_cache_valid
curve_control_same:
    lda pointer_x
    sta curve_control_x
    lda pointer_x+1
    sta curve_control_x+1
    lda pointer_y
    sta curve_control_y
    rts
curve_erase:
    lda #2
    sta preview_mode
    jsr draw_shape
    lda #0
    sta preview_mode
    rts
curve_cancel:
    lda preview_active
    beq curve_cancel_done
    jsr curve_erase
    lda #0
    sta preview_active
    sta curve_stage
curve_cancel_done:
    rts
curve_escape:
    lda curve_stage
    ora p_active
    beq curve_cancel_done
    lda #$ff
    sta $dc02
    lda #$7f
    sta $dc00
    lda $dc01
    and #$80
    pha
    lda #$40
    sta $dc00
    lda #$c0
    sta $dc02
    pla
    bne curve_cancel_done
    lda p_active
    beq path_escape_curve
    jmp path_cancel
path_escape_curve:
    jmp curve_cancel

draw_curve:
    jsr shape_start
    lda anchor_x
    sta curve_points
    lda anchor_x+1
    sta curve_points+1
    lda curve_control_x
    sta curve_points+2
    lda curve_control_x+1
    sta curve_points+3
    lda end_x
    sta curve_points+4
    lda end_x+1
    sta curve_points+5
    lda anchor_y
    sta curve_points+6
    lda curve_control_y
    sta curve_points+8
    lda end_y
    sta curve_points+10
    lda #0
    sta curve_points+7
    sta curve_points+9
    sta curve_points+11
    lda curve_cache_valid
    bne curve_cached_jump
    sta curve_cache_index
    lda #$34
    sta $01
    jsr curve_engine
    lda #1
    sta curve_cache_valid
    lda #$35
    sta $01
    rts
curve_cached_jump:
    jmp curve_cached
curve_segment:
    ldx curve_cache_index
    lda target_x
    sta $c800,x
    lda target_x+1
    sta $c820,x
    lda target_y
    sta $c840,x
    inc curve_cache_index
    lda #$35
    sta $01
    jsr line
    lda #$34
    sta $01
    rts
curve_buttons: .byte 0
curve_stage: .byte 0
curve_control_x: .word 0
curve_control_y: .byte 0
curve_points: .byte 0,0,0,0,0,0,0,0,0,0,0,0

; One snapshot per held spray gesture; repeated stationary frames build up.
; Uniform square samples are rejected against the circular nozzle boundary.
airbrush_paint:
    lda stroke
    bne air_started
    jsr snapshot
    lda #1
    sta stroke
air_started:
    jsr drawing_ink
    ldx air_nozzle
    lda air_radii,x
    sta air_radius
    asl a
    sec
    sbc #1
    sta air_mask
    ldx air_density
    lda air_rates,x
    sta air_count
air_sample:
    jsr air_random
    and air_mask
    sec
    sbc air_radius
    sta air_dx
    bpl air_abs_x
    eor #$ff
    clc
    adc #1
air_abs_x:
    asl a
    tax
    lda air_squares,x
    sta air_distance
    lda air_squares+1,x
    sta air_distance+1
    jsr air_random
    and air_mask
    sec
    sbc air_radius
    sta air_dy
    bpl air_abs_y
    eor #$ff
    clc
    adc #1
air_abs_y:
    asl a
    tax
    clc
    lda air_squares,x
    adc air_distance
    sta air_distance
    lda air_squares+1,x
    adc air_distance+1
    sta air_distance+1
    lda air_radius
    asl a
    tax
    lda air_squares,x
    cmp air_distance
    lda air_squares+1,x
    sbc air_distance+1
    bcc air_skip
    lda air_dx
    clc
    adc pointer_x
    sta px
    lda #0
    ldx air_dx
    bpl air_positive
    lda #255
air_positive:
    adc pointer_x+1
    sta px+1
    lda air_dy
    clc
    adc pointer_y
    sta py
    jsr point_inside
    bcc air_skip
    jsr dot
air_skip:
    dec air_count
    beq air_finished
    jmp air_sample
air_finished:
    rts
air_random:
    lsr air_seed+1
    ror air_seed
    bcc air_random_done
    lda air_seed+1
    eor #$b4
    sta air_seed+1
air_random_done:
    lda air_seed
    rts
grow_airbrush:
    lda air_nozzle
    cmp #3
    bcs air_setting_done
    inc air_nozzle
    jmp render_status
shrink_airbrush:
    lda air_nozzle
    beq air_setting_done
    dec air_nozzle
    jmp render_status
air_setting_done:
    rts
airbrush_options:
    lda buttons
    and #2
    beq air_setting_done
    inc air_density
    lda air_density
    and #3
    sta air_density
    rts
air_nozzle: .byte 2
air_density: .byte 1
air_rates: .byte 1,4,8,16
air_radii: .byte 2,4,8,16
air_seed: .word $ace1

air_radius: .byte 0
air_mask: .byte 0
air_dx: .byte 0
air_dy: .byte 0
air_distance: .word 0
air_count: .byte 0

air_caption:
    lda tool
    cmp #12
    bne air_caption_done
    lda air_density
    asl a
    tax
    lda air_caption_ptrs,x
    sta ui_str
    lda air_caption_ptrs+1,x
    sta ui_str+1
air_caption_done:
    rts
